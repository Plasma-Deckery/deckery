# deckery-tray

**Repository:** [Plasma-Deckery/deckery](https://github.com/Plasma-Deckery/deckery) (bundled in the main repo, under `tray/`)

System tray applet that monitors and controls the full Deckery stack from a single icon in the KDE panel.

![Deckery tray menu](../assets/tray-cropped.png)

## What it does

The menu, top to bottom:

- **Header**: "Deckery vX.Y.Z" (greyed out), the installed version.
- **Deckery status**: live state of makima (see the table below). A red state opens makima's full message on click.
- **Pause / Resume / Restart / Start / Stop Deckery**: only the items that fit the current state are shown. Pause and Resume send `pause` / `resume` over the makima IPC socket without restarting the service; Restart, Start and Stop control `makima.service` via systemd. **Quit Gaming Mode** replaces them while Gaming Mode is active and sends `gaming_mode disable`.
- **HUD status**: state of `deckery-hud.service`; a click toggles the HUD (D-Bus `Toggle`). **Restart HUD** restarts the unit. **Onscreen Display** is a checkbox that toggles the HUD's on-screen display (D-Bus `ToggleOsd`).
- **Steam Input**: "disabled" (green), "not logged in" (green, Steam was never logged in, nothing to do), "config missing" (amber) or "still active — click to disable" (amber). Clicking the last one shuts Steam down (`steam -shutdown`, then `pkill` after 5 seconds), writes the `configset_controller_neptune.vdf` entry that points Steam's Desktop controller profile to `empty.vdf`, and turns the row green. Steam is not restarted.
- **Controller Bindings**: submenu listing all known configs with live status, modules indented under the base config they apply to and app overrides under an "Apps" heading; modules and app overrides toggle with a checkbox, mutually exclusive modules are a submenu of radio items instead; a row with a problem carries `⚠️` or `🛑` and opens a scrollable dialog on click. The submenu also holds **Open my configs** and **Open shipped configs**, which open either directory in the file manager.
- **Updates**: "Check for Updates" and the states that follow it. On a packaged (RPM) install it follows the enabled Deckery COPR channel and offers **Update now**, which runs `rpm-ostree refresh-md -f` and then `rpm-ostree upgrade` in a terminal, followed by "Restart to finish updating to vX.Y.Z". On a source install it compares git tags and runs `get.sh`. See [Updates](../reference/updates.md) for both flows.
- **Support Development ☕**, **Report a Bug**, **Propose a Feature**: open Ko-fi and the GitHub Discussions page in the browser.
- **Quit Deckery**: stops `makima.service` and `deckery-hud.service` and quits the tray.

On start the tray also puts a `deckery.desktop` launcher on `~/Desktop` if that folder exists and has none yet.

## Tray icon states

| Icon | Condition |
|---|---|
| Error (red) | Any service failed; no device found (`errors.no_device`); base config parse error (`errors.base_config`) |
| Gaming (amber, gamepad) | Gaming Mode active |
| Warning (orange) | Any service not active; makima paused; makima reinitializing after device reconnect/resume (`lifecycle: "starting"` or `"reinitializing"`); Steam Input still active |
| Update (dark, cyan badge) | An update is available, or downloaded and waiting for a restart |
| Normal (dark) | Everything active, no errors |

The first matching row wins, so an error outranks Gaming Mode, Gaming Mode outranks a warning, and a warning outranks the update badge. The indicator's title is always "Deckery"; the icon description names the state ("Deckery: running", "Deckery: needs attention", "Deckery: error", "Deckery: gaming mode", "Deckery: update available").

## Architecture

Built with GTK3 + AyatanaAppIndicator3.

### Packaged and source units

On an RPM install (the `deckery-tray` package) it runs directly on the host: `packaging/deckery-tray.service` starts `/usr/bin/python3 /usr/lib/deckery/tray/deckery-tray.py` with `PYTHONPATH=/usr/lib/deckery/tray`. No container is involved.

**Service hierarchy:**

```
graphical-session.target  ← desktop session; the tray skips itself while gamescope-session* is active
    └── deckery-tray.service  ← starts on login
            ├── makima.service       (BindsTo tray — cannot run without it)
            └── deckery-hud.service  (BindsTo tray — cannot run without it)
```

`deckery-tray.service` is `After=` and `BindsTo=graphical-session.target`. The package enables it vendor-side, through a link in `/usr/lib/systemd/user/graphical-session.target.wants/`, so no `systemctl --user enable` is needed; makima and deckery-hud are pulled in the same way, through links in `/usr/lib/systemd/user/deckery-tray.service.wants/` (their units are `WantedBy=deckery-tray.service`). An `ExecCondition` guard skips the start while any `gamescope-session*` user unit is active, so in Gaming Mode Deckery does not start and does not interfere with Gamescope; a failed condition skips the service cleanly without a restart loop.

Up to deckery-tray 0.4.0 the tray was `WantedBy=plasma-core.target` and enabled by hand. A `plasma-core.target.wants/deckery-tray.service` link left in `~/.config/systemd/user/` from that time would form an ordering cycle with `graphical-session.target`, so `deckery-tray-migrate.service` (shipped with the package since 0.5.0, [issue #77](https://github.com/Plasma-Deckery/deckery/issues/77)) removes it at login. It is pulled in by `default.target` and, as a fallback, by `graphical-session.target`; it only runs while the stale link exists, runs `systemctl --user daemon-reload`, and starts the tray if the desktop session is already up.

To opt out for one user: `systemctl --user mask deckery-tray.service`.

The `deckery-tray` package requires `makima-deckery` and `deckery-hud` of at least its own version and below the next minor version (`< %{next_minor}`, currently 2.1), the same lockstep bounds as the `deckery` meta-package. The tray reads makima's socket and state format, so a mix of minor versions cannot be installed.

**Source install (install.sh):** `install.sh` links `systemd/deckery-tray.service` into `~/.config/systemd/user/` and enables it with `systemctl --user enable`. That unit has the same `[Unit]` section and `ExecCondition`, but runs the tray inside the `deckery` distrobox container: `ExecStartPre=/usr/bin/podman start deckery`, then `ExecStart=%h/.local/bin/deckery-tray`, a symlink to the `deckery-tray-launch` wrapper, which runs `distrobox enter deckery -- python3 <repo>/tray/deckery-tray.py`. Starting the container from the tray unit puts its main `conmon` process in the tray's cgroup, so stopping the tray also stops the container. makima and the HUD get their own source units from their repos (`makima-deckery/systemd/makima.service`, `deckery-hud/systemd/deckery-hud.service`), with the same `BindsTo=` / `WantedBy=deckery-tray.service` as the packaged ones but binaries under `~/.local/bin`, and are enabled with `systemctl --user enable`.

**State tracking:**

| Source | Used for |
|---|---|
| `systemctl --user is-active` | Running state of makima and deckery-hud |
| `$XDG_RUNTIME_DIR/makima-state.json` | `paused`, `gaming_mode`, `lifecycle`, `errors`, `configs`, config roots |
| `$XDG_RUNTIME_DIR/makima-control.sock` | Sending IPC commands (pause / resume, `gaming_mode disable`, `config enable\|disable`, `config group enable\|disable`) |
| `configset_controller_neptune.vdf` | Steam Input configured state |

Service states and the Steam Input state are polled every 2 seconds.

Status updates run on a background thread to keep the GTK main loop responsive. A `Gio.FileMonitor` on the directory that holds `makima-state.json` (a file monitor would lose the file after makima's atomic rename) triggers an immediate debounced refresh (120 ms window) whenever the file changes — pause state changes appear in the menu within milliseconds.

**Makima service menu item** displays a per-state label based on `state.json`:

| Condition | Dot colour | Label shown |
|---|---|---|
| Gaming Mode | gaming | `Gaming Mode` |
| paused | amber | `paused` |
| `lifecycle` is `"starting"` or `"reinitializing"` | amber | `reinitializing…` |
| `errors.no_device` present | red | `no device` |
| `errors.base_config` present | red | `config error` |
| ready, no errors | green | `active` |

The row is checked in that order, so Gaming Mode and a pause outrank a startup
in progress.

Both red states append `— click for details`, and the row opens the message
makima wrote behind them: which `[device] names` list to check, or which file
failed to parse. The two words alone cannot carry that, and the row is
clickable in every state — greying it out would read as "unavailable", and a
click with nothing to report does nothing.

When `errors.no_device` is set, **Pause Deckery** is hidden from the menu — pausing an input mapper that has no device is meaningless.

**Controller Bindings submenu (`config_menu.py`):**

The submenu is managed by a dedicated `ConfigSubmenu` class in `tray/config_menu.py`. It holds one permanent slot per config name (a `CheckMenuItem`/`MenuItem` pair). Slots are created at startup from the initial `state.json` read; if a new config appears at runtime a slot is created live. Slots are never destroyed: a removed config's slot leaves the menu and comes back if the config returns.

Members of an `exclusive_group` get a `RadioMenuItem` instead, inside a submenu
of their own whose parent item names the active member ("KDE Desktop Layout:
Vertical"). A submenu is what says "one choice" whatever the panel does with
radio items, and folding the members away costs nothing, because the heading
already says which one is on.

Two GTK details shape that code:

- An item carrying a submenu draws **no checkbox** through dbusmenu, and a click
  opens the submenu rather than toggling. The group's own on/off switch
  therefore sits *inside* it, as the first entry.
- A radio item cannot be cleared: `set_active(False)` on the one that is on does
  nothing, because GTK will not leave a radio group with nothing selected. A
  switched-off group would keep showing a ticked member. Each group therefore
  owns an extra radio item that is never appended to any menu — selecting it is
  invisible and clears every member.

Live updates work via dbusmenu property propagation: label, active state, and visibility changes always reach the panel. When the set or order of configs changes, every item is re-appended in display order: dbusmenu propagates `append()` to already-cached submenus, but not `insert()`.

## Related

- [makima-deckery](makima-deckery/index.md) — produces the state JSON and IPC socket
- [deckery-hud](deckery-hud.md) — managed by the tray as a dependent service
