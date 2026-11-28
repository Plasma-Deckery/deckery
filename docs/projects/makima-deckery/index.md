# Makima Deckery

**Repository:** [Plasma-Deckery/makima-deckery](https://github.com/Plasma-Deckery/makima-deckery)
**Fork of:** [cyber-sushi/makima](https://github.com/cyber-sushi/makima)

The heart of Deckery — the input remapper. Reads the Steam Deck's controller reports directly from hidraw (other devices: evdev), applies a TOML config, and emits keyboard/mouse events via uinput. Supports per-app layouts, modifier keys, trackpad modes and trackpad gesture devices.

## What it does

- **Steam independence** — reads the Deck's hidraw reports directly (other controllers through `/dev/input/event*`), no Steam Input in the loop
- **Context-aware layouts** — per-app configs loaded automatically based on the focused window, with config inheritance so overrides only declare what differs
- **Modifier keys** — hold a button to activate a second layer of bindings
- **Trackpad modes** — each pad is a standard uinput multi-touch device for libinput and gesture tools (`mt-trackpad`), a trackball, or off; both pads together can form one gesture device
- **HUD state export** — writes a fully-resolved state snapshot to `$XDG_RUNTIME_DIR/makima-state.json` on every input event for deckery-hud to consume
- **IPC control socket** — pause, resume, and switch configs on or off at runtime via `$XDG_RUNTIME_DIR/makima-control.sock`

## What's different from upstream

| Change | Description |
|---|---|
| Bug fixes | D-Pad remapping, x11rb Wayland crash, evdev reconnect on device error |
| Event-driven window focus | KWin D-Bus script (KDE) or Hyprland's event socket replaces `kdotool` subprocess spawning — no polling, no latency. The desktop is detected from the session environment, or from the running compositor process |
| Config inheritance | App overrides only declare what differs; base config is merged at runtime |
| Config registry | Configs discovered from two directories rather than an include list, layered by who wrote them, with enable/disable IPC, exclusive groups, and live `state.json` export — see [App Config](app-config.md) and [Config Registry architecture](https://github.com/Plasma-Deckery/makima-deckery/blob/main/docs/config-registry.md) |
| Binding attributes | `label`, `note`, `silent`, `haptic`, `no_pause`, `while_gaming` per binding — see [Bindings](bindings.md) |
| Gaming Mode | Double-click trigger + Steam auto-detection with a focus delay, optional auto-mute of an unfocused game — see [Gaming Mode](gaming-mode.md) |
| State export | `$XDG_RUNTIME_DIR/makima-state.json` including `lifecycle`, `errors`, `configs` — see [State JSON](../../reference/state-json.md) |
| Trackpad modes | Pads emulated as standard system touchpad devices, or run as a trackball, with haptic ticks — see [Trackpad](trackpad.md) |
| Control socket | Pause/resume, Gaming Mode, enabling single configs or whole exclusive groups, analog export — see [IPC](../../reference/ipc.md) |
| Reinitializing lifecycle | After device reconnect or resume, emits `lifecycle: "reinitializing"` so the tray can show amber without a spurious error |
| Steam Deck keycodes | `BTN_GRIPL/R/L2/R2` for back paddles via patched `evdev` crate |
| Test suite | Unit tests for config registry, resolver, state export, config parsing, trackpad routing and haptic encoding, plus end-to-end tests that drive the real event loop with synthetic button presses |

## Bug fixes submitted upstream

| Fix | PR | Why |
|---|---|---|
| `BTN_DPAD_*` keys silently ignored in config | [#57](https://github.com/cyber-sushi/makima/pull/57) | D-Pad buttons were classified as axes, making them impossible to remap |
| `x11rb::connect()` panic on Wayland after suspend | [#58](https://github.com/cyber-sushi/makima/pull/58) | Caused the worker thread to die silently; service appeared active but processed no events |
| Evdev fd reconnect on device read error | — | When the evdev stream returns an I/O error (e.g. USB hotplug), makima now reinitialises automatically instead of silently stopping |

## Sleep / resume behaviour

The Steam Deck's input fd freezes silently on suspend — makima receives no error and cannot self-recover. Makima subscribes to the `PrepareForSleep(false)` D-Bus signal from `org.freedesktop.login1` in-process (`src/resume_watcher.rs`) and reinitialises the evdev/hidraw reader on resume without restarting the process. Crucially, the virtual uinput devices (the `Deckery *` trackpad nodes that libinput tracks) are kept alive across the reinit — only the physical-device reader is re-attached. This avoids the several-second dead zone that libinput would otherwise need to rediscover a freshly recreated uinput device.

The former external `makima-resume-watcher.service` companion unit (bash script + `dbus-monitor` + blind `sleep 2` + `systemctl restart`) has been removed. `install.sh` disables and deletes any previously installed copy automatically.

## Relationship to upstream

Bug fixes are submitted to upstream as PRs. Features specific to the Deckery architecture (state export, IPC, trackpad emulation) are maintained here; an upstream proposal may follow once the design stabilises.
