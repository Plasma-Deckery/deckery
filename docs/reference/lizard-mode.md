# Lizard Mode Suppression — Reference

## Background

The `hid-steam` kernel driver keeps a built-in mouse/scroll fallback ("Lizard Mode") active unless a userspace client suppresses it. Steam handles this while running. Without suppression, the trackpads emit mouse and scroll events directly via the kernel driver, bypassing makima entirely.

## Heartbeat

Makima-deckery takes over suppression via a hidraw heartbeat. When it starts a Steam Deck session it opens the raw controller hidraw node (the one without an `input/` subdirectory in sysfs, not the emulated keyboard/mouse nodes), sends the suppression reports once, and repeats them every 4 s. The writer that sends them is the same one that sends haptics, in `deckery-controller/src/hidraw.rs`, so both share one file descriptor.

The heartbeat is a built-in safety mechanism: if makima crashes or exits, the heartbeat stops and Lizard Mode re-activates automatically within ~8 s. No manual cleanup is required.

Devices declared with a class other than `hid-steam` get no heartbeat.

## Configuration

Control which aspects are suppressed via `SUPPRESS_LIZARD_MODE` in the `[settings]` section of your base config:

```toml
[settings]
SUPPRESS_LIZARD_MODE = "buttons,mouse"   # suppress both (default when the setting is absent)
SUPPRESS_LIZARD_MODE = "buttons"          # only clear keyboard/button mappings
SUPPRESS_LIZARD_MODE = "mouse"            # only disable trackpad mouse/scroll emulation
SUPPRESS_LIZARD_MODE = "false"            # disabled ("off", "none" and "0" work too)
```

| Value | Effect |
|---|---|
| `"buttons"` | Sends `ID_CLEAR_DIGITAL_MAPPINGS` (0x81) — prevents the kernel driver from emitting arrow keys, Enter, Esc via D-Pad and face buttons |
| `"mouse"` | Sends `ID_SET_SETTINGS_VALUES` (0x87) with `TRACKPAD_NONE` — prevents the kernel driver from emitting mouse and scroll events from the trackpads |
| `"buttons,mouse"` / absent | Both of the above — the default, and what full Steam independence needs |
| `"false"` | Disabled — Lizard Mode is not suppressed |

A value that names neither `buttons` nor `mouse` logs a warning and disables suppression. The shipped `Steam Deck Base.toml` does not set the key, so suppression is on.
