#!/usr/bin/env python3
"""Build the Harmony NG Lovelace card from harmony-remote.html.

Run from the same folder as harmony-remote.html.
Output: harmony-remote-ng-card.js in the same folder.
No external dependencies — stdlib only.
"""

import json
import re
from html.parser import HTMLParser
from pathlib import Path
from tempfile import NamedTemporaryFile

HERE     = Path(__file__).parent
HTML_IN  = HERE / 'harmony-remote.html'
JS_OUT   = HERE / 'harmony-remote-ng-card.js'
THEME_MARKER = '/* NEON_THEME */ {activities: {}, devices: {}, labels: {}, wideIcons: []}'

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

# ── Section extractor ─────────────────────────────────────────────────────────

def extract_sections(content):
    """Find CSS, body HTML, and script by tag search — no hardcoded line numbers."""
    css_m    = re.search(r'<style>(.*?)</style>',   content, re.DOTALL)
    body_m   = re.search(r'<body>(.*?)<script>',    content, re.DOTALL)
    script_m = re.search(r'<script>(.*?)</script>', content, re.DOTALL)

    if not css_m:    raise SystemExit('ERROR: <style> block not found')
    if not body_m:   raise SystemExit('ERROR: <body> block not found')
    if not script_m: raise SystemExit('ERROR: <script> block not found')

    return css_m.group(1), body_m.group(1), script_m.group(1)

# ── Template literal escaping ─────────────────────────────────────────────────

def tpl(s):
    bt = chr(96)
    return s.replace('\\', '\\\\').replace(bt, '\\' + bt).replace('${', '\\${')

# ── Build ─────────────────────────────────────────────────────────────────────

def inline_navigation(body):
    """Combine the master key drawing and the card's own hit areas."""
    drawing_marker = '<!-- HANDSET_NAVIGATION -->'
    hit_template = re.compile(r'<template id="navigation-hit-areas">(.*?)</template>', re.DOTALL)
    matches = list(hit_template.finditer(body))
    drawing = (HERE / 'handset-navigation.svg').read_text(encoding='utf-8')
    hit_marker = '<!-- NAVIGATION_HIT_AREAS -->'
    if body.count(drawing_marker) != 1 or len(matches) != 1 or drawing.count(hit_marker) != 1:
        raise SystemExit('Expected one navigation drawing and one hit-area template')
    hits = matches[0].group(1).strip()
    return hit_template.sub('', body, count=1).replace(
        drawing_marker, drawing.replace(hit_marker, hits).strip(), 1
    )


def build():
    if not HTML_IN.exists():
        raise SystemExit(f'ERROR: {HTML_IN} not found')

    content = HTML_IN.read_text(encoding='utf-8')
    css, body_html, script = extract_sections(content)

    parser = EventStripper()
    parser.feed(inline_navigation(body_html))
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

    card_js = (
        '// Generated by build-harmony-card.py. Edit harmony-remote.html instead.\n'
        '(() => {\n'
        '  const css = ' + json.dumps(css) + ';\n'
        '  const html = ' + json.dumps(clean_html) + ';\n'
        + CARD_START + script + '\n' + wire_block + CARD_END
    )
    write_atomic(JS_OUT, card_js)
    print(f'Built {JS_OUT.name} with {len(wire_lines)} event handlers')


def write_atomic(path, content):
    with NamedTemporaryFile(mode='w', encoding='utf-8', dir=HERE, delete=False) as output:
        output.write(content)
    Path(output.name).chmod(0o644)
    Path(output.name).replace(path)


CARD_START = """
  const assetRoot = new URL('./', import.meta.url);
  const screenCSS = css.replaceAll("url('./neon/", "url('" + new URL('neon/', assetRoot).href);

  function initRemote(cardHost, liveLayout) {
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

  class HarmonyRemoteCard extends HTMLElement {
    setConfig(config) {
      if (!config.demo && !/^remote\\.[a-z0-9_]+$/.test(config.entity || '')) {
        throw new Error('Set entity to your Harmony NG remote entity, or set demo: true.');
      }
      this._config = config;
      if (this.isConnected) this.renderCard();
    }

    set hass(value) {
      this._hass = value;
      this._updateRemote?.(value);
    }

    get hass() {
      return this._hass;
    }

    connectedCallback() {
      if (this._config) this.renderCard();
    }

    async renderCard() {
      this.disconnectedCallback();
      const controller = new AbortController();
      this._controller = controller;
      const root = this.shadowRoot || this.attachShadow({mode: 'open'});
      const notice = window.document.createElement('p');
      notice.textContent = 'Loading Harmony layout…';
      root.replaceChildren(notice);
      let layout;
      try {
        const layoutPath = this._config.demo ? 'examples/neon-layout.json' : this._config.layout || 'ng-layout.json';
        const url = new URL(layoutPath, assetRoot);
        if (url.origin !== location.origin) throw new Error('Use a layout on the Home Assistant server.');
        const signal = AbortSignal.any([controller.signal, AbortSignal.timeout(10000)]);
        const response = await fetch(url, {cache: 'no-store', signal});
        if (!response.ok) throw new Error('Layout file is unavailable (HTTP ' + response.status + ').');
        layout = await response.json();
        if (!Array.isArray(layout.activities) || !Array.isArray(layout.devices) || !layout.icons) {
          throw new Error('The layout does not look like a Harmony NG export.');
        }
      } catch (error) {
        if (!controller.signal.aborted) {
          notice.textContent = 'Could not load the Harmony layout. ' + error.message;
        }
        return;
      }
      if (controller.signal.aborted) return;
      const style = window.document.createElement('style');
      style.textContent = screenCSS + `
        :host { display: block; width: 100%; }
        .rm-wrap {
          min-height: calc(100dvh - 72px);
          padding: 12px 0;
          font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
        }
        .rm { zoom: clamp(1, calc(100dvh / 650px), 1.55); }
      `;
      const content = window.document.createElement('div');
      content.innerHTML = html;
      root.replaceChildren(style, content);
      initRemote(this, layout);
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

  if (!customElements.get('harmony-remote-ng-card')) {
    customElements.define('harmony-remote-ng-card', HarmonyRemoteCard);
  }
})();
"""

if __name__ == '__main__':
    build()
