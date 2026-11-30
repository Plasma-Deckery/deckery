# deckery-controller

**Repository:** [Plasma-Deckery/makima-deckery](https://github.com/Plasma-Deckery/makima-deckery) — crate at `deckery-controller/`

Hardware library for the Steam Deck controller. Everything specific to the Steam Deck as a physical device lives here: finding its hidraw node, reading the raw HID reports, turning them into button/axis events and trackpad frames, writing haptics and click-pressure settings, and keeping Lizard Mode suppressed. Higher-level concerns — input mapping, virtual devices, config routing — belong in the consuming binary.

Consumers: `makima-deckery` (remapper) and `deckery-auth` (PIN entry, through its `deckery-input` crate).

---

## Why a separate crate

Any tool that needs raw controller access without Steam needs the same non-trivial pieces: the sysfs walk to the right hidraw node, the report layout, the Lizard Mode heartbeat, the haptic wire format. Keeping them in one library keeps the consuming code focused on what it does with the input.

## Module layout

| File | Contents |
|---|---|
| `lib.rs` | `SteamDeckController`, `ControllerSession`, `ControllerEvent`, hidraw discovery, the public API |
| `hidraw.rs` | `PadFrame` reader and the single writer task that owns the fd |
| `hid_report.rs` | Raw 64-byte report → `ControllerEvent::Input` events (buttons, sticks, triggers, pads) |
| `haptic.rs` | `HapticPulse` / `HapticChain` / `HapticRequest` and the player task |
| `lizard_mode.rs` | Lizard Mode suppression config and report builders |

The crate is hidraw-only. The earlier evdev backend, its `EVIOCGRAB` handling and the D-Bus grab-yield protocol (`org.Deckery.Controller1`) were removed (makima-deckery issue #47).

---

## Starting a session

```rust
let controller = SteamDeckController::from_evdev(Path::new(&event_device)); // makima: path from discovery
// or: SteamDeckController::find()  — scans evdev names, for standalone tools
let session = controller.start(device_error_notify, lizard_cfg).await?;
// session.event_rx        — ControllerEvent stream
// session.pad_rx          — PadFrame stream (trackpads)
// session.haptic_tx       — send HapticRequest { pad, chain }
// session.lizard_mode     — set(Some(cfg)) / set(None), live
// session.click_pressure  — set(Some(ClickPressureConfig { left, right }))
```

`start()` returns `NotFound` if no hidraw sibling exists for the evdev node. Keep `lizard_mode` alive for the whole session: dropping it stops the writer.

## hidraw discovery

The Steam Deck exposes several hidraw nodes. Only one is the raw controller channel; the others back the emulated keyboard and mouse and have an `input/` subdirectory in sysfs. `find_controller_hidraw_for_evdev` walks from the evdev node up to the USB device, collects the hidraw nodes under that device without `input/`, and takes the first by name. Comparing at the USB-device level, not the interface, also covers QEMU passthrough, where each HID interface is its own USB interface.

## Reader

The reader parses every 64-byte report into a `PadFrame` (both pads' position, touch and click from the same read) and sends it only when it changed. It also synthesises `ControllerEvent::Input` events for every button, stick, trigger and pad axis that changed — the events the hid-steam evdev device would have produced. That is needed because, on newer kernels, hid-steam removes its evdev gamepad node while a process has the hidraw node open.

On a read error the reader exits and fires `device_error_notify`. makima uses that to rebuild the device session in-process (also after resume); the virtual uinput devices survive the rebuild.

## Writer

All outbound feature reports go through one task and one fd, so haptics and settings never race:

- **Haptics** — report `0x8F` per pulse. The player task evaluates a chain step by step, sleeping `pause_ms` between steps, so callers never wait. On the wire, left and right are swapped relative to the hid-steam constant names (measured on hardware).
- **Lizard Mode heartbeat** — every 4 s. `buttons` sends `0x81` (clear digital mappings), `mouse` sends `0x87` setting the trackpads to `TRACKPAD_NONE` (both pads and absolute mouse off at the start, then SDL's minimal watchdog report on each tick). When the heartbeat stops (makima exits), the firmware turns Lizard Mode back on after about 8 s. See [Lizard Mode](../reference/lizard-mode.md).
- **Click pressure** — `0x87` settings 52/53, sent when `ClickPressureHandle::set` is called; the firmware keeps the value until a USB reset.

## `ControllerEvent`

| Variant | Meaning |
|---|---|
| `Input(InputEvent)` | A synthesised button/axis event |
| `Reconnected` | Kept in the API for consumers; the hidraw backend does not send it |
| `ReleaseAll` | Kept in the API for consumers; nothing sends it since the grab-yield protocol was removed |

---

## Related

- [makima-deckery](makima-deckery/index.md) — primary consumer
- [Trackpad architecture](../reference/trackpad-architecture.md) — how hidraw `PadFrame`s become uinput MT events
- [Haptic feedback](../reference/haptic-feedback.md)
