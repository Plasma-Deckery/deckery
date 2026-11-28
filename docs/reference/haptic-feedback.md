# Haptic Feedback — Reference

Makima drives the Steam Deck's trackpad actuators directly via hidraw. Haptic output is configured either as a **single event** — one burst of pulses, written as a table — or as a **pulse chain**: an array of such steps, each optionally followed by a pause.

## Pulse chain format

```toml
haptic_on = [
    { duration_us = 8000, interval_us = 8000, count = 1, pause_ms = 150 },
    { duration_us = 8000, interval_us = 8000, count = 1 },
]
```

A single event is the same table without `pause_ms`: `haptic_on = { duration_us = 8000, count = 1 }`.

Each step in the chain:

| Field | Type | Default | Description |
|---|---|---|---|
| `duration_us` | integer (0–65535) | `8000` | Pulse duration in microseconds |
| `interval_us` | integer (0–65535) | `8000` | Interval between pulses in microseconds |
| `count` | integer (0–65535) | `3` | Number of pulses in this step |
| `gain_db` | integer | `0` | Gain offset in dB (optional). Accepted, but has no perceptible effect on Steam Deck hardware. |
| `pause_ms` | integer | none | Pause after this step before the next, in milliseconds (optional; chain steps only) |

The chain is played by the controller library, so the input path never waits for it. Haptics are dropped rather than queued without limit when many arrive at once.

## Where pulse chains are used

- **Gaming Mode** — `haptic_on` and `haptic_off` in `[gaming_mode]`, played on both pads. Default for both: two 8 ms pings 150 ms apart (the chain shown above). See [Gaming Mode reference](gaming-mode.md).
- **Trackpads** — `on_press`, `on_release` and `on_movement` in `[trackpad.left.haptic]` and `[trackpad.right.haptic]` (a trackball pad adds `on_roll`); `on_gesture_start`, `on_gesture_move` and `on_gesture_end` in `[trackpad.gestures.haptic]`. Each takes the binding `haptic =` form without `pad`: a single event `{ duration_us = …, count = … }` or a chain as above; `true` switches a key on with its default, `false` silences it. What gates a movement tick — `pixel_interval`, or a trackball's `grid` — is a key of the pad section, not of the haptic. See `configs/Steam Deck Trackpads.toml` for a worked example.
- **Any binding** — `haptic = { … }` on a `[remap]` or `[commands]` entry plays when that binding fires. It is always a table: pulse fields inline, or `chain = [ … ]`, plus `pad = "left" | "right" | "both"` (default `both`); unknown fields are an error; the shipped config uses it for the mouse clicks on L2 and R2. See [Bindings](../projects/makima-deckery/bindings.md#haptic).
