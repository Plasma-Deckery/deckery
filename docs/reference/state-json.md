# Makima State — Frontend Integration Guide

## Overview

Makima writes `$XDG_RUNTIME_DIR/makima-state.json` atomically after every relevant input event.
The file is updated via `rename()` so reads are always consistent — no partial writes.

!!! info "The file moved"
    Until 0.4 this lived at `/tmp/makima-state.json`. `/tmp` is mode `1777`, so any local process could create the path first and decide what every reader believed — the same reason the control socket sits in `$XDG_RUNTIME_DIR`, a per-user tmpfs with mode `0700`. There is no `/tmp` fallback anywhere, deliberately: neither makima nor the tray nor the HUD reads or writes the old path. When `XDG_RUNTIME_DIR` is unset, makima uses `/run/user/<uid>`, which is what the variable would have said.


Watch for changes using inotify on the **directory**, not the file itself (atomic rename
creates a new inode each time, so watching the file directly loses events):

```bash
inotifywait -m -e moved_to "$XDG_RUNTIME_DIR" 2>/dev/null | grep --line-buffered "makima-state.json" | while read _; do
  python3 -c "
import json, datetime
d = json.load(open('$XDG_RUNTIME_DIR/makima-state.json'))
t = datetime.datetime.now().strftime('%H:%M:%S.%f')[:-3]
lp = d['trackpads']['left']; rp = d['trackpads']['right']
ls = d['sticks']['lstick'];   rs = d['sticks']['rstick']
print(f\"{t}  lpad({lp['x']:+.3f},{lp['y']:+.3f}{'T' if lp['touching'] else ' '}{'P' if lp['pressed'] else ' '})  rpad({rp['x']:+.3f},{rp['y']:+.3f}{'T' if rp['touching'] else ' '}{'P' if rp['pressed'] else ' '})  lstick({ls['x']:+.3f},{ls['y']:+.3f}{'*' if ls['active'] else ' '})  rstick({rs['x']:+.3f},{rs['y']:+.3f}{'*' if rs['active'] else ' '}\")
" 2>/dev/null
done
```

---

## Full Schema

```json
{
  "lifecycle": "ready",
  "errors": {
    "base_config": { "message": "parse error in Steam Deck Base.toml line 12: unexpected token", "severity": "error" }
  },
  "configs": [
    { "name": "Steam Deck Base",      "kind": "base",   "parent": null,              "exclusive_group": null, "enabled": true,  "status": "ok", "errors": [] },
    { "name": "Steam Deck Trackpads", "kind": "module", "parent": "Steam Deck Base", "exclusive_group": null, "enabled": true,  "status": "ok", "errors": [] },
    { "name": "Firefox",              "kind": "app",    "parent": null,              "exclusive_group": null, "enabled": true,  "status": "warning",
      "errors": [{ "severity": "warning", "message": "..." }] },
    { "name": "Konsole",              "kind": "app",    "parent": null,              "exclusive_group": null, "enabled": false, "status": "ok", "errors": [] }
  ],
  "config_roots": {
    "system": "/usr/share/deckery/configs",
    "user": "/home/user/.config/deckery"
  },
  "context": {
    "active_app": "Firefox",
    "config_stack": ["Steam Deck Base", "Firefox"],
    "paused": false,
    "gaming_mode": false,
    "held_modifiers": ["BTN_TL"],
    "active_buttons": ["BTN_TL", "BTN_SOUTH"],
    "active_outputs": [
      { "key": "KEY_LEFTCTRL", "silent": false }
    ],
    "available_modifiers": {
      "BTN_MODE":   { "has_app_combos": false },
      "BTN_GRIPR2": { "has_app_combos": false, "virtual": true }
    },
    "held_hint_modifiers": [],
    "analog_state_export": false,
    "override_active": false
  },
  "bindings": {
    "BTN_SOUTH": {
      "action": ["KEY_ENTER"],
      "kind": "remap",
      "label": null,
      "origin": "Steam Deck Base",
      "silent": false
    },
    "BTN_TL-BTN_WEST": {
      "action": ["KEY_LEFTCTRL", "KEY_C"],
      "kind": "remap",
      "label": "🗐 Copy",
      "origin": "Steam Deck Base",
      "silent": false
    },
    "BTN_TL-BTN_GRIPR2": {
      "action": ["KEY_LEFTCTRL", "KEY_PAGEDOWN"],
      "kind": "remap",
      "label": "🎙 Voice Input",
      "note": "hold",
      "origin": "Voice Control",
      "silent": false
    },
    "BTN_THUMBL": {
      "action": ["deckery-hud-toggle"],
      "kind": "command",
      "label": "🎮 Toggle HUD",
      "origin": "Steam Deck Base",
      "no_pause": true
    }
  },
  "modifier_active": {
    "BTN_WEST": {
      "action": ["KEY_LEFTCTRL", "KEY_C"],
      "kind": "remap",
      "label": "🗐 Copy",
      "origin": "Steam Deck Base"
    }
  },
  "gaming_mode_trigger": {
    "key": "BTN_BASE",
    "label": "Gaming Mode"
  },
  "last_action": {
    "type": "keys",
    "value": ["KEY_LEFTCTRL", "KEY_C"],
    "label": "🗐 Copy",
    "ts": 1234567890.123,
    "silent": false
  },
  "trackpads": {
    "left": {
      "mode": "mt-trackpad",
      "x": 0.170,
      "y": 0.039,
      "touching": true,
      "pressed": false
    },
    "right": {
      "mode": "mt-trackpad",
      "x": 0.0,
      "y": 0.0,
      "touching": false,
      "pressed": false
    },
    "gesture": {
      "enabled": true,
      "touching": false
    }
  },
  "sticks": {
    "lstick": {
      "mode": "disabled",
      "x": 0.023,
      "y": 0.006,
      "deadzone": 0.031,
      "active": false
    },
    "rstick": {
      "mode": "cursor",
      "x": -0.002,
      "y": 0.002,
      "deadzone": 0.092,
      "active": false
    }
  },
  "imu": {
    "x": 0.512,
    "y": 0.489
  }
}
```

---

## Fields

### `lifecycle`

String describing the current startup/reinitialization phase of makima.

| Value | Meaning |
|---|---|
| `"ready"` | Normal operation — fully initialised and processing input |
| `"starting"` | First startup in progress — no device scan has finished yet |
| `"reinitializing"` | Reinitializing after a device change, a device read error, resume from suspend, or a config file change — temporarily amber in the tray |
| `""` | File absent or written by an older makima build that doesn't export this field |

The tray shows an amber icon whenever `lifecycle` is `"starting"` or `"reinitializing"`, even if all services report `active`.

---

### `errors`

Object mapping error ids to `{ "message": string, "severity": "error" | "warning" }`. Empty `{}` when there are no errors.

| Key | Severity | When present |
|---|---|---|
| `"base_config"` | error | A config file failed to parse — escalated to a top-level error so the tray shows red, not just a marker in the submenu |
| `"no_device"` | error | No compatible input device was found — makima is waiting for one to appear |
| `"setting:<KEY>"` | warning | A `[settings]` value of the base config is unusable (e.g. `setting:RSTICK_DEADZONE`); makima uses the default for it |

The tray shows a red icon when `base_config` or `no_device` is present, regardless of service state.

---

### `configs`

Array of all config files known to makima, in no particular order (sort it yourself). A config gated by `requires_compositor` is left out while another compositor is running. Updated whenever configs are loaded, reloaded, or their enabled state changes.

Each entry:

| Field | Type | Meaning |
|---|---|---|
| `name` | `string` | Config identifier — the file base name without `.toml` (e.g. `"Steam Deck Base"`, `"Steam Deck Trackpads"`, `"Firefox"`). There is no naming convention to decode |
| `kind` | `string` | `"base"` (declares `[device]`), `"app"` (has `match_window_class`), `"module"` (neither) or `"unknown"` (did not parse) |
| `parent` | `string \| null` | For a plain module: the base config the tray nests it under (the alphabetically first base). `null` otherwise |
| `enabled` | `bool` | Whether this config is active. The base config (the one declaring `[device]`) is always enabled and cannot be toggled by the user. |
| `exclusive_group` | `string \| null` | Set when this config belongs to a set of mutually exclusive modules. At most one member of a group is enabled at a time; the tray draws them as radio buttons. No member enabled means the whole group is switched off — there is no separate field for that |
| `status` | `string` | Derived from `errors`: `"ok"` when it is empty, `"error"` when any entry has severity `error`, `"warning"` otherwise |
| `errors` | `[{severity, message}]` | Parse or load problems for this config; empty exactly when `status` is `"ok"`. Each entry: `{ "severity": "error" \| "warning", "message": "..." }` |

`"error"` means the config is not loaded — nothing it declares is in effect. `"warning"` means it is loaded and something about it is worth saying. The common warning is a user file that failed to parse: the shipped config of the same name stays in effect, `enabled` stays true, and the message names the file that was skipped. `from_user` is not exported, so a consumer cannot tell that case apart from any other warning by the fields alone — the message is what says it.

The tray's **Controller Bindings** submenu is driven directly from this array. Toggling a config via the tray sends a `config enable/disable <name>` IPC command, which updates `enabled` and rewrites this field. Enabling a member of an `exclusive_group` disables its siblings in the same step. The resulting state is persisted to `~/.config/deckery/preferences.toml`, which is re-read on every reload — so a restart and a reload always agree about what is active.

---

### `config_roots`

The two directories the configs above were read from. Written once at startup and unchanged for the rest of the process; `null` until then.

| Field | Type | Meaning |
|---|---|---|
| `system` | `string` | The shipped configs — `/usr/share/deckery/configs` for an RPM install, the checkout's `configs/` for a git install, or whatever `DECKERY_SYSTEM_CONFIG` names |
| `user` | `string` | The user's own configs, normally `~/.config/deckery` |

Published so a frontend can offer to open either folder without re-deriving the resolution rules — which depend on the install method and on two environment variables, and would drift the moment either changes. The tray hides its **Open shipped configs** item while this field is `null` rather than opening a guessed path.

---

### `context`

| Field | Type | Meaning |
|---|---|---|
| `active_app` | `string` | Name of the active app config, e.g. `"Firefox"` (the second entry of `config_stack`). `"default"` when no app-specific config is active. |
| `config_stack` | `[string]` | Active config name(s). One entry = base config only; two entries = base + app override. |
| `paused` | `bool` | Makima is paused — bindings emit nothing except `no_pause` ones; output keys held at the pause were released. Set when HUD opens. |
| `gaming_mode` | `bool` | Gaming Mode is active — all bindings except `while_gaming` ones suppressed, trackpads not forwarded. |
| `held_modifiers` | `[string]` | Modifier buttons currently physically held (e.g. `["BTN_TL"]`). Empty when no modifier is held. **Use this to switch between normal and modifier view.** |
| `active_buttons` | `[string]` | All buttons currently physically held, including non-modifiers. **Use this to highlight buttons on the gamepad layout.** |
| `active_outputs` | `[{key, silent}]` | System-level output keys currently being held, resolved from `active_buttons` + current modifiers. Each entry: `{ "key": "KEY_LEFTCTRL", "silent": false }`. |
| `available_modifiers` | `object` | Modifier buttons that, if pressed next, would unlock additional combo bindings. Keys are button names; value is `{ "has_app_combos": bool }`. `has_app_combos: true` means at least one qualifying combo for that modifier comes from an app-specific config override — the HUD signals this with a distinct accent. Use to hint which modifiers are worth showing. |
| `held_hint_modifiers` | `[string]` | Hint modifiers currently held — buttons whose output is a modifier key (e.g. R5 → `KEY_LEFTCTRL`) and which unlock `[hints]` entries, but are not makima modifiers themselves. Same button names as the keys of `available_modifiers` (where such a button appears with `"virtual": true` while not held), e.g. `["BTN_GRIPR2"]`. Real modifiers are never listed here, only in `held_modifiers`. Empty when none is held. **Use this to draw a held hint modifier like a held real modifier.** |
| `analog_state_export` | `bool` | Whether analog movement alone triggers writes. The analog values are in the writes either way, except the one right after a pause or resume, where `trackpads`, `sticks` and `imu` are `null`; with this off they only refresh when something else causes a write. |
| `override_active` | `bool` | An override session is open — the onboarding tour is setting the live bindings over the control socket (see [IPC → Override session](ipc.md#override-session)). While it is `true`, `bindings` and `modifier_active` show the effective config *with the tour's layer on top*, so they hold only what the tour has unlocked. What the layer set has the `origin` `"Override"`, in `bindings`, `modifier_active` and for hints alike; a combo the layer set does not count towards `has_app_combos`. `gaming_mode_trigger` is `null`. **Use this to show an "Onboarding" state.** |

---

### `bindings`

Complete map of all configured button actions for the current config.

Key format:
- `"BTN_SOUTH"` — plain binding, no modifier
- `"BTN_TL-BTN_GRIPR2"` — combo: BTN_TL held, BTN_GRIPR2 pressed

Keys and values use kernel names, never the config's aliases.

Value fields:

| Field | Type | Meaning |
|---|---|---|
| `action` | `[string]` | Output keys (remap) or shell commands (command); empty for a hint with no binding behind it |
| `kind` | `string` | `"remap"` / `"command"` / `"hint"`. `"hint"` is a `[hints]` line: display only, `label` holds its text. In `modifier_active` also `"movement"` |
| `label` | `string\|null` | Human-readable binding name, or `null` if not configured |
| `note` | `string` | Short usage note shown under the label (e.g. `"hold"`). Only present when the binding has one |
| `origin` | `string` | Config file this binding comes from — or `"Override"` for a binding an override session's layer set (see `context.override_active`) |
| `silent` | `bool` | (remap and hint) If `true`, the binding raises no OSD toast; the HUD still shows it |
| `no_pause` | `bool` | (command only) Fires even when makima is paused |

**This map is static while the config doesn't change.** Reload it when `context.config_stack` changes — and on every write while `context.override_active` is `true`, because an override session changes the bindings without changing the stack.

---

### `modifier_active`

Subset of `bindings` — only the combos reachable with the currently held modifiers, keyed by trigger button name only (modifier prefix stripped).

Example: if `BTN_TL` is held, `modifier_active` contains all `BTN_TL-*` entries, keyed as `"BTN_WEST"` etc. It also holds the `[hints]` entries unlocked by a held hint modifier (`kind: "hint"`) and movement combos (`kind: "movement"`).

Empty `{}` when no modifier is held.

**Use this to replace `bindings` in the display when `held_modifiers` is non-empty.**

---

### `gaming_mode_trigger`

The configured Gaming Mode toggle button. `null` if the trigger is disabled (`trigger = { key = "disabled" }` in config), and while an override session is open (`context.override_active`), which switches the trigger off for its duration — the double-click on that button ends the session instead.

| Field | Type | Meaning |
|---|---|---|
| `key` | `string` | Button name, e.g. `"BTN_BASE"` |
| `label` | `string` | Always `"Gaming Mode"` |

Use this to label the QAM / three-dot button in the HUD without hardcoding the key name.

See [Gaming Mode](../projects/makima-deckery/gaming-mode.md) for the full Gaming Mode reference.

---

### `last_action`

The most recently processed discrete user action. `null` until the first action occurs.

| Field | Type | Meaning |
|---|---|---|
| `type` | `string` | `"keys"` / `"command"` / `"error"` |
| `value` | any | Output keys array (`keys`), the command line(s) joined with spaces or the Gaming Mode text (`command`), the failure detail (`error`) |
| `label` | `string\|null` | Human-readable label. Set from binding `label =` config, or generated (e.g. `"Gaming Mode On"` / `"Gaming Mode Off"` for Gaming Mode changes). |
| `ts` | `float` | Unix timestamp (seconds since epoch, millisecond precision) |
| `silent` | `bool` | When `true`, the HUD suppresses the toast for this action. |

A `keys` action is only recorded for combos and hint presses; a plain single-button press does not set `last_action`. A failed command binding sets `type: "error"` with the binding's label (or the command) in `label` — after the command ended, not at the press.

Gaming Mode changes (double-click trigger, IPC commands, Steam auto-detection) always set `last_action` with `type: "command"` — even in pause/preview mode, so the HUD can show the action in its preview toast without actually toggling the mode.

---

### `trackpads`

Always present. `left`, `right` and `gesture` are always included regardless of mode.

All position values are normalized to **−1.0 … +1.0**, rounded to 3 decimal places.

| Field | Type | Meaning |
|---|---|---|
| `mode` | `string` | Value of `[trackpad.left/right] mode`: `"mt-trackpad"`, `"trackball"`, `"disabled"` (or `"scroll"`, a placeholder). `"gestures"` for both pads while a two-finger gesture session is active |
| `x` | `float` | Horizontal position −1.0…+1.0. `0.0` when not touching. |
| `y` | `float` | Vertical position −1.0…+1.0. `0.0` when not touching. Positive = up. |
| `touching` | `bool` | `true` when finger is on the pad. Always `false` during a gesture session — see `gesture.touching`. |
| `pressed` | `bool` | `true` when the pad is physically clicked. |

`trackpads.gesture`:

| Field | Type | Meaning |
|---|---|---|
| `enabled` | `bool` | `combined_gesture_device` is on |
| `touching` | `bool` | A two-finger gesture session is active (both pads touched) |

---

### `sticks`

Always present. Both `lstick` and `rstick` are always included regardless of mode.

| Field | Type | Meaning |
|---|---|---|
| `mode` | `string` | `"disabled"` / `"cursor"` / `"scroll"` / `"bind"` |
| `x` | `float` | Horizontal position −1.0…+1.0. |
| `y` | `float` | Vertical position −1.0…+1.0. |
| `deadzone` | `float` | Configured deadzone in normalized space (0.0…1.0). Use as circle radius. |
| `active` | `bool` | `true` when either axis exceeds the deadzone. |

---

### `imu`

Gyroscope/accelerometer axes, normalized to 0.0…1.0.

| Field | Type | Meaning |
|---|---|---|
| `x` | `float` | ABS_HAT2X axis normalized |
| `y` | `float` | ABS_HAT2Y axis normalized |

Like the sticks, refreshed by analog movement only while `analog_state_export` is on.

---

## Frontend Logic

### Which bindings to display

```
if held_modifiers is non-empty and modifier_active is non-empty:
    display = modifier_active     ← only combos reachable from current modifier
else:
    display = bindings            ← all bindings
```

### Gaming Mode state

```
if context.gaming_mode:
    show_badge("Gaming Mode")
    // bindings are suppressed — raw input goes to game
```

### QAM / trigger button label

```
if gaming_mode_trigger != null:
    label(gaming_mode_trigger.key, gaming_mode_trigger.label)
```

### Button highlighting

```
for each button in layout:
    if button in active_buttons:
        highlight(button, "held")
    elif last_action.value contains mapped_key(button) and recent:
        highlight(button, "just_pressed")
    else:
        unhighlight(button)
```

### Stick visualization

```
// Draw deadzone circle with radius = stick.deadzone
// Place dot at (stick.x, stick.y)
// Tint ring or dot when stick.active == true
```

### Override session (onboarding)

```
if context.override_active:
    show_badge("Onboarding")
    display = bindings            ← already only what the tour unlocked
```

### Paused state

```
if context.paused:
    show_overlay("preview mode — no output")
```

---

## Update Frequency

- On every button press and release
- On modifier state change (`held_modifiers` changes)
- On config switch (active window changes)
- On pause/resume or Gaming Mode change via IPC socket
- On trackpad touch/release and gesture start/end — always immediate
- On trackpad click (press/release)
- With `analog_state_export` on: on trackpad position change, rate-limited to ~60 Hz, and on stick movement

**Analog writes are skipped unless a stick or pad value moved by at least 0.005.** A write whose content is byte-identical to the file is skipped too.

The file is **not** polled — only updated on events. Use inotify, not a timer.

---

## Button Name Reference (Steam Deck)

| `bindings` key | Physical button |
|---|---|
| `BTN_SOUTH` | A |
| `BTN_EAST` | B |
| `BTN_NORTH` | Y |
| `BTN_WEST` | X |
| `BTN_TL` | L1 |
| `BTN_TR` | R1 |
| `BTN_TL2` | L2 (digital only) |
| `BTN_TR2` | R2 (digital only) |
| `BTN_THUMBL` | L3 (left stick click) |
| `BTN_THUMBR` | R3 (right stick click) |
| `BTN_SELECT` | Select / View |
| `BTN_START` | Start / Menu |
| `BTN_MODE` | Steam button |
| `BTN_BASE` | QAM / three-dot button |
| `BTN_GRIPL` | L4 (upper left back paddle) |
| `BTN_GRIPL2` | L5 (lower left back paddle) |
| `BTN_GRIPR` | R4 (upper right back paddle) |
| `BTN_GRIPR2` | R5 (lower right back paddle) |
| `BTN_DPAD_UP/DOWN/LEFT/RIGHT` | D-Pad |

The base config's aliases (`A`, `L1`, `R5`, …) map to these names; see `aliases` in `Steam Deck Base.toml`.
