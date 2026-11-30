# Architecture

## Service hierarchy

```
graphical-session.target          ← desktop session; the tray skips itself while gamescope-session* is active
    └── deckery-tray.service      ← starts on login, manages the stack
            ├── makima.service         (BindsTo tray — cannot run without it)
            └── deckery-hud.service    (BindsTo tray — cannot run without it)
```

`deckery-tray.service` is `After=` and `BindsTo=graphical-session.target`. The package enables it vendor-side, through a link in `/usr/lib/systemd/user/graphical-session.target.wants/`, so no `systemctl --user enable` is needed; makima and deckery-hud are `WantedBy=deckery-tray.service`. An `ExecCondition` guard skips the start while any `gamescope-session*` user unit is active, so in Gaming Mode Deckery does not start and does not interfere with Gamescope; a failed condition skips the service cleanly without a restart loop.

Up to deckery-tray 0.4.0 the tray was `WantedBy=plasma-core.target` and enabled by hand. A `plasma-core.target.wants/deckery-tray.service` link left in `~/.config/systemd/user/` from that time would form an ordering cycle with `graphical-session.target`, so `deckery-tray-migrate.service` removes it on login.

## Data flow

```
Steam Deck: /dev/hidraw* (deckery-controller)   other devices: /dev/input/event* (evdev)
       │
       └─ makima-deckery ───────────────────► virtual keyboard / mouse
               │                             └─► virtual trackpad MT devices
               │                                          │
               │                                          └─► libinput / gesture tools
               │
               ├─ $XDG_RUNTIME_DIR/makima-state.json ──► deckery-hud (live overlay)
               │                                    └──► deckery-tray (status)
               └─ $XDG_RUNTIME_DIR/makima-control.sock
                                          ◄── deckery-tray (pause, Gaming Mode,
                                              switching configs and groups)
                                          ◄── deckery-hud (pause, analog export)
```

There is no request/response in this picture, and that is deliberate. The one exception is the [override session](ipc.md#override-session), whose commands are answered, because the onboarding tour has to know whether a step was accepted. The tray sends a command and then reads the result out of `state.json` like any other observer. One writer, one truth — which is what keeps a reload and a restart from ever disagreeing about which configs are active, and why an operation like "switch a whole exclusive group off" is resolved inside makima rather than assembled from several tray commands.

## Config flow

Configs are not part of the runtime picture above; they are resolved before an event is ever translated.

```
~/.local/share/deckery/deckery/configs   (shipped — replaced on every update)
/usr/share/deckery/configs               (shipped, RPM install)
~/.config/deckery                        (yours — makima writes only README.md and preferences.toml)
       │
       └─► ConfigRegistry ──► apply_preferences (preferences.toml)
                  │
                  └─► resolve(base, focused window) ──► Arc<Config> ──► EventReader
```

Every `.toml` in either directory is picked up by being there — there is no include list and nothing is registered anywhere. A file's role follows from its content: a `[device]` section makes it a base config, `match_window_class` an app override, anything else a plain module merged into every base config.

Entries are keyed by file base name and the shipped root is read first, so a file of yours replaces the shipped one of the same name — **if it parses**. When it does not, the shipped config stays in effect and the entry carries a warning naming the file that was skipped.

`resolve()` is memoised per `(base config, window class)`, because it runs on the input path and the merged config holds several maps that would otherwise be deep-copied on every key press. Any change that could affect the answer — a file written, a config toggled, the compositor detected — clears the memo.

See [Configuration](../configuration.md) for the layering rules and [Config Registry architecture](https://github.com/Plasma-Deckery/makima-deckery/blob/main/docs/config-registry.md) for the implementation.

## Where the code lives

**makima-deckery** (Rust), the parts worth knowing before reading it:

| Area | Files |
|---|---|
| Config | `config.rs` (parse + merge), `config_registry.rs` (discovery, layering, activation), `preferences.rs`, `resolver.rs` (which binding a press resolves to), `settings.rs` (`[settings]` values and their defaults) |
| Session | `session.rs` — what desktop session this is and what is focused; `desktop_detect.rs` — which desktop is running (`XDG_CURRENT_DESKTOP`, first supported entry of a list, else the running `kwin_wayland` / `Hyprland` / `sway` / `niri` process). Neither depends on anything else in the crate |
| Devices | `udev_monitor.rs` (watches udev, reinit on error or resume), `resume_watcher.rs` (logind `PrepareForSleep`), `device_tasks.rs` (starts and restarts a device's tasks), `virtual_devices.rs` |
| Input | `event_loop/` — one device's reader: `read_event.rs` (raw events in), `convert_event.rs` (what an event means), `sticks.rs` (cursor/scroll loops), `ipc.rs` (the command grammar, and what a pause does to the reader), `override_hooks.rs` (the reader's part in an override session), `state.rs` (what the overlay reads); `decode.rs` (raw Steam Deck event → logical event, pure) |
| Control socket | `control_socket.rs` (carries out every command, names the sender in the journal), `process_switches.rs` and `analog_export.rs` (pause, Gaming Mode requests, analog export — process-wide), `override_session/` (the onboarding tour's layer over the configs) |
| Decisions | `machine.rs` (pure decisions: emit, pause, Gaming Mode, haptics), `ledger.rs` (every pressed output key; the only source of key-ups) |
| Output | `output/` — `action.rs` (effects as data), `outputs.rs` (the ports: uinput devices, state, commands, internal, haptics, plus a tap for logs and tests); `subprocess.rs` (runs command bindings) |
| Trackpads | `device_session.rs` (pad setup), `trackpad.rs`, `trackpad_router.rs`, `mt_trackpad.rs`, `gesture_pad.rs`, `trackball.rs`, `scroll_pad.rs` (placeholder), `pad_keys.rs` (the keys some pad mode reads), `kde_input_defaults.rs` |
| Gaming Mode | `game_focus.rs` (which game is focused, with the focus delay), `steam_detector.rs`, `auto_mute.rs` + `auto_mute/` (PipeWire) |
| Compositor | `compositor/` — one adapter per desktop: `kde.rs` (KWin script), `hyprland.rs` (IPC sockets under `$XDG_RUNTIME_DIR/hypr/<signature>/`, `/tmp/hypr/` for older Hyprland), `fallback.rs` (sway, niri: polling). See [Plain modules](../configuration.md#plain-modules) for how the detected desktop gates `requires_compositor` |
| State out | `state_export.rs` (build the snapshot), `state_writer.rs` (write it, skipping unchanged content) |
| Controller | `deckery-controller/` — separate crate for the Deck's hidraw I/O, see [deckery-controller](../projects/deckery-controller.md) |

**deckery** (Python/GTK3): `tray/deckery-tray.py` is the applet and the only reader of systemd state; `tray/config_menu.py` owns the Controller Bindings submenu; `tray/setup/` is the onboarding wizard, one module per page.
