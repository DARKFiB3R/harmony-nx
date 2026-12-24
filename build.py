#!/usr/bin/env python3
"""Build Harmony-NX.

Outputs, next to this script:
  harmony-handset.js         the <harmony-handset> web component on its own
  harmony-remote-ng-card.js  the Home Assistant card, with the component inlined

Sources:
  handset/harmony-handset.js                component logic
  handset/layouts/*.html                    one file per handset layout
  artwork/                                  navigation drawing and gloss shells
  cards/home-assistant/harmony-remote.html  card screen markup, styles and logic
  cards/home-assistant/backends.js          Home Assistant backends

Run with Python 3.10 or later. No external dependencies.
"""

import json
import re
from html.parser import HTMLParser
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import quote
import xml.etree.ElementTree as ET

HERE = Path(__file__).parent
HANDSET_DIR = HERE / 'handset'
CARD_DIR = HERE / 'cards' / 'home-assistant'
HANDSET_OUT = HERE / 'harmony-handset.js'
CARD_OUT = HERE / 'harmony-remote-ng-card.js'
THEME_MARKER = '/* NEON_THEME */ {activities: {}, devices: {}, labels: {}, wideIcons: []}'

GLOSS_SHELLS = ('v5', 'v3')

EVENT_ATTRS = ['onclick','onmousedown','onmouseup','onmouseleave',
               'ontouchstart','ontouchend','ontouchcancel']

# ── HTML transformer ──────────────────────────────────────────────────────────

class EventStripper(HTMLParser):
    """Strips inline event attrs, adds data-ev-id, records addEventListener lines."""
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.out  = []
        self.wire = []
        self._ctr = 0

    def _process(self, tag, attrs, self_closing=False):
        attr_dict   = dict(attrs)
        ev_handlers = {a: attr_dict[a] for a in EVENT_ATTRS if a in attr_dict}
        if not ev_handlers:
            return None

        if 'id' in attr_dict:
            sel, add_eid = '#' + attr_dict['id'], False
        else:
            eid = f'ev{self._ctr}'; self._ctr += 1
            sel, add_eid = f'[data-ev-id="{eid}"]', True

        for attr, code in ev_handlers.items():
            self.wire.append(
                f'  _q({json.dumps(sel)}).addEventListener({json.dumps(attr[2:])}, '
                f'function(event) {{ {code} }});'
            )

        parts = [f'<{tag}']
        for name, val in attrs:
            if name in EVENT_ATTRS: continue
            parts.append(f' {name}="{val}"' if val is not None else f' {name}')
        if add_eid: parts.append(f' data-ev-id="{eid}"')
        parts.append(' />' if self_closing else '>')
        return ''.join(parts)

    def handle_starttag(self, tag, attrs):
        r = self._process(tag, attrs)
        self.out.append(r if r else self.get_starttag_text())

    def handle_startendtag(self, tag, attrs):
        r = self._process(tag, attrs, self_closing=True)
        self.out.append(r if r else self.get_starttag_text())

    def handle_endtag(self, tag):      self.out.append(f'</{tag}>')
    def handle_data(self, data):       self.out.append(data)
    def handle_comment(self, data):    self.out.append(f'<!--{data}-->')
    def handle_entityref(self, name):  self.out.append(f'&{name};')
    def handle_charref(self, name):    self.out.append(f'&#{name};')
    def handle_decl(self, decl):       self.out.append(f'<!{decl}>')
    def unknown_decl(self, data):      self.out.append(f'<![{data}]>')

    def result(self):
        return ''.join(self.out), self.wire

# ── Handset ───────────────────────────────────────────────────────────────────

def inline_navigation(markup):
    """Combine the master key drawing and the layout's own hit areas."""
    drawing_marker = '<!-- HANDSET_NAVIGATION -->'
    if drawing_marker not in markup:
        return markup
    hit_template = re.compile(r'<template id="navigation-hit-areas">(.*?)</template>', re.DOTALL)
    matches = list(hit_template.finditer(markup))
    drawing = (HERE / 'artwork' / 'navigation' / 'handset-navigation.svg').read_text(encoding='utf-8')
    hit_marker = '<!-- NAVIGATION_HIT_AREAS -->'
    if markup.count(drawing_marker) != 1 or len(matches) != 1 or drawing.count(hit_marker) != 1:
        raise SystemExit('Expected one navigation drawing and one hit-area template')
    hits = matches[0].group(1).strip()
    return hit_template.sub('', markup, count=1).replace(
        drawing_marker, drawing.replace(hit_marker, hits).strip(), 1
    )


def gloss_css(shell):
    """Render the shell and glass separately so the screen slot owns the LCD contents."""
    source = ET.parse(HERE / 'artwork' / 'shells' / f'gloss-body-{shell}.svg').getroot()
    for element in source.iter():
        element.tag = element.tag.rsplit('}', 1)[-1]

    def layer_url(layer_id, view_box):
        _, _, width, height = view_box.split()
        svg = ET.Element('svg', {
            'xmlns': 'http://www.w3.org/2000/svg',
            'viewBox': view_box,
            'width': width,
            'height': height,
            'preserveAspectRatio': 'none',
        })
        svg.append(source.find('defs'))
        svg.append(source.find(f"./g[@id='{layer_id}']"))
        data = quote(ET.tostring(svg, encoding='unicode'), safe='')
        return f'url("data:image/svg+xml,{data}")'

    _, _, width, height = map(int, source.attrib['viewBox'].split())
    top = layer_url('remote-body-layer', f'0 0 {width} 95')
    bottom = layer_url('remote-body-layer', f'0 {height - 95} {width} 95')
    middle = layer_url('remote-body-layer', f'0 94 {width} {height - 188}')
    clip = source.find("./defs/clipPath[@id='lcd-clip']/rect")
    glass = layer_url('lcd-reflection-layer', ' '.join(
        clip.attrib[dimension] for dimension in ('x', 'y', 'width', 'height')
    ))
    # The v5 rim sits about four CSS pixels inside the bottom edge.
    padding = 'padding-bottom: 41px;' if shell == 'v5' else ''
    body = f'.rm[data-body="gloss-{shell}"]'
    return f"""
  /* Gloss shell {shell}. Keep the original 194px content width. */
  {body} {{
    width: 240.3px;
    padding-inline: 22.15px;
    {padding}
    border-color: transparent;
    border-radius: 0;
    /* Anchor both ends to the handset box. Only the middle grows with the screen. */
    background:
      {top} center top / 100% 80px no-repeat,
      {bottom} center bottom / 100% 80px no-repeat,
      {middle} center / 100% calc(100% - 158px) no-repeat;
    background-origin: border-box;
  }}
  /* The glass sits inside the screen's own border, 1px unless the screen sets --handset-glass-inset. */
  {body} .screen-frame::after {{
    content: "";
    position: absolute;
    inset: var(--handset-glass-inset, 1px);
    border-radius: inherit;
    pointer-events: none;
    background: {glass} center / 100% 100% no-repeat;
    z-index: 3;
  }}
"""


def read_layout(path):
    content = path.read_text(encoding='utf-8')
    css = re.search(r'<style>(.*?)</style>', content, re.DOTALL)
    start, end = content.find('<template>'), content.rfind('</template>')
    if not css or start < 0 or end < start:
        raise SystemExit(f'ERROR: {path.name} needs one <style> and one outer <template>')
    return {
        'css': css.group(1),
        'html': inline_navigation(content[start + len('<template>'):end]).strip(),
    }


def build_handset():
    layouts = {path.stem: read_layout(path) for path in sorted((HANDSET_DIR / 'layouts').glob('*.html'))}
    if 'home-assistant' not in layouts:
        raise SystemExit('ERROR: handset/layouts/home-assistant.html is missing')
    source = (HANDSET_DIR / 'harmony-handset.js').read_text(encoding='utf-8')
    for marker, value in (
        ("/* BUILD:BODY_CSS */ ''", ''.join(gloss_css(shell) for shell in GLOSS_SHELLS)),
        ('/* BUILD:LAYOUTS */ {}', layouts),
    ):
        if source.count(marker) != 1:
            raise SystemExit(f'Expected one {marker} marker in harmony-handset.js')
        source = source.replace(marker, json.dumps(value))
    return '// Generated by build.py from handset/. Edit those files instead.\n' + source

# ── Home Assistant card ───────────────────────────────────────────────────────

def extract_sections(content):
    """Find CSS, body HTML, and script by tag search — no hardcoded line numbers."""
    css_m    = re.search(r'<style>(.*?)</style>',   content, re.DOTALL)
    body_m   = re.search(r'<body>(.*?)<script>',    content, re.DOTALL)
    script_m = re.search(r'<script>(.*?)</script>', content, re.DOTALL)

    if not css_m:    raise SystemExit('ERROR: <style> block not found')
    if not body_m:   raise SystemExit('ERROR: <body> block not found')
    if not script_m: raise SystemExit('ERROR: <script> block not found')

    return css_m.group(1), body_m.group(1), script_m.group(1)


def build_card(handset_js):
    content = (CARD_DIR / 'harmony-remote.html').read_text(encoding='utf-8')
    css, body_html, script = extract_sections(content)

    parser = EventStripper()
    parser.feed(body_html)
    clean_html, wire_lines = parser.result()
    wire_block = '\n'.join(wire_lines)

    if script.count(THEME_MARKER) != 1:
        raise SystemExit('Expected one Neon theme marker')
    neon = HERE / 'examples' / 'neon'
    theme = json.loads((neon / 'theme.json').read_text(encoding='utf-8'))
    example = json.loads((neon.parent / 'neon-layout.json').read_text(encoding='utf-8'))
    theme_data = {
        'labels': theme.get('grid_labels', {}),
        'wideIcons': theme.get('grid_wide_icons', []),
    }
    for kind in ('activities', 'devices'):
        theme_data[kind] = {
            item['id']: item['name'] for item in example[kind]
            if (neon / kind / (item['id'] + '.png')).is_file()
        }
    script = script.replace(THEME_MARKER, json.dumps(theme_data, ensure_ascii=True))
    backends = (CARD_DIR / 'backends.js').read_text(encoding='utf-8')

    card_js = (
        '// Generated by build.py. Edit handset/ and cards/home-assistant/ instead.\n'
        + handset_js + '\n'
        '(() => {\n'
        '  const css = ' + json.dumps(css) + ';\n'
        '  const html = ' + json.dumps(clean_html) + ';\n'
        + backends + '\n'
        + CARD_START + script + '\n' + wire_block + CARD_END
    )
    return card_js, len(wire_lines)


def build():
    handset_js = build_handset()
    write_atomic(HANDSET_OUT, handset_js)
    card_js, handlers = build_card(handset_js)
    write_atomic(CARD_OUT, card_js)
    print(f'Built {HANDSET_OUT.name} and {CARD_OUT.name} with {handlers} screen event handlers')


def write_atomic(path, content):
    with NamedTemporaryFile(mode='w', encoding='utf-8', dir=HERE, delete=False, newline='\n') as output:
        output.write(content)
    Path(output.name).chmod(0o644)
    Path(output.name).replace(path)


CARD_START = """
  const assetRoot = new URL('./', import.meta.url);
  const screenCSS = css.replaceAll("url('./neon/", "url('" + new URL('neon/', assetRoot).href);

  function initRemote(cardHost, setup) {
    const root = cardHost.shadowRoot;
    const signal = cardHost._controller.signal;
    const q = selector => root.querySelector(selector);
    const _q = q;
    const document = {
      getElementById: id => q('#' + id),
      querySelector: q,
      querySelectorAll: selector => root.querySelectorAll(selector),
      createElement: tag => window.document.createElement(tag),
      elementFromPoint: (x, y) => root.elementFromPoint(x, y),
      addEventListener: (event, listener, options) => {
        window.document.addEventListener(event, listener, {...options, signal});
      },
      removeEventListener: (event, listener) => window.document.removeEventListener(event, listener),
    };
    window.addEventListener('blur', () => cardHost._stopRemote?.(), {signal});
"""

CARD_END = """
  }

  function fitRemoteToViewport(root, signal) {
    const wrap = root.querySelector('.rm-wrap');
    const remote = wrap.querySelector('harmony-handset');
    const lcd = remote.querySelector('#lcd-body');
    let scale = 1;
    let lastWidth;

    function fit() {
      const width = wrap.clientWidth;
      const bounds = remote.getBoundingClientRect();
      if (!width || !bounds.height) return;

      const viewportHeight = window.innerHeight;
      const inset = Math.max(72, wrap.getBoundingClientRect().top);
      const frameHeight = Math.max(0, viewportHeight - inset);
      const padding = getComputedStyle(wrap);
      const availableHeight = frameHeight - parseFloat(padding.paddingTop) - parseFloat(padding.paddingBottom);
      // Measure the contracted remote even when the LCD is open.
      const contractedHeight = (bounds.height - lcd.getBoundingClientRect().height) / scale;
      const naturalWidth = bounds.width / scale;
      const fitScale = Math.min(1, width / naturalWidth, availableHeight / contractedHeight);

      scale = Math.max(0.6, Math.floor(fitScale * 100) / 100);
      wrap.style.setProperty('--remote-frame-height', frameHeight + 'px');
      remote.style.setProperty('--remote-scale', scale);
      lastWidth = width;
    }

    fit();
    window.addEventListener('resize', fit, {signal});
    const resize = new ResizeObserver(() => {
      if (wrap.clientWidth !== lastWidth) fit();
    });
    resize.observe(wrap);
    signal.addEventListener('abort', () => resize.disconnect(), {once: true});
  }

  async function loadLayout(path, signal) {
    const url = new URL(path, assetRoot);
    if (url.origin !== location.origin) throw new Error('Use a layout on the Home Assistant server.');
    const response = await fetch(url, {cache: 'no-store', signal: AbortSignal.any([signal, AbortSignal.timeout(10000)])});
    if (!response.ok) throw new Error('Layout file is unavailable (HTTP ' + response.status + ').');
    const layout = await response.json();
    if (!Array.isArray(layout.activities) || !Array.isArray(layout.devices) || !layout.icons) {
      throw new Error('The layout does not look like a Harmony-NG export.');
    }
    return layout;
  }

  class HarmonyRemoteCard extends HTMLElement {
    setConfig(config) {
      if (!config.demo && !/^remote\\.[a-z0-9_]+$/.test(config.entity || '')) {
        throw new Error('Set entity to your Harmony remote entity, or set demo: true.');
      }
      if (config.backend && !BACKENDS[config.backend]) {
        throw new Error('Set backend to ' + Object.keys(BACKENDS).join(' or ') + ', or leave it out.');
      }
      this._config = config;
      if (this.isConnected) this.renderCard();
    }

    set hass(value) {
      this._hass = value;
      this._hassReady?.();
      this._updateRemote?.(value);
    }

    get hass() {
      return this._hass;
    }

    connectedCallback() {
      if (this._config) this.renderCard();
    }

    // Wait briefly for Home Assistant so the backend can be read from the entity.
    _waitForHass(signal) {
      if (this._hass || this._config.demo || this._config.backend) return Promise.resolve();
      return new Promise(resolve => {
        const timer = setTimeout(done, 5000);
        const that = this;
        function done() { clearTimeout(timer); that._hassReady = null; resolve(); }
        this._hassReady = done;
        signal.addEventListener('abort', done, {once: true});
      });
    }

    async renderCard() {
      this.disconnectedCallback();
      const controller = new AbortController();
      this._controller = controller;
      const config = this._config;
      const root = this.shadowRoot || this.attachShadow({mode: 'open'});
      const notice = window.document.createElement('p');
      notice.textContent = 'Loading Harmony remote…';
      root.replaceChildren(notice);
      await this._waitForHass(controller.signal);
      if (controller.signal.aborted) return;

      // The Hub's LCD layout is a Harmony-NG feature. Stock hubs skip it.
      let backend = config.demo ? 'harmony_ng' : config.backend || detectBackend(this._hass, config.entity);
      let layout = null;
      let layoutNote;
      if (backend !== 'stock') {
        const required = config.demo || config.layout;
        try {
          layout = await loadLayout(config.demo ? 'examples/neon-layout.json' : config.layout || 'ng-layout.json', controller.signal);
          backend ||= 'harmony_ng';
        } catch (error) {
          if (controller.signal.aborted) return;
          if (required) {
            notice.textContent = 'Could not load the Harmony layout. ' + error.message;
            return;
          }
          layoutNote = 'No Hub layout: ' + error.message;
        }
      }
      backend ||= 'stock';
      const style = window.document.createElement('style');
      style.textContent = screenCSS + `
        :host { display: block; width: 100%; }
        .rm-wrap {
          min-height: var(--remote-frame-height, calc(100dvh - 72px));
          padding: 12px 0;
          font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
        }
        harmony-handset { display: block; zoom: var(--remote-scale, 1); }
      `;
      const content = window.document.createElement('div');
      content.innerHTML = html;
      root.replaceChildren(style, content);
      initRemote(this, {layout, backend, layoutNote});
      fitRemoteToViewport(root, controller.signal);
      if (this.hass) this._updateRemote(this.hass);
    }

    disconnectedCallback() {
      this._stopRemote?.();
      this._controller?.abort();
      this._updateRemote = null;
      this._stopRemote = null;
    }

    getCardSize() { return 12; }
  }

  // harmony-remote-ng-card stays the main name so existing dashboards keep working.
  for (const [name, card] of [
    ['harmony-remote-ng-card', HarmonyRemoteCard],
    ['harmony-nx-card', class extends HarmonyRemoteCard {}],
  ]) {
    if (!customElements.get(name)) customElements.define(name, card);
  }
  window.customCards ||= [];
  if (!window.customCards.some(card => card.type === 'harmony-remote-ng-card')) {
    window.customCards.push({
      type: 'harmony-remote-ng-card',
      name: 'Harmony-NX remote',
      description: 'A Harmony remote for stock Logitech hubs and Harmony-NG hubs.',
    });
  }
})();
"""

if __name__ == '__main__':
    build()
