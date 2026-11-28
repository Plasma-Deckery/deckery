# Bindings

Bindings map controller buttons to output actions. The simple form is a bare array; the extended form is an inline table that supports additional attributes.

## Simple form

```toml
[remap]
A = ["KEY_ENTER"]
L1-X = ["KEY_LEFTCTRL", "KEY_C"]

[commands]
L3 = ["deckery-hud-toggle"]
```

Keys in `[remap]` emit keyboard/mouse events. Keys in `[commands]` run shell commands or D-Bus calls. Combo bindings use `-` as separator: `L1-X` means L1 held, then X pressed.

Button names are the aliases the base config declares (`A`, `L1`, `QAM`, …). The kernel names behind them (`BTN_SOUTH`, `BTN_TL`, …) work too.

Each string in a `[commands]` list is one shell command line. makima runs each in its own shell (`sh -c`, in a `systemd-run --user --scope`), so `;`, `&&` and `|` work inside one entry. The press does not wait for it. If a command fails, the error goes to the journal and `state.json` gets a `last_action` of type `"error"` naming the binding, which the HUD shows as a toast.

While a modifier is held and no combo for it exists, a button falls back to its own base binding — for remaps and commands alike. With L1 held, L3 still toggles the HUD unless something binds `L1-L3`.

## Extended form

```toml
[remap]
L1-X = { keys = ["KEY_LEFTCTRL", "KEY_C"], label = "Copy" }

[commands]
L3 = { run = ["deckery-hud-toggle"], no_pause = true, label = "Toggle HUD" }
```

## Binding attributes

| Attribute | Type | Applies to | Description |
|---|---|---|---|
| `keys` | array | remap | The key output (replaces the bare array) |
| `run` | array | command | The command to execute (replaces the bare array) |
| `label` | string | both | Human-readable name exported to the HUD and OSD |
| `no_pause` | bool | both | Fires even when makima is paused (e.g. HUD open). Default: false. |
| `while_gaming` | bool | both | Not suppressed in Gaming Mode — active during normal use and also in Gaming Mode. Default: false. |
| `haptic` | table | both | Feedback the controller plays when the binding fires. See [`haptic`](#haptic) below. |
| `note` | string | both | Short second line the HUD shows under the label: how the action is used, not what it does (e.g. `"hold"` for push-to-talk). Kept apart from `label`, so OSD toasts stay clean. |
| `silent` | bool | both | Never raises an OSD toast; the HUD still shows the binding while it is open. Default: false. Used for the mouse buttons and the HUD toggle. |

## Labels in the HUD

When a binding has a `label`, the HUD displays that string instead of the raw key name. This makes the overlay readable for non-technical users:

- Without label: `L1-X` → `KEY_LEFTCTRL KEY_C`
- With label: `L1 + X` → `Copy`

A label may start with one Unicode symbol and a space (`"☀ Brightness Up"`). The HUD shows that symbol as an icon beside the text; a toast shows it as part of the label. Three symbols stand for KDE's Breeze icons: `▦` virtual desktop, `✣` activity, `🗔` window; combined with an arrow they form one icon (`"🗔▦⮝ Window to Previous Desktop"`).

Labels also appear in OSD toasts — for combos, commands and hints. A plain single-button binding does not raise a toast even when it has a label, or every press would; `silent = true` suppresses the toast for the rest.

A `note` adds a smaller, dimmed second line under the label in the HUD — for how a binding is used rather than what it does:

```toml
L1-R5 = { keys = ["KEY_LEFTCTRL", "KEY_PAGEDOWN"], label = "Text to Speech (Ctrl+PgDn)", note = "hold" }
```

Like a label, it belongs to the action: an app override that replaces the binding drops it unless the override gives its own.

## `no_pause`

By default, all bindings are suppressed while makima is paused (e.g. when the HUD is open in dry-run mode). Setting `no_pause = true` on a binding exempts it from this — it fires regardless of pause state.

The HUD toggle binding itself must always use `no_pause = true`, otherwise pressing L3 while the HUD is open would do nothing. The shipped base config also marks L2/R2 (mouse buttons) `no_pause`, so the overlay stays clickable.

```toml
[commands]
L3 = { run = ["deckery-hud-toggle"], no_pause = true, silent = true, label = "Toggle HUD" }
```

What a pause does to keys that are down:

- **At the pause**, every output key makima is holding goes up at once — including the output of a `no_pause` binding, so a drag on R2 is dropped rather than left holding the mouse button in another window.
- **What you are holding is kept.** A layer key such as L1 held while the HUD opens is still that layer when it closes, and a modifier held across the pause does not tap when you let it go.
- **The resume sends nothing.** A key that was lifted at the pause is not pressed again, and releasing its button afterwards sends nothing either.

## `while_gaming`

By default, all bindings are suppressed while Gaming Mode is active. Bindings tagged `while_gaming = true` are exempt — they continue to fire in Gaming Mode just as they do in normal desktop use. The shipped base config uses it for the QAM layer (brightness, track skipping, mute), the controls you reach for during a game:

```toml
[remap]
QAM-Up = { keys = ["KEY_BRIGHTNESSUP"], while_gaming = true, label = "☀ Brightness Up" }
```

See [Gaming Mode](gaming-mode.md) for more.

## `haptic`

A binding can make the controller buzz when it fires — a tick under your finger, the way Steam ticks when a trigger used as a mouse button clicks. The shipped base config does exactly that for the mouse buttons on L2 and R2:

```toml
[remap]
L2 = { keys = ["BTN_RIGHT"], no_pause = true, silent = true, haptic = { pad = "left" } }
R2 = { keys = ["BTN_LEFT"],  no_pause = true, silent = true, haptic = { pad = "right" } }
```

`pad` is the side you feel it on: `left`, `right` or `both` (default `both`). With nothing else given, it plays the default pulse — 8 ms on, 8 ms off, three times — which was tuned on the Deck against the click buzz of Steam's Lizard Mode. To change the feel, give the pulse fields inline:

```toml
R2 = { keys = ["BTN_LEFT"], haptic = { pad = "right", duration_us = 3000, count = 1 } }
```

or a full chain, in the same form every other haptic in the config takes:

```toml
haptic = { pad = "both", chain = [{ duration_us = 8000, pause_ms = 150 }, { duration_us = 8000 }] }
```

Pulse fields and `chain` are mutually exclusive, and an unknown field is an error rather than a silent fall-back to the default — `duraton_us` would otherwise just play the default pulse. `gain_db` is accepted but has no perceptible effect on Steam Deck hardware.

When it plays:

- **On the press only.** A held key repeating, or the release, is not a click.
- **Only when the binding actually fires.** A press swallowed by pause does not buzz, unless the binding is `no_pause`. In Gaming Mode only `while_gaming` bindings fire, so only they can buzz.
- **Only for the binding it is written on.** With L1 held, `L1-R2` is a different binding from `R2` and does not borrow its tick. If no `L1-R2` exists and `R2` fires as the fallback, `R2`'s tick plays — it is `R2` that fired.
- **Modules and app overrides** carry it like a label: a binding an app replaces loses the old haptic unless the app gives its own.

