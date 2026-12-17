# HArmony Remote-NG

A Home Assistant dashboard card for a Harmony Hub running [Harmony-NG firmware](https://github.com/iranl/harmony-ng). It pairs the original Remote WIP button layout with an expanding Neon LCD. The touchscreen follows the selected handset slot’s activity order, screen buttons, number pad, favourites and device pages. Commands use Home Assistant’s signed-in session and the installed [Harmony NG integration](https://github.com/alexdelprete/ha-harmony-ng).

<table align="center">
  <tr>
    <th>Flat body and buttons<br>Minecraft concept</th>
    <th>Gloss v5 and Shaded buttons<br>Neon expanded</th>
    <th>Gloss v5 and Shaded buttons<br>Neon contracted</th>
  </tr>
  <tr>
    <td align="center" valign="top"><img src="docs/images/minecraft-flat-expanded.png" width="245" alt="Flat handset and Flat buttons with the expanded Minecraft-inspired LCD concept"></td>
    <td align="center" valign="top"><img src="docs/images/neon-expanded.png" width="245" alt="Gloss v5 handset and Shaded buttons with the expanded Neon LCD showing six activity tiles"></td>
    <td align="center" valign="top"><img src="docs/images/neon-collapsed.png" width="245" alt="Gloss v5 handset and Shaded buttons with the contracted Neon LCD showing the status and current activity"></td>
  </tr>
</table>

## Button layout

The overall design is based on the Harmony 950 remote. I added the numpad just because I could. The Back and Exit buttons did basically the same thing in my setup, so I kept a single Back button and replaced the Exit button with the Power button.

## Preview the Neon example

Use Python 3.10 or later. From the repository root, run:

```sh
python build-harmony-card.py
python -m http.server 8000
```

Open [the demo](http://localhost:8000/examples/preview.html) and expand the LCD. It uses the original 950 layout in [examples/neon-layout.json](examples/neon-layout.json), with artwork in [examples/neon/](examples/neon/). Demo mode never calls Home Assistant services.

## Install in Home Assistant

1. Install the [Harmony NG integration](https://github.com/alexdelprete/ha-harmony-ng) and add your hub.
2. Build the card with `python build-harmony-card.py`. Copy the generated module and the `neon/` and `examples/` directories into `/config/www/harmony-remote-ng/`. The assets and layout are resolved relative to the module, so an existing installation can keep its folder name.
3. On a machine with access to the Home Assistant configuration directory and the hub, run the export below. Use the slot assigned to your touchscreen remote and add `--hub YOUR_HUB_ADDRESS` if Home Assistant has multiple Harmony NG entries.

   ```sh
   python export-ng-layout.py --config-dir /config --slot 1 \
     --output /config/www/harmony-remote-ng/ng-layout.json
   ```

4. Register `/local/harmony-remote-ng/harmony-remote-ng-card.js` as a JavaScript module under **Settings → Dashboards → Resources**. Add the card to a panel view and substitute your Harmony NG remote entity:

   ```yaml
   type: custom:harmony-remote-ng-card
   entity: remote.harmony_ng
   ```

   Use [dashboard.json](dashboard.json) as a full dashboard example. The [original Lovelace configuration](examples/lovelace.yaml) shows optional settings for an activity-select entity, lights, a blind, and a second hub running stock Logitech firmware. Set `example_artwork: true` to reuse the original icons for matching activity and device IDs and names.

After changing the touchscreen mapping on the hub, rerun the export and reload the dashboard. A single installation can use more than one exported layout by setting `layout` on the corresponding card to a different same-origin JSON file. When replacing the generated module, update the resource URL’s `?v=` value to refresh the browser cache.

The export includes labels, command names, bindings, layout settings and display icons. The hub credentials and low-level command definitions stay in Home Assistant and on the Hub. Keep private config files and rollback archives outside this repository.

## LCD status bar

Set the card's `console_url` to your Harmony NG web console address. The LCD cog opens it in a new browser tab. The connection icon opens the hub selector and command log.

The clock uses Home Assistant's configured time zone. The optional `status.battery_entity` and `status.charging_entity` show the handset's battery percentage and charging state. Set `status.signal_entity` if you have a handset signal-strength sensor in dBm or percent. Without that sensor, the bars indicate whether the hub is available to Home Assistant.

## Button style

Open the remote settings from the LCD connection icon and choose **Flat** or **Shaded**. The choice is saved in that browser for this remote. Shaded is the initial style. Set `button_style: flat` in the card config to start with Flat.

## Artwork

The card build reads the [navigation drawing](artwork/navigation/handset-navigation.svg) and [gloss shells](artwork/shells/). It uses gloss v5, with v3 retained as an alternate.

Neon wallpaper, tiles and original icons by DARKFiB3R. See [asset licences and credits](neon/LICENSES.md) for bundled artwork and third-party notices.

## License

The original project code, documentation and artwork are available under the
[MIT License](LICENSE). Third-party assets retain the terms in
[neon/LICENSES.md](neon/LICENSES.md).
