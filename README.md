# Harmony-NX

This is a Harmony remote design for any app that controls a Logitech Harmony Hub, allowing you to easily put the same handset, with a working touchscreen, in a Home Assistant dashboard, a desktop window or a hub console.

The remote is a web component, `<harmony-handset>`, with no controller code of its own. It draws the handset and reports which key was pressed and for how long. Each app decides what a key does. The first app is a Home Assistant card that works with hubs on stock Logitech firmware and with hubs running [Harmony-NG](https://github.com/iranl/harmony-ng).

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

## What is in this repository

| Path | What it is |
|---|---|
| [handset/](handset/) | The `<harmony-handset>` component: layouts, bodies, key styles and the screen slot. |
| [artwork/](artwork/) | The navigation drawing and the gloss shells the component is built from. |
| [cards/home-assistant/](cards/home-assistant/) | The Home Assistant card, its backends, examples and the Harmony-NG layout export. |
| [neon/](neon/), [examples/](examples/) | The Neon touchscreen theme and a demo layout. |
| [build.py](build.py) | Builds `harmony-handset.js` and the card module. |

## Button layout

The overall design is based on the Harmony 950 remote. I added the numpad just because I could. The Back and Exit buttons did basically the same thing in my setup, so I kept a single Back button and replaced the Exit button with the Power button. This is the `home-assistant` layout. An exact 950 layout is planned.

## Preview the Neon example

Use Python 3.10 or later. From the repository root, run:

```sh
python build.py
python -m http.server 8000
```

Open [the demo](http://localhost:8000/examples/preview.html) and expand the LCD. It uses the original 950 layout in [examples/neon-layout.json](examples/neon-layout.json), with artwork in [examples/neon/](examples/neon/). Demo mode never calls Home Assistant services.

## Home Assistant card

The card runs against either integration:

- **Stock Logitech firmware**, through Home Assistant's built-in [Logitech Harmony Hub](https://www.home-assistant.io/integrations/harmony/) integration. You list each activity's devices in the card config.
- **Harmony-NG firmware**, through the [Harmony NG integration](https://github.com/Harmony-NG/ha-harmony-ng). The card can also load the Hub's own touchscreen layout: screen buttons, favourites, number pad and device pages.

The card picks the backend from the entity's integration. See the [card's README](cards/home-assistant/README.md) to install it and for what each backend supports.

## Use the handset in another app

Run `python build.py` and copy `harmony-handset.js` into your app. The [handset README](handset/README.md) lists its attributes, events and methods.

## Artwork

The build reads the [navigation drawing](artwork/navigation/handset-navigation.svg) and the [gloss shells](artwork/shells/). Gloss v5 is the default body. Gloss v3 and a flat body are alternatives.

Neon wallpaper, tiles and original icons by DARKFiB3R. See [asset licences and credits](neon/LICENSES.md) for bundled artwork and third-party notices.

## License

The original project code, documentation and artwork are available under the
[MIT License](LICENSE). Third-party assets retain the terms in
[neon/LICENSES.md](neon/LICENSES.md).
