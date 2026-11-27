# Progress & Challenges

## What works

| Area | Status |
|---|---|
| Buttons, D-Pad, back paddles, modifiers | ✅ Covered |
| Per-app button layouts | ✅ Covered |
| Lizard Mode suppression | ✅ Covered — hidraw heartbeat keeps Steam Deck controller in full mode |
| Suspend/resume reconnect | ✅ Covered — in-process reinit, ~1s recovery window |
| Trackpad cursor movement | ✅ Works — right trackpad as mouse via virtual MT device and libinput, or as an inertial trackball (`mode = "trackball"`, see [Trackball Mode](projects/makima-deckery/trackpad.md#trackball-mode)). |
| Trackpad scrolling | ✅ Works — two-finger gesture via virtual MT device. Better than Steam Input. Single-trackpad scroll may be added in the future. |
| Trackpad gestures (pinch-zoom, pan, scroll) | ✅ Works — both pads exposed as a combined two-finger MT device |
| Haptic feedback | ✅ Covered — pulses on trackpad clicks, gestures and movement, and on any binding through its `haptic` attribute (see [Bindings](projects/makima-deckery/bindings.md#haptic)). Pulse length, count and spacing are configurable as [pulse chains](reference/haptic-feedback.md); the gain field has no effect on Steam Deck hardware ([makima-deckery#20](https://github.com/Plasma-Deckery/makima-deckery/issues/20)) |
| Trackpad hardware settings | ✅ Partially covered — an explicit `click_pressure` is sent to the firmware, but whether the firmware applies the new threshold is not verified yet ([makima-deckery#26](https://github.com/Plasma-Deckery/makima-deckery/issues/26)). The shipped config sets it for the right pad (`click_pressure = 30000`). Separately, the right pad can need unusual force to click after a reboot ([makima-deckery#58](https://github.com/Plasma-Deckery/makima-deckery/issues/58)) |
| On-screen keyboard | ✅ Works — choose between the Steam keyboard (Steam+X) and the Plasma keyboard (enable in Settings) |
| Steam Input disable | ✅ Covered — via Steam's own configset mechanism; tray shows status and handles the transition |
| Gaming Mode | ✅ Covered — bindings switch off while a Steam game has focus, toggled by hand or detected automatically after a short delay; a game in the background is muted (see [Gaming Mode](projects/makima-deckery/gaming-mode.md)) |
| HUD | ✅ Covered — split design with seven themes, partial reveals and a settings file; the classic design is still available (see [Deckery HUD](projects/deckery-hud.md)) |
| System tray (service status, control, updates) | ✅ Covered — on a package install, updates follow the enabled COPR channel (stable or beta) |
| Installation | ✅ Covered — packages from COPR on Bazzite (`rpm-ostree`), the services start with the graphical session; `get.sh` script for other distros |

## Future work

| Area | Status |
|---|---|
| Gesture tool integration | 🔧 Forward gesture events to syngesture/fusuma/libinput-gestures via control socket ([makima-deckery#28](https://github.com/Plasma-Deckery/makima-deckery/issues/28)) |
| Controller-native authentication | 🔧 Lock screen PIN entry, sudo/polkit prompts ([Epic #17](https://github.com/Plasma-Deckery/deckery/issues/17)) |
| Accessibility tree navigation | 🔧 D-Pad navigation in native OS menus via AT-SPI2 ([Epic #22](https://github.com/Plasma-Deckery/deckery/issues/22)) |

## Open Challenges

Known hard problems that don't have a clean solution yet.

### Controller-native authentication input

Two places require a password or PIN without a keyboard: the lock screen, and system authentication prompts (sudo, polkit). The lock screen needs a controller-native PIN entry UI; sudo/polkit prompts need a controller-friendly equivalent. See [Epic #17](https://github.com/Plasma-Deckery/deckery/issues/17).

---

Further challenges and planned work are tracked in the [main Deckery issue tracker](https://github.com/Plasma-Deckery/deckery/issues).
