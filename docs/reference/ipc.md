# IPC

Makima-deckery exposes a Unix socket at `$XDG_RUNTIME_DIR/makima-control.sock` for runtime control. Commands are newline-terminated strings; surrounding whitespace is trimmed, and an unknown line is ignored.

`$XDG_RUNTIME_DIR` is `/run/user/<uid>` — a per-user tmpfs with mode `0700`, created by systemd at login. The socket lives there rather than in `/tmp` because `/tmp` is world-writable, and this socket accepts `pause`: anything able to create the path first could switch off input remapping. The per-user location also means each logged-in user gets their own socket, which is how `deckery-auth-daemon` addresses instances individually — it scans `/run/user/*/makima-control.sock`.

## Commands

| Command | Effect |
|---|---|
| `pause` | Suspend remapping. Every output key makima holds is released at once; what the user is still holding (layer keys, modifiers) is kept. While paused, input is still read and state is still exported, but bindings emit nothing and commands do not run — except bindings marked `no_pause` |
| `resume` | Resume normal remapping. Sends nothing: keys released at the pause stay up, held layer keys carry on, and a modifier held across does not tap on release |
| `gaming_mode enable` | Enable Gaming Mode — suppresses all bindings except `while_gaming` ones and stops forwarding trackpad input, so the game gets the controller through Steam Input. Plays the Gaming Mode haptic |
| `gaming_mode disable` | Disable Gaming Mode — returns to normal remapping |
| `config enable <name>` | Enable the named config, using its file base name (e.g. `Firefox`) — reflected immediately in `state.json` `configs[].enabled`. On a member of an exclusive group this switches the other members off |
| `config disable <name>` | Disable the named config. A base config cannot be disabled; the command is refused. On the *active* member of an exclusive group this switches the whole group off; on an inactive member it does nothing |
| `config group enable <slug>` | Switch a whole exclusive group on, restoring the member last chosen (e.g. `kde-desktop-layout`) |
| `config group disable <slug>` | Switch a whole exclusive group off — no member stays active, and the remembered choice survives for the next enable |
| `analog-state-export on` | Write analog axis values (sticks, trackpads) into `state.json` on every change (pad movement at most ~60 Hz) |
| `analog-state-export off` | Stop writing analog values (default — reduces write frequency) |
| `override begin` / `set <path> <json>` / `clear` / `end` | The override session — see [below](#override-session). The only commands that are answered |

Changes to configs are persisted in `~/.config/deckery/preferences.toml`. The pause and the analog export are not: both belong to the makima process, and start off when makima starts.

## How a command is carried out

The control socket carries every command out itself, on state that belongs to the process. A rebuild of the device's tasks (a config reload, a device change, an override `set` on `trackpad` or `settings`) therefore neither loses a command nor undoes one:

- **Pause** is process-wide. A reader built while makima is paused starts paused, so a rebuild never resumes remapping.
- **Gaming Mode** requests are queued. One sent during a rebuild is applied by the next reader, with its haptic and its announcement. Up to 32 can wait; a further one is dropped, with a line in the journal. `gaming_mode enable` is refused while an [override session](#override-session) is open, and a request for what is already the case does nothing.
- **The analog export** is one switch for the process, kept across rebuilds and across an override session.
- **`config` and `config group`** act on the config registry at once, with or without a running reader.

Connections are served one after another, one line each. A client has 500 ms to send its line; makima also gives up on writing a reply after 500 ms. A line that arrives too late is not carried out; the connection is closed without a word.

### Who sent it

The journal (`journalctl --user -u makima`) names the sender of every change made over the socket, as its process id and command line, cut at 100 characters:

```
deckery: remapping paused (control socket, pid 4711: socat - UNIX-CONNECT:/run/user/1000/makima-control.sock)
```

| Line | Written |
|---|---|
| `deckery: remapping paused` / `resumed` | When the pause changes |
| `deckery: analog state export on` / `off` | When the export changes |
| `deckery: Gaming Mode on requested` / `off requested` | For every request, whether or not it changes anything |
| `deckery: IPC config enable: "<name>"` / `disable`, `deckery: IPC config group enable: "<slug>"` / `disable` | For every command that was carried out |
| `deckery: IPC config enable/disable: no config named "<name>"`, `deckery: IPC config group enable/disable: no group named "<slug>"` | When the command was refused: there is no such config or group, or the config is a base config that cannot be disabled or one that failed to load |

The sender is `unknown sender` when the kernel does not name a process. The command line is empty when the client has already exited. Override commands are logged without a sender, see [below](#override-session).

## Usage

```bash
echo "pause"                                        | socat - UNIX-CONNECT:$XDG_RUNTIME_DIR/makima-control.sock
echo "resume"                                       | socat - UNIX-CONNECT:$XDG_RUNTIME_DIR/makima-control.sock
echo "gaming_mode enable"                           | socat - UNIX-CONNECT:$XDG_RUNTIME_DIR/makima-control.sock
echo "gaming_mode disable"                          | socat - UNIX-CONNECT:$XDG_RUNTIME_DIR/makima-control.sock
echo "config enable Firefox"  | socat - UNIX-CONNECT:$XDG_RUNTIME_DIR/makima-control.sock
echo "config disable Firefox" | socat - UNIX-CONNECT:$XDG_RUNTIME_DIR/makima-control.sock
echo "config group disable kde-desktop-layout"      | socat - UNIX-CONNECT:$XDG_RUNTIME_DIR/makima-control.sock
echo "config group enable kde-desktop-layout"       | socat - UNIX-CONNECT:$XDG_RUNTIME_DIR/makima-control.sock
echo "analog-state-export on"                       | socat - UNIX-CONNECT:$XDG_RUNTIME_DIR/makima-control.sock
echo "analog-state-export off"                      | socat - UNIX-CONNECT:$XDG_RUNTIME_DIR/makima-control.sock
```

The socket may not exist if makima is not running — handle gracefully (socat exits with an error, nothing else happens). The current `paused` state is always reflected in `$XDG_RUNTIME_DIR/makima-state.json`.

## HUD dry-run mode

The primary use case for `pause`/`resume` is the HUD overlay. When the HUD opens, it sends `pause` so button presses show up in the live preview without triggering real actions. When the HUD closes, it sends `resume`.

The primary use case for `analog-state-export` is the same: analog data is only written while the HUD is open (to keep the analog overlays current), and disabled again when the HUD closes to avoid unnecessary write load.

## Bindings that bypass pause

Bindings with `no_pause = true` fire even when makima is paused. The HUD toggle binding itself must use this flag, otherwise it would be impossible to close the HUD with the controller:

```toml
[commands]
L3 = { run = ["deckery-hud-toggle"], no_pause = true, silent = true, label = "Toggle HUD" }
```

## Override session

The onboarding tour unlocks the controller step by step, so it sets the live bindings from outside. An override session is a layer on top of the effective config — above the base config, the modules and the focused app's override, so switching windows does not escape it. When the session ends, the layer is dropped and the configs are read from disk again.

### Protocol

One line per connection, as for every command — but an override command is **answered**: makima writes one line back on the same connection, then closes it. Read the reply before you close.

| Command | Reply | Effect |
|---|---|---|
| `override begin` | `ok <id>` | Opens a session with an empty layer. Ends Gaming Mode. Ids count up from 1 with every makima start. |
| `override set <path> <json>` | `ok` | Sets `<path>` in the layer to the JSON value — see below. |
| `override clear` | `ok` | Takes every binding out: the layer's own and everything underneath (`[remap]`, `[commands]`, `[movements]`, `[hints]`). Trackpads and settings stay. The usual first step. |
| `override end` | `ok` | Ends the session: the layer is dropped, the configs are read from disk, and the device session is rebuilt, as after a config file change. |

Every failure is `error <message>`, on one line, and is also logged to the journal, as `deckery: override <command>: rejected — <message>`. A failed command changes nothing. A refused `set` logs only that: the warnings the same mistakes would raise in a config file are not logged, because nothing was applied. Opening and ending a session is logged too (`deckery: override: session 1 opened`, `deckery: override: session ended`).

| Error | When |
|---|---|
| `error a session is already open (id <id>)` | `begin` while a session is open. Only one at a time. |
| `error no session is open` | `set`, `clear` or `end` without a session. |
| `error <where>: …` | A `set` that was refused: invalid JSON, a path that cannot be set, or a config the parser rejects. `<where>` is the spot the check found, in path form (`remap.BTN_NOPE`, `trackpad.right.mode`), or the path that was set when the error is about the document as a whole. It is named once. |
| `error usage: …` | A line that starts with `override` but is none of the above. |

```bash
echo "override begin" | socat - UNIX-CONNECT:$XDG_RUNTIME_DIR/makima-control.sock   # → ok 1
echo "override clear" | socat - UNIX-CONNECT:$XDG_RUNTIME_DIR/makima-control.sock   # → ok
echo 'override set remap.BTN_TR2 { "keys": ["BTN_LEFT"], "label": "Click" }' \
                      | socat - UNIX-CONNECT:$XDG_RUNTIME_DIR/makima-control.sock   # → ok
echo 'override set trackpad.right.mode "trackball"' \
                      | socat - UNIX-CONNECT:$XDG_RUNTIME_DIR/makima-control.sock   # → ok
echo "override end"   | socat - UNIX-CONNECT:$XDG_RUNTIME_DIR/makima-control.sock   # → ok
```

### `set`: path and value

The layer is a config document, written as you would write a config file, only in JSON. `<path>` is a dotted path into it and must not contain spaces; the JSON is the rest of the line and may.

- The first segment is one of `remap`, `commands`, `movements`, `hints`, `settings`, `trackpad`. `device`, `module` and `gaming_mode` cannot be overridden.
- `remap` sets the whole `[remap]` table of the layer, `remap.BTN_SOUTH` one binding in it, `trackpad.right.mode` one key. A `set` replaces whatever the layer held at that path and creates the tables on the way. Keys are the config file's: device aliases (`A`, `L1-X`) work.
- Bindings in the layer win over the same button and combination underneath, exactly like an app override; everything the layer does not name is the user's — unless `clear` took it out. Setting `remap` to `{}` drops the layer's own remaps, not the user's.
- `trackpad` is merged key by key into the pad tables underneath, so `trackpad.right.mode` switches the mode and keeps that pad's `click_pressure` and KDE settings. The other mode's keys stay in the table too; they are inactive, and no handler warns about a key some pad mode reads.

The layer is validated through the same code a config file goes through, and stricter: what a file only warns about is an error here. Validation is all or nothing — if anything in the resulting layer is wrong, nothing of the `set` applies. Refused are:

- invalid JSON, or `null` (TOML has no null);
- anything the config parser rejects: an unknown section or key, an unknown output key, a section that is not a table;
- a binding that names an unknown button, or a movement that is no movement;
- a trackpad mode makima does not know, or a setting its parser rejects;
- anything that would only fall back to a default in a file: a pad side or `gestures` value that is not a table (it would parse as a disabled pad), a pad handler value its parser would replace, a KDE value that does not parse, a hint that can never be shown or loses its button to another hint. A hint shown on several buttons is fine. Only what the `set` writes counts — a warning the user's own config already raises underneath does not refuse it;
- a `[commands]` entry whose command line is not bound in any loaded config. An override may bind the HUD toggle or a brightness command the configs already have, matched on the whole argument list, but never a new one.

A change to `trackpad` or `settings` rebuilds the device session, the same as a config reload — the pads reset for a moment. Bindings apply at once.

To keep the pads moving but switch their clicks off — the tour's text stages — set `trackpad.right.click false` (and `trackpad.left.click`, `trackpad.gestures.click` as needed), and `true` to switch them back on within the same session. Only `BTN_LEFT` and the click haptics go; movement, scrolling and zoom stay. Anything but `true` or `false` is refused. See [Trackpads](../projects/makima-deckery/trackpad.md).

### While a session is open

- `context.override_active` is `true` in `makima-state.json`, and `bindings` shows the effective config with the layer on top, what the layer set with the origin `"Override"` — see [state.json](state-json.md#context).
- Gaming Mode is off and refused — by `gaming_mode enable` and Steam game detection alike. The QAM double-click does not toggle it: during a session it is the emergency exit (below). `pause` and `resume` work as usual.
- Config file changes are not read. They apply when the session ends, which reads the files anyway. The journal says `deckery: override: config files changed — reload deferred until the session ends`.

### How a session ends

- `override end`.
- The **emergency exit**: a double-click on QAM (···) ends the session, like `override end`, whatever the layer has cleared and also while paused. Two presses count when the second comes at most the Gaming Mode trigger's `ms` after the first (default 400 ms, and also 400 ms when the trigger is switched off with `key = "disabled"`), measured press to press. The exit is always on QAM, even when the trigger is set to another button. It is built into makima and cannot be configured away. Outside a session the same double-click is the Gaming Mode trigger as always; during one the trigger is off, so only the exit acts. The first click is remembered across a stage change that rebuilds the pads. The journal says `deckery: override: emergency exit: double-click — ending the session`.
- A makima restart: the session lives in memory only, and a new process starts without one.

There is no heartbeat and no timeout: a tour that crashes leaves its session open until one of the above.

