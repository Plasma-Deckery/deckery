# Steam Input Desktop Config — Mapping Reference

## How Deckery handles Steam Input

Deckery disables ALL Steam Desktop Input by using Steam's own **Local Selection** mechanism. It writes a single entry into `configset_controller_neptune.vdf` (App ID 413080 — Steam's universal internal ID for the Desktop controller config) that points Steam's Desktop controller profile to its built-in `empty.vdf`, which contains no bindings at all. No sudo is required and Steam updates work normally.

The result is that Steam applies zero button mappings in desktop mode. Makima takes over full input handling instead.

When a Steam game is launched, makima automatically detects it via the Steam process tree (`reaper → steam` ancestor chain) and switches to **Gaming Mode** — it stops remapping (except `while_gaming` bindings) so the game receives the controller through Steam Input. See [Gaming Mode](../projects/makima-deckery/gaming-mode.md) for details.

## Reference: Steam's default Desktop layout

The tables below document what Steam's **default** Desktop controller layout (`controller_base/desktop_neptune.vdf`, revision 36) contains. None of these mappings are active when Deckery is configured — they are kept here for reference, e.g. to compare with Deckery's own defaults.

## Active groups (default preset)

| group_source_binding | Hardware | Group ID | Mode |
|---|---|---|---|
| switch active | Buttons (L1, R1, L4, L5, R4, R5, Start, Select, Steam) | 7 | switches |
| button_diamond active | ABXY | 0 | four_buttons |
| left_trackpad active | Left trackpad | 26 | scrollwheel |
| right_trackpad active | Right trackpad | 14 | absolute_mouse |
| joystick active | Left stick | 27 | dpad (arrow keys) |
| right_joystick active | Right stick | 25 | joystick_mouse |
| left_trigger active | L2 | 4 | trigger |
| right_trigger active | R2 | 5 | trigger |
| dpad active | D-Pad | 9 | dpad |

## Button mappings (group 7: switches)

The paddles L4/R4 are the upper pair, which Steam calls `*_upper`.

| Button | Steam name | Key |
|---|---|---|
| L1 | left_bumper | `LEFT_CONTROL` |
| R1 | right_bumper | `LEFT_ALT` |
| Select | button_escape | `ESCAPE` |
| Start | button_menu | `TAB` |
| L4 | button_back_left_upper | `LEFT_SHIFT` |
| L5 | button_back_left | `LEFT_WINDOWS` (Super) |
| R4 | button_back_right_upper | `PAGE_UP` |
| R5 | button_back_right | `PAGE_DOWN` |
| Steam | button_capture | `system_key_1` |

## ABXY (group 0: four_buttons)

| Button | Key |
|---|---|
| A | `RETURN` |
| B | `ESCAPE` |
| X | `SHOW_KEYBOARD` (on-screen keyboard) |
| Y | `SPACE` |

## Triggers, sticks and trackpads

| Input | Output |
|---|---|
| L2 (group 4, trigger) | `mouse_button RIGHT` |
| R2 (group 5, trigger) | `mouse_button LEFT` |
| Right trackpad (group 14, absolute_mouse) | Cursor movement; click = `mouse_button LEFT` |
| Right stick (group 25, joystick_mouse) | Mouse movement; R3 = `mouse_button LEFT` |
| Left trackpad (group 26, scrollwheel) | Scroll by circling; click = `mouse_button MIDDLE` |
| Left stick (group 27, dpad) | Arrow keys |
| D-Pad (group 9, dpad) | Arrow keys |

L1 + R5 in this layout gives Ctrl + PageDown. Deckery keeps that combination for voice input (OpenWhispr): `L1-R5` in the shipped `Voice Control.toml`.
