# Projects

Deckery is an umbrella for several subprojects:

## Deckery Projects

### [Deckery HUD](deckery-hud.md)

A live overlay showing what every button does right now. Controls should be discoverable and explain themselves — for easier onboarding and faster recall.

<video src="https://github.com/user-attachments/assets/728cf2dc-443e-446e-8714-4931174684ad" controls autoplay loop muted></video>

The HUD reads makima's state snapshot and renders the current button map as a GTK4 Layer Shell overlay. It communicates back to makima via the control socket to pause remapping while the overlay is open, so button presses show up in the preview rather than firing real actions. Since 2.0 the default is the split design with selectable themes; the classic two-silhouette design (shown in the video) is still available. An always-on OSD shows held keys and action toasts. See [Deckery HUD](deckery-hud.md).

---

### [Makima Deckery](makima-deckery/index.md)

The input remapper. Two goals:

1. **Steam independence** — read the controller's raw HID reports (hidraw) directly, apply the config, emit keyboard/mouse events without Steam in the loop. No need to run Steam in the background to use the desktop efficiently.
2. **Richer control** — context-aware button layouts, per-app configs, touch and scroll gestures, and automations that go beyond what Steam Input allows.

On every input event, makima writes a fully-resolved state snapshot to `$XDG_RUNTIME_DIR/makima-state.json` for the HUD. The trackpads are exposed as standard uinput MT devices for libinput and gesture tools; with the shipped config (`combined_gesture_device = true`) they are also combined into a third virtual multi-touch device for two-finger gestures.

---

### [deckery-controller](deckery-controller.md)

Hardware abstraction library for the Steam Deck controller, part of the makima-deckery repo. Handles everything device-specific: hidraw discovery and I/O, decoding raw HID reports into input events, the Lizard Mode suppression heartbeat, click-pressure thresholds, and haptic feedback encoding. Controller I/O is hidraw-only; resuming after suspend is handled by makima itself.

---

### [Deckery Tray](deckery-tray.md)

The control panel for the entire Deckery stack, living in the KDE system tray. No terminal needed for day-to-day use.

![Deckery tray menu](../assets/tray-cropped.png)

The tray icon reflects the current system state at a glance: the normal dark icon when everything runs, orange when makima is paused or a service is down, red on failure, a gamepad icon in Gaming Mode, and a cyan badge when an update is available.

The menu provides:

- **Live service status** — colour-coded dot and state label for each service
- **Pause / Resume / Restart / Stop** controls for makima — context-sensitive, only the relevant action is shown
- **Restart HUD** and **Onscreen Display toggle**
- **Steam Input** status, with a one-click fix when Steam Input is still active on the desktop
- **Controller Bindings** — toggle modules and app configs, and open your config folder or the shipped configs
- **Update notifications** — checked shortly after login and hourly. On a packaged install they follow your Deckery COPR channel and **Update now** runs the system update; on a source install the tray runs `get.sh`. See [Updates](../reference/updates.md).

The tray also owns the systemd service hierarchy: `makima.service` and `deckery-hud.service` are both `BindsTo=deckery-tray.service` and `WantedBy=deckery-tray.service`, so starting the tray starts everything and stopping it stops everything cleanly. The package enables the tray for every user with the graphical session; no manual `systemctl --user enable` is needed.

---

### [Steam Deck Dotfiles](steamdeck-dotfiles/index.md)

An opinionated KDE Plasma desktop tuned for the Steam Deck's screen size and controller input — display scaling, window tiling, focus behaviour, power settings, and voice input, all documented and mostly scriptable. A useful starting point even if you only want to adopt one or two settings.

→ [Browse the repo](https://github.com/Plasma-Deckery/steamdeck-dotfiles) · [Full documentation](steamdeck-dotfiles/index.md)

---

## Forked Third-Party Tools

### [Kyanite](kyanite.md)

KWin script for dynamic workspace management, patched for single-column vertical grid layout. Kyanite ensures there is always a free workspace available, so you never have to manage workspaces manually. Vertical spaces let you rotate around the short edge of the screen.

---

### [maximized-window-gaps](maximized-window-gaps.md)

KWin script for configurable gaps around maximized windows, patched for correct behaviour on the Steam Deck screen geometry. It just looks better.

---

### [evdev (Plasma-Deckery fork)](https://github.com/Plasma-Deckery/evdev)

A minimal fork of the Rust [evdev](https://github.com/emberian/evdev) crate, based on release 0.12.1, with four additional keycodes for the Steam Deck back paddles:

| Keycode | Code | Button |
|---|---|---|
| `BTN_GRIPL` | `0x224` | L4 (top left) |
| `BTN_GRIPR` | `0x225` | R4 (top right) |
| `BTN_GRIPL2` | `0x226` | L5 (bottom left) |
| `BTN_GRIPR2` | `0x227` | R5 (bottom right) |

These codes were contributed upstream via [emberian/evdev#178](https://github.com/emberian/evdev/pull/178), which merged in May 2026 but has not yet appeared in a crates.io release. This fork exists solely to bridge that gap — it will be retired and replaced with the upstream crate as soon as a release including these codes is available.

---

## Third-Party Tools in Use

### [Kröhnkite](krohnkite.md)

KWin script for dynamic window tiling. With the right config, Kröhnkite can be driven entirely by controller shortcuts via makima-deckery — toggling fullscreen, switching tiling modes, and reordering layouts without a keyboard.

---

### [OpenWhispr](openwhispr.md)

On a handheld device without a physical keyboard, voice input is the practical text entry method when away from a desk. OpenWhispr is a hotkey-activated, bring-your-own-keys Whisper frontend that can also run fully locally. The steamdeck-dotfiles include an RNNoise configuration for outdoor use.

---

## Upstream Contributions

Changes contributed back to projects Deckery builds on:

| Project | PR | Description |
|---|---|---|
| cyber-sushi/makima | [#57](https://github.com/cyber-sushi/makima/pull/57) | Fix BTN_DPAD_* silently ignored in config |
| cyber-sushi/makima | [#58](https://github.com/cyber-sushi/makima/pull/58) | Fix x11rb::connect panic after suspend |
| emberian/evdev | [#178](https://github.com/emberian/evdev/pull/178) | Add BTN_GRIPL/R/L2/R2 keycodes for Steam Deck back paddles |
| MurderFromMars/Kyanite | [#3](https://github.com/MurderFromMars/Kyanite/pull/3) | Vertical grid layout for single-column workspace switching |
