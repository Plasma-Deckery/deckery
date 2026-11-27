# Deckery HUD

**Repository:** [Plasma-Deckery/deckery-hud](https://github.com/Plasma-Deckery/deckery-hud)

A live overlay for visualising and exploring your button config. See what every button does right now — controls should be discoverable and explain themselves, for easier onboarding and faster recall.

<video src="https://github.com/user-attachments/assets/728cf2dc-443e-446e-8714-4931174684ad" controls autoplay loop muted></video>

The HUD has two designs. **Split** is the default since 2.0: the controller is laid out along both screen edges, one element per button, with the legends in a centre column. **Classic** is the earlier design with two Steam Deck silhouettes. You can switch between them at runtime with the *Classic* button in the split HUD or the split button in the classic HUD, or with `design` in the [settings file](#settings).

## What it does

### Opening the HUD

Press **L3** to open the full HUD and press it again to close it. While it is open, makima is paused: you can press buttons to see what they do without triggering anything. L3 still works because the shipped binding is `no_pause`:

```toml
L3 = { run = ["deckery-hud-toggle"], no_pause = true, silent = true, label = "🎮 Toggle HUD" }
```

The HUD updates live from `$XDG_RUNTIME_DIR/makima-state.json`, which makima-deckery rewrites atomically on every input event. It shows the active modifiers, the held outputs, and the trackpad and stick positions.

### Split design

- One element per button, drawn from the Steam Deck artwork and pinned to its screen edge, with callout lines into the centre column.
- A breadcrumb row in the centre shows the focused application's config layer and the held modifiers.
- The centre column has a *Controls Active / Paused* badge, a close button, the *Classic* button and the *Theme* button.
- Seven built-in [themes](#themes).
- Each element is rendered into its own textures and composited on the GPU, so elements can fade and slide on their own.

#### Reveals

Without opening the full HUD, single elements appear on their own and fade out again when you let go:

| Reveal | Shows | Setting |
|---|---|---|
| Trackpad | a trackpad that has been in use for a moment, with its label; the dot follows the finger | `pad_enabled` |
| Gesture | both trackpads during a two-finger gesture, joined by a connector line | `gesture_enabled` |
| Modifier | the bindings of a modifier's layer while the modifier is held | `modifier_enabled` |
| App focus | when an app with its own commands gets focus, which buttons do something of their own there and which modifiers have their own combos; disappears after `app_focus_ms` or on the next press | `app_focus` |

With `breadcrumbs = true`, a reveal also shows the breadcrumb row. A reveal does not pause makima. All of these are in the `[reveal]` section of the settings file, together with the hold times and fade durations.

#### Themes

The split design comes with seven themes: **Wireframe** (the default), **Neon**, **Glass**, **Paper**, **Arcade**, **Terminal** and **Contrast**. The classic design always uses its own built-in look.

To pick one from the controller, open the theme mode with the *Theme* button in the HUD, or bind `deckery-hud-theme` to a button. The full HUD opens with a theme panel:

| Input | Effect |
|---|---|
| D-pad left/up, left stick left | previous theme, applied at once |
| D-pad right/down, left stick right | next theme |
| A | keep the theme |
| B | go back to the theme from before |

Closing the HUD keeps the theme that is on screen. The choice is saved as `theme` in the settings file.

**Your own themes** are TOML files in `~/.config/deckery-hud/themes/`. A file with the name of a built-in theme replaces it, any other name adds a theme. A theme can build on another with `extends = "<name>"` and list only what it changes; without `extends` it builds on Neon. The built-in themes in [`src/themes/`](https://github.com/Plasma-Deckery/deckery-hud/tree/main/src/themes) are examples, and the token reference is at the top of [`src/theme.py`](https://github.com/Plasma-Deckery/deckery-hud/blob/main/src/theme.py).

### Classic design

- Renders two Steam Deck silhouettes (front + back) with callout lines to button labels
- Center strip shows the active modifier state and the currently held output keys
- Trackpad and stick positions rendered as analog overlays on the silhouette
- Dot colours: **amber** = modifier held, **white** = button active, **gray** = unbound
- Small amber dot on buttons that would unlock a combo if held next (discoverable modifiers)
- Cyan underline diamond accent on modifier buttons that have app-specific combos — distinguishes app-tailored shortcuts from base-config combos at a glance
- The title bar has toggles for remapping and the OSD, and the button that switches to the split design

### OSD (On-Screen Display)

A transparent, input-transparent overlay that runs while the HUD is closed:

- Shows the currently held output keys as pills at the bottom of the screen
- Shows a toast for actions (key combo, command)
- `silent = true` bindings (e.g. mouse clicks) are left out of the OSD but still shown in the open HUD

In the split design the OSD stays up over the open HUD as well, in the theme's look: the split HUD draws no toasts or output pills of its own. How toasts and pills come and go is set with `[osd] animation`. The OSD can be turned off in the settings file, from the tray menu, or with the OSD toggle in the classic HUD; the choice is saved.

## Settings

The HUD's own settings live in `~/.config/deckery-hud/settings.toml`, not in `~/.config/deckery/` (makima loads every `.toml` there as a binding config). The file is created on first start with every setting commented out at its default. Changes take effect as soon as the file is saved. A missing key means its default, and a bad value only costs its own key.

| Key | Default | Meaning |
|---|---|---|
| `[layout] design` | `"split"` | `"split"` or `"classic"` |
| `[layout] theme` | `"wireframe"` | a built-in theme or one from `~/.config/deckery-hud/themes/` (split design only) |
| `[osd] enabled` | `true` | the OSD while the HUD is closed |
| `[osd] animation` | `"auto"` | `"pop"`, `"bubble-soft"`, `"slide"` or `"auto"` (pop in split, slide in classic) |
| `[osd] pill_scale` | `1.0` | size of the output pills |
| `[display] output` | `"auto"` | which screen: `"auto"` (KWin's active output), `"internal"` (the Deck) or `"external"` (the last connected external screen) |
| `[display] size` | `1.0` | size relative to the screen height; `1.0` is as large as on the Deck, on every screen |
| `[reveal] enabled` | `true` | main switch for [reveals](#reveals) |
| `[reveal] pad_enabled`, `gesture_enabled`, `modifier_enabled`, `app_focus` | `true` | the single reveals |
| `[reveal] breadcrumbs` | `true` | show the breadcrumb row with a reveal |
| `[reveal] app_focus_ms` | `3000` | how long the app-focus preview stays |
| `[reveal] hold_ms`, `gesture_hold_ms` | `750` | how long a pad, gesture or modifier is used before it appears |
| `[reveal] release_ms` | `250` | coming back within this time shows the group again without a new hold |
| `[reveal] slide_ms`, `fade_in_ms`, `fade_out_ms`, `crossfade_ms` | `260`, `200`, `200`, `200` | transition durations |
| `[debug] enabled` | `false` | extra diagnostic output in the log |

The toggle button itself is a makima binding (L3 in the shipped config, see above).

## Analog data and the HUD

Normally, makima does not write analog values (stick and trackpad positions) to the state JSON — doing so on every input event would produce too much data. The HUD switches makima's analog export on over IPC only while it needs it: in the classic design while the HUD is open, in the split design while a trackpad element is on screen (the full HUD or a trackpad or gesture reveal).

## Architecture

Built with GTK4 + gtk4-layer-shell (Wayland Layer Shell protocol). Two persistent windows:

| Window | Type | Input region |
|---|---|---|
| `Win` | HUD overlay | Only the visible controls take input |
| `OsdWin` | OSD overlay | None — fully click-through |

Both windows are layer-shell surfaces. The OSD runs at all times; the HUD is shown and hidden on demand.

```
makima-deckery ──► $XDG_RUNTIME_DIR/makima-state.json
                           │
                      deckery-hud
                    (GTK4, Layer Shell)
                  persistent D-Bus service
                           │
               ┌───────────┴───────────┐
             HUD window             OSD window
               │
     renderer_split.py (split)     makima IPC
     renderer.py (classic)         pause / resume / analog
```

## D-Bus interface

deckery-hud registers as `de.plasma_deckery.hud` on the session bus, object path `/de/plasma_deckery/hud`. Methods:

| Method | Effect | Helper |
|---|---|---|
| `Toggle` | Show the HUD if hidden, hide it if visible | `deckery-hud-toggle` |
| `Show` | Show the HUD | |
| `Hide` | Hide the HUD | |
| `ToggleOsd` | Turn the OSD on or off and save the choice (used by the tray) | |
| `ThemeMode` | Start the theme mode, or end it keeping the theme on screen (split design only) | `deckery-hud-theme` |

To call one from a binding, use a `run` binding with the helper, as the shipped L3 binding does with `deckery-hud-toggle`. Mark it `no_pause = true` if it should also work while the HUD is open. The other methods can be called with `gdbus call --session --dest de.plasma_deckery.hud --object-path /de/plasma_deckery/hud --method de.plasma_deckery.hud.<Method>`.

## State file

Watches `$XDG_RUNTIME_DIR/makima-state.json` via GLib FileMonitor. On change, updates the display without re-implementing any of makima's lookup logic. See [State JSON](../reference/state-json.md) for the full format.
