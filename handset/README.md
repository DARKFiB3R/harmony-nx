# harmony-handset

This is the Harmony-NX remote as a web component for any web page or app, allowing you to easily show the handset and react to its keys without writing any artwork code.

The component has no Home Assistant, Harmony-NG or Hub code. It reports which key was pressed, by Hub command name, and for how long. Your app decides what happens.

## Build and use

```sh
python build.py
```

This writes `harmony-handset.js` to the repository root. It is a single file with no dependencies. Load it as a module and add the element:

```html
<script type="module" src="harmony-handset.js"></script>

<harmony-handset body="gloss-v5" keys="shaded">
  <div slot="screen">Your touchscreen content</div>
</harmony-handset>

<script type="module">
  document.querySelector('harmony-handset').addEventListener('handset-press', event => {
    console.log(event.detail.command, event.detail.held + ' ms');
  });
</script>
```

## Attributes

| Attribute | Values | Default |
|---|---|---|
| `layout` | `home-assistant` | `home-assistant` |
| `body` | `gloss-v5`, `gloss-v3`, `flat` | `gloss-v5` |
| `keys` | `shaded`, `flat` | `shaded` |
| `wordmark` | any text, empty for none | `Harmony-NX` |

The `home-assistant` layout is the Harmony 950 with a number pad and Power in place of Exit. An exact 950 layout is planned. Each layout is one file in [layouts/](layouts/).

## Screen slot

Put the touchscreen content in `slot="screen"`. It fills the handset's width, and its height is up to you: the body grows with it. Gloss bodies draw their glass over the screen, inset by 1px for the screen's own border. If your screen has a different border width, set `--handset-glass-inset` on the `<harmony-handset>` element.

## Events

Both events bubble and cross shadow roots.

| Event | Detail | When |
|---|---|---|
| `handset-key` | `{command, phase, held}` | `phase` is `down` on press, then `up` when released on the key, or `cancel` when the pointer leaves it first. `held` is in milliseconds. |
| `handset-press` | `{command, held}` | Once per completed press, on release. |

Use `handset-key` for keys that repeat while held or tell a tap from a hold. Use `handset-press` for everything else. Enter and Space on a focused key send a press with `held` 0.

## Command names

| Keys | Commands |
|---|---|
| Top row | `PowerOff`, `Menu` |
| Transport | `SkipBack`, `Play`, `Pause`, `SkipForward`, `Record`, `Stop` |
| Navigation | `Activities`, `Devices`, `Mute`, `Back`, `VolumeUp`, `VolumeDown`, `ChannelUp`, `ChannelDown`, `DirectionUp`, `DirectionDown`, `DirectionLeft`, `DirectionRight`, `Select` |
| Guide keys | `DVR`, `Guide`, `Info` |
| Number pad | `0` to `9`, `Star`, `Pound` |
| Colour keys | `Red`, `Green`, `Yellow`, `Blue` |
| Home control | `Light1`, `Light2`, `Socket1`, `Socket2`, `HomePlus`, `HomeMinus` |

`Activities`, `Devices` and the home control keys are handset functions, not device commands. In the `home-assistant` layout, `Socket1` shows a blind and `Socket2` starts disabled. The `commands` property lists the names the current layout reports.

## Methods

| Method | Effect |
|---|---|
| `setKeyEnabled(command, enabled)` | A disabled key looks dimmed and ignores presses. |
| `setKeySelected(command, selected)` | Highlights a key, for example the light a rocker controls. |
