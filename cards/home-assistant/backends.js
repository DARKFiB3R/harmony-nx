  // ── Home Assistant access ───────────────────────────────────────────────────
  // Every read of `hass` and every service call the card makes goes through
  // this file. The remote itself talks to one Harmony backend per hub.

  // Thin wrapper over the hass object Home Assistant gives the card.
  class HomeAssistant {
    constructor(host) { this.host = host; }
    get demo() { return Boolean(this.host._config?.demo); }
    get timeZone() { return this.host.hass?.config?.time_zone; }
    state(entityId) { return entityId ? this.host.hass?.states?.[entityId] : undefined; }

    async call(domain, service, data) {
      if (this.demo) return;
      if (!this.host.hass) throw new Error('Open Harmony-NX in Home Assistant');
      await this.host.hass.callService(domain, service, data);
    }
  }

  // Core Home Assistant `harmony` integration, for hubs on stock Logitech firmware.
  //
  // Backend interface, shared by every backend:
  //   state()              remote entity state: on, off, unavailable or undefined
  //   currentActivity()    running activity name, PowerOff, or undefined
  //   activities()         activity names the Hub reports
  //   devices()            device names the Hub reports ([] if the integration has none)
  //   startActivity(name)
  //   powerOff()
  //   sendCommand({device, command}, {holdSecs, repeats, delaySecs})
  //                        device is a Hub device name or id; command a name or a list
  //   features             what the integration supports beyond that
  class StockHarmonyBackend {
    static id = 'stock';
    static label = 'Stock Harmony';
    static features = {hubLayout: false, deviceList: false};

    constructor(ha, entity, {activityEntity} = {}) {
      this.ha = ha;
      this.entity = entity;
      this.activityEntity = activityEntity;
    }

    get id() { return this.constructor.id; }
    get label() { return this.constructor.label; }
    get features() { return this.constructor.features; }
    get remote() { return this.ha.state(this.entity); }

    state() { return this.remote?.state; }

    currentActivity() {
      return this.remote?.attributes?.current_activity || this.ha.state(this.activityEntity)?.state;
    }

    activities() {
      const list = this.remote?.attributes?.activity_list;
      return Array.isArray(list) ? list.filter(name => name && name !== 'PowerOff') : [];
    }

    devices() { return []; }

    startActivity(name) {
      return this.ha.call('remote', 'turn_on', {entity_id: this.entity, activity: name});
    }

    powerOff() {
      return this.ha.call('remote', 'turn_off', {entity_id: this.entity});
    }

    sendCommand({device, command}, {holdSecs, repeats, delaySecs} = {}) {
      // Both integrations need the device: the Hub has no activity-level send.
      if (device === undefined || device === null || device === '') {
        return Promise.reject(new Error('No device for ' + command));
      }
      const data = {entity_id: this.entity, device: String(device), command};
      if (holdSecs) data.hold_secs = holdSecs;
      if (repeats) data.num_repeats = repeats;
      if (delaySecs) data.delay_secs = delaySecs;
      return this.ha.call('remote', 'send_command', data);
    }
  }

  // The Harmony-NG/ha-harmony-ng integration, for hubs running Harmony-NG.
  // Same services as the core integration, plus a device list. The Hub's LCD
  // layout comes from export-ng-layout.py, which the card loads separately.
  class HarmonyNgBackend extends StockHarmonyBackend {
    static id = 'harmony_ng';
    static label = 'Harmony NG';
    static features = {hubLayout: true, deviceList: true};

    devices() {
      const list = this.remote?.attributes?.devices_list;
      return Array.isArray(list) ? list : [];
    }
  }

  const BACKENDS = {stock: StockHarmonyBackend, harmony_ng: HarmonyNgBackend};

  // The integration that owns the entity, from Home Assistant's entity registry.
  // Undefined when Home Assistant has not said, so the card can try the layout file.
  function detectBackend(hass, entityId) {
    const platform = hass?.entities?.[entityId]?.platform;
    if (platform === 'harmony_ng') return 'harmony_ng';
    if (platform === 'harmony') return 'stock';
    return undefined;
  }
