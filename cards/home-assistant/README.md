# Harmony-NX card for Home Assistant

This is a Home Assistant dashboard card for Logitech Harmony Hubs, allowing you to easily control activities and devices from a Harmony 950-style remote with an expanding touchscreen.

It works with hubs on **stock Logitech firmware**, through Home Assistant's built-in [Logitech Harmony Hub](https://www.home-assistant.io/integrations/harmony/) integration, and with hubs running **[Harmony-NG](https://github.com/iranl/harmony-ng)**, through the [Harmony NG integration](https://github.com/Harmony-NG/ha-harmony-ng). The remote artwork is the [`<harmony-handset>`](../../handset/README.md) component.

## Install

1. Add your hub to Home Assistant with the built-in Harmony integration (stock firmware) or the Harmony NG integration (Harmony-NG firmware).
2. From the repository root, build the card with `python build.py`. Copy the generated `harmony-remote-ng-card.js` and the `neon/` and `examples/` directories into `/config/www/harmony-remote-ng/`. The assets are found relative to the module, so an existing installation can keep its folder name.
3. Register `/local/harmony-remote-ng/harmony-remote-ng-card.js` as a JavaScript module under **Settings → Dashboards → Resources**. When replacing the module later, change the resource URL's `?v=` value to refresh the browser cache.
4. Add the card to a panel view with your hub's remote entity:

   ```yaml
   type: custom:harmony-remote-ng-card
   entity: remote.living_room
   ```

   `custom:harmony-nx-card` is the same card under its new name. [dashboard.json](dashboard.json) is a full dashboard example, and [lovelace.yaml](lovelace.yaml) shows the optional settings.

## Backends

The card talks to Home Assistant through one of two backends. It reads the entity's integration from Home Assistant and picks the matching one. Set `backend: stock` or `backend: harmony_ng` to choose it yourself.

| Feature | `stock` (built-in Harmony integration) | `harmony_ng` (Harmony NG integration) |
|---|---|---|
| Start an activity, power off | Yes | Yes |
| Show the current activity | Yes | Yes |
| List activities | From the Hub, or `activities` in the card config | From the Hub, or the layout export |
| List devices | Only from `devices` in the card config | From the Hub, or the layout export |
| Send a command, with hold time | Yes, to a named device | Yes, to a device name or id |
| Keys per activity | From `activities` in the card config | From the Hub's touchscreen layout, or the card config |
| Device command lists | No | With the layout export |
| Screen buttons, favourites, number pad and icons from the Hub | No | With the layout export |
| Confirm before starting an activity | No | With the layout export, if set on the Hub |
| Favourites as digit sequences | From `activities` in the card config | From `activities` in the card config without a layout export |

Both integrations need a device for every command: the Hub has no activity-level send. Without a layout export, the card sends each key to the device the activity names in the card config.

## Stock hubs: describe your activities

The built-in integration reports activity names but not which device each key should control. List them in the card config:

```yaml
type: custom:harmony-remote-ng-card
entity: remote.bedroom
devices:
  - VirginMedia DVR
  - Denon AV Receiver
activities:
  - name: Watch TV
    device: VirginMedia DVR        # Receives the keys
    volume_device: Denon AV Receiver
    back: Exit                     # The device's name for Back (default Back)
    select: Select                 # The device's name for OK (default Select)
    dvr: true                      # Enables the DVR, Guide, Info and colour keys
    favorites:
      - {label: BBC One, digits: '101'}
```

Without `activities`, the touchscreen still lists the Hub's activities and starts them, but the keys have nothing to send to.

`devices_order_helper` and `activities_order_helper` name `input_text` helpers that keep a drag-and-drop device order in step across browsers.

## Harmony-NG hubs: the Hub's touchscreen layout

With a Harmony-NG hub, the card can follow the selected handset slot's activity order, screen buttons, number pad, favourites and device pages. Export the layout from the Hub:

1. On a machine with access to the Home Assistant configuration directory and the hub, run the export. Use the slot assigned to your touchscreen remote and add `--hub YOUR_HUB_ADDRESS` if Home Assistant has more than one Harmony NG entry.

   ```sh
   python cards/home-assistant/export-ng-layout.py --config-dir /config --slot 1 \
     --output /config/www/harmony-remote-ng/ng-layout.json
   ```

2. The card loads `ng-layout.json` from its own folder. Set `layout` on a card to use a different same-origin JSON file, for example for a second hub.

After changing the touchscreen mapping on the hub, rerun the export and reload the dashboard. The export includes labels, command names, bindings, layout settings and display icons. The hub credentials and low-level command definitions stay in Home Assistant and on the Hub. Keep private config files and rollback archives outside this repository.

The layout is optional. Without it, the card uses the activity and device lists the integration reports, plus any `activities` in the card config. Set `example_artwork: true` to reuse the original Neon icons for matching activity and device IDs and names.

## Second hub

`stock:` adds a second hub on stock firmware to the same card, selectable from the remote settings page. It takes `entity`, `devices`, `activities`, the order helpers, `console_url`, `status` and `name`. Set `backend: harmony_ng` inside it for a second Harmony-NG hub.

## Options

| Option | What it does |
|---|---|
| `entity` | The hub's remote entity. Required unless `demo: true`. |
| `backend` | `stock` or `harmony_ng`. Read from the entity's integration when left out. |
| `activity_entity` | A select entity to read the current activity from when the remote has none. |
| `layout` | Harmony-NG layout export, relative to the card module. Default `ng-layout.json`. |
| `name` | Label for this hub on the settings page. |
| `body` | `gloss-v5` (default), `gloss-v3` or `flat`. |
| `button_style` | `shaded` (default) or `flat`. The remote settings page can change it per browser. |
| `wordmark` | Text above the screen. Default `Harmony-NX`. |
| `console_url` | Opens from the LCD cog, for example the Harmony-NG web console. |
| `status` | `battery_entity`, `charging_entity` and `signal_entity` for the LCD status bar. |
| `home_controls` | `front_light`, `back_light`, `cover` and `cover_stop_scene` for the bottom cluster. |
| `demo` | Shows the Neon example and never calls Home Assistant. |

## LCD status bar

The LCD cog opens `console_url` in a new browser tab. The connection icon opens the remote settings: hub selector, button style and command log.

The clock uses Home Assistant's configured time zone. `status.battery_entity` and `status.charging_entity` show the handset's battery percentage and charging state. Set `status.signal_entity` if you have a handset signal-strength sensor in dBm or percent. Without that sensor, the bars show whether the hub is available to Home Assistant.

## Home control cluster

The bottom keys control Home Assistant entities from `home_controls`. Tap a light to select it, hold it to toggle it, then use the rocker for brightness. Tap the blind to select it, then use the rocker to open or close it. Tap it again to stop. Keys without an entity are dimmed.

## Source files

| File | What it is |
|---|---|
| [harmony-remote.html](harmony-remote.html) | Touchscreen markup, styles and the remote's behaviour. |
| [backends.js](backends.js) | Every Home Assistant read and service call, and the two backends. |
| [export-ng-layout.py](export-ng-layout.py) | Exports a Harmony-NG hub's touchscreen layout. |

`build.py` in the repository root combines these with the handset into `harmony-remote-ng-card.js`.
