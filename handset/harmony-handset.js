// <harmony-handset>: the Harmony-NX remote artwork as a web component.
//
// It draws a handset and reports key presses by Hub command name. It knows
// nothing about Home Assistant, Harmony-NG or any other controller: an app
// listens for its events and decides what each key does.
//
// Attributes
//   layout    home-assistant (default). Further layouts, such as an exact 950,
//             are added as files in handset/layouts/.
//   body      gloss-v5 (default), gloss-v3 or flat
//   keys      shaded (default) or flat
//   wordmark  text above the screen, "Harmony-NX" by default
//
// Slot
//   screen    content for the touchscreen. Gloss bodies draw their glass over it.
//
// Events (bubble and cross shadow roots)
//   handset-key    detail {command, phase, held}: phase is "down" when a key is
//                  pressed, then "up" when it is released on the key or "cancel"
//                  when the pointer leaves it first. held is in milliseconds.
//   handset-press  detail {command, held}: one per completed press, on release.
//
// Methods
//   setKeyEnabled(command, enabled)   a disabled key ignores presses
//   setKeySelected(command, selected) highlights a key, e.g. the light a rocker controls
//   commands                          the command names the current layout reports
//
// Built by build.py, which fills in the styles and layouts below.

(() => {
  if (customElements.get('harmony-handset')) return;

  const BODY_CSS = /* BUILD:BODY_CSS */ '';
  const LAYOUTS = /* BUILD:LAYOUTS */ {};
  const BODIES = ['gloss-v5', 'gloss-v3', 'flat'];
  const KEY_STYLES = ['shaded', 'flat'];
  const DEFAULT_LAYOUT = 'home-assistant';
  const DEFAULT_WORDMARK = 'Harmony-NX';

  class HarmonyHandset extends HTMLElement {
    static observedAttributes = ['layout', 'body', 'keys', 'wordmark'];

    constructor() {
      super();
      this.attachShadow({mode: 'open'});
      this._active = null;
      this._onWindowEnd = event => this._end(event.type === 'pointerup' ? 'auto' : 'cancel', event);
    }

    connectedCallback() {
      if (!this._layout) this._render();
      for (const type of ['pointerup', 'pointercancel', 'blur']) {
        window.addEventListener(type, this._onWindowEnd);
      }
    }

    disconnectedCallback() {
      this._end('cancel');
      for (const type of ['pointerup', 'pointercancel', 'blur']) {
        window.removeEventListener(type, this._onWindowEnd);
      }
    }

    attributeChangedCallback(name) {
      if (!this._layout) return;
      if (name === 'layout') this._render();
      else this._applyLook();
    }

    get commands() {
      return [...new Set([...this.shadowRoot.querySelectorAll('[data-key]')].map(key => key.dataset.key)
        .concat(this.shadowRoot.querySelector('[data-dpad]')
          ? ['DirectionUp', 'DirectionDown', 'DirectionLeft', 'DirectionRight'] : []))];
    }

    setKeyEnabled(command, enabled) {
      for (const key of this._keys(command)) {
        if ('disabled' in key) key.disabled = !enabled;
        else key.toggleAttribute('data-disabled', !enabled);
      }
    }

    setKeySelected(command, selected) {
      for (const key of this._keys(command)) key.classList.toggle('selected', Boolean(selected));
    }

    _keys(command) {
      return [...this.shadowRoot.querySelectorAll('[data-key]')].filter(key => key.dataset.key === command);
    }

    _render() {
      this._end('cancel');
      const name = LAYOUTS[this.getAttribute('layout')] ? this.getAttribute('layout') : DEFAULT_LAYOUT;
      const layout = LAYOUTS[name];
      this._layout = name;
      const style = document.createElement('style');
      style.textContent = layout.css + BODY_CSS;
      const content = document.createElement('template');
      content.innerHTML = layout.html;
      this.shadowRoot.replaceChildren(style, content.content);
      // The OK button belongs to the navigation drawing, which has no key names.
      this.shadowRoot.querySelector('#ok-btn:not([data-key])')?.setAttribute('data-key', 'Select');
      this._body = this.shadowRoot.querySelector('.rm');
      this._body.dataset.layout = name;
      this._wire();
      this._applyLook();
    }

    _applyLook() {
      const body = this.getAttribute('body');
      const keys = this.getAttribute('keys');
      this._body.dataset.body = BODIES.includes(body) ? body : BODIES[0];
      this._body.dataset.buttonStyle = KEY_STYLES.includes(keys) ? keys : KEY_STYLES[0];
      this.shadowRoot.querySelector('.remote-wordmark').textContent =
        this.getAttribute('wordmark') ?? DEFAULT_WORDMARK;
    }

    _wire() {
      const root = this.shadowRoot;
      root.addEventListener('pointerdown', event => {
        if (!event.isPrimary || event.button !== 0) return;
        const key = event.target.closest?.('[data-key], [data-dpad]');
        if (!key || key.disabled || key.hasAttribute('data-disabled')) return;
        const command = key.hasAttribute('data-dpad') ? this._dpadCommand(event, key) : key.dataset.key;
        this._begin(key, command);
      });
      root.addEventListener('pointerup', event => this._end('auto', event));
      // Enter and Space press a focused key without pointer events.
      root.addEventListener('click', event => {
        if (event.detail !== 0) return;
        const key = event.target.closest?.('[data-key]');
        if (!key || key.disabled) return;
        this._begin(key, key.dataset.key);
        this._end('up');
      });
    }

    _dpadCommand(event, area) {
      const svg = area.ownerSVGElement;
      const point = new DOMPoint(event.clientX, event.clientY).matrixTransform(svg.getScreenCTM().inverse());
      const center = svg.querySelector('#ok-btn');
      const dx = point.x - center.cx.baseVal.value;
      const dy = point.y - center.cy.baseVal.value;
      if (Math.hypot(dx, dy) < center.r.baseVal.value) return 'Select';
      return Math.abs(dx) > Math.abs(dy)
        ? (dx > 0 ? 'DirectionRight' : 'DirectionLeft')
        : (dy > 0 ? 'DirectionDown' : 'DirectionUp');
    }

    _begin(key, command) {
      this._end('cancel');
      const leave = () => this._end('cancel');
      key.addEventListener('pointerleave', leave, {once: true});
      this._active = {key, command, start: performance.now(), leave};
      this._emit('handset-key', {command, phase: 'down', held: 0});
    }

    // "auto" decides from where the pointer was released.
    _end(phase, event) {
      const active = this._active;
      if (!active) return;
      if (phase === 'auto') phase = event?.composedPath().includes(active.key) ? 'up' : 'cancel';
      this._active = null;
      active.key.removeEventListener('pointerleave', active.leave);
      const held = Math.round(performance.now() - active.start);
      this._emit('handset-key', {command: active.command, phase, held});
      if (phase === 'up') this._emit('handset-press', {command: active.command, held});
    }

    _emit(type, detail) {
      this.dispatchEvent(new CustomEvent(type, {detail, bubbles: true, composed: true}));
    }
  }

  customElements.define('harmony-handset', HarmonyHandset);
})();
