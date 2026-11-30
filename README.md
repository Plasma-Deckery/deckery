# Deckery

The Steam Deck is a capable handheld computer — but in desktop mode, it's awkward to use without a physical keyboard. The mouse works reasonably well, but real desktop efficiency depends on shortcuts, and those simply aren't available when you're away from a desk. The Steam on-screen keyboard doesn't fill that gap. You can remap controller buttons with other tools, but that comes with its own friction: layouts are easy to forget when you're not practising them daily.

Deckery remaps controller buttons to keyboard keys, shortcuts, and actions — with per-app layouts, modifier layers, and a live overlay that shows exactly what every button does at any given moment. The goal is full desktop productivity with just the controller in hand, without requiring the Steam process to run in the background. In addition, the project includes opinionated KDE Plasma 6 configurations that better adapt the operating system to handheld use.

## YouTube Tutorial

[![Watch on YouTube](https://img.youtube.com/vi/KEW9rSAQW04/maxresdefault.jpg)](https://www.youtube.com/watch?v=KEW9rSAQW04)

The video was recorded in mid-2026 for an earlier version. Installation has changed since then, see [Setup](#setup).

## The Mission

- Get the most out of the Steam Deck as a desktop device, without a physical keyboard.
- Become fully independent from the Steam process: all buttons, triggers, trackpads and inputs from the Deck should be usable without running Steam.
- Get the most out of the trackpads — cursor movement, scrolling, gestures, and haptics that match and go beyond Steam Input, without relying on it. → [Trackpad roadmap](https://plasma-deckery.github.io/deckery/projects/makima-deckery/trackpad/)
- Build a community library of well-crafted shortcut configs for the most commonly used apps. If you have a config you're happy with, please contribute.

→ [Progress & open challenges](https://plasma-deckery.github.io/deckery/progress-and-challenges/)

## Compatibility

|  | **Bazzite 43** | **Bazzite 44** | **CachyOS Handheld** | **GNOME** | **Hyprland** |
|---|---|---|---|---|---|
| **Base** | Fedora 43, immutable | Fedora 44, immutable | Arch, rolling | — | — |
| **Kernel** | ≤ 6.17 | 7.2 | 7.x | — | — |
| **Desktop** | KDE Plasma 6 | KDE Plasma 6 | KDE Plasma 6 | GNOME | Hyprland |
| **Installation** | COPR + `rpm-ostree` | COPR + `rpm-ostree` | `get.sh` (distrobox) | — | — |
| **Controller backend** | hidraw | hidraw | hidraw | — | — |
| **Steam Deck** | ✅ | ✅ | ✅ | — | — |
| **Other handhelds** | ❓ untested (HHD) | ❌ no config shipped (InputPlumber) | ❓ untested | — | — |
| **Button remapping** | ✅ | ✅ | ✅ | — | — |
| **Per-app bindings** (window focus) | ✅ KWin D-Bus | ✅ KWin D-Bus | ✅ KWin D-Bus | ❌ | ❓ ¹ |
| **Desktop management** (workspaces, activities) | ✅ KWin D-Bus | ✅ KWin D-Bus | ✅ KWin D-Bus | ❌ | ❌ |
| **HUD overlay** | ✅ wlr-layer-shell | ✅ wlr-layer-shell | ✅ wlr-layer-shell | ❌ | ❓ untested ² |
| **Tray icon** | ✅ | ✅ | ✅ | — | — |
| **Trackpad + haptics** | ✅ | ✅ | ✅ | — | — |
| **Gaming Mode detection** (game in Desktop) | ✅ | ✅ | ❓ untested | ❌ | ❌ not implemented |
| **Gamescope session guard** | ✅ | ✅ | ⚠️ untested | — | — |

¹ makima has a Hyprland adapter that listens for `activewindow` events on Hyprland's IPC socket (`.socket2.sock` under `$XDG_RUNTIME_DIR/hypr/`). Since makima-deckery 2.0.0~beta1-14 (beta channel) makima detects a Hyprland session and uses it. It is covered by unit tests only and has not been tested on a real Hyprland system. Tracked in [makima-deckery#36](https://github.com/Plasma-Deckery/makima-deckery/issues/36).  
² `zwlr_layer_shell_v1` is documented as supported by Hyprland — untested in practice.

<details>
<summary>Details — controller backend, per-app bindings, HUD overlay, other handhelds</summary>

**Controller backend — hidraw on every kernel**

makima finds the Steam Deck controller by its evdev name and then reads all input from the
64-byte HID reports on the hidraw device next to it. It does not read the evdev node. This
matters because Linux kernel 7.1 changed the `hid-steam` driver
([commit `cd33a91`](https://github.com/torvalds/linux/commit/cd33a91d37eb4d7c6ce56aa7f4688066309808eb),
Vicki Pfau / Valve): opening `/dev/hidraw*` now unregisters the Steam Deck evdev node. Because
makima only uses hidraw, it works the same on kernel 6.17 (Bazzite 43) and 7.1+ (Bazzite 44,
CachyOS). The hidraw interface allows multiple simultaneous readers, so there is no conflict
with Steam.

**Per-app bindings — why KDE-only**

Per-app bindings require knowing which window is active. makima detects this via the
`org.kde.kwin.Scripting` D-Bus interface — a KWin-exclusive signal (`workspace.windowActivated`).
There is no compositor-agnostic equivalent: each compositor needs its own adapter
([makima-deckery#36](https://github.com/Plasma-Deckery/makima-deckery/issues/36)).
Since all major handheld Linux distributions ship KDE Plasma as their desktop session, this is
not a practical limitation today.

**HUD overlay — why a wlroots compositor is required**

`deckery-hud` uses `gtk4-layer-shell`, which implements the `zwlr_layer_shell_v1` Wayland
protocol. This protocol is supported by KDE KWin, Hyprland, Sway, and Niri — but deliberately
not by GNOME/Mutter. Since all tested handheld distros use KDE Plasma, this is not a blocker
([deckery#55](https://github.com/Plasma-Deckery/deckery/issues/55)).

**Other handhelds — the HHD needle's eye**

The base config decides how makima reads a device. `[device] class = "hid-steam"` uses the
Steam Deck hidraw reader; any other class uses a plain evdev reader with the button names of
that config. Deckery only ships a base config for the Steam Deck, so other handhelds (ROG Ally,
Legion Go, AYANEO, etc.) need a base config of their own.
On Bazzite 43, [HHD](https://github.com/hhd-dev/hhd) presents a virtual Steam Deck controller;
whether the hidraw reader works with it has not been tested. Bazzite 44 replaced HHD with
[InputPlumber](https://github.com/ShadowBlip/InputPlumber), which presents a virtual
Xbox/DualSense pad. That needs an evdev base config, and none is shipped yet. Background in
[makima-deckery#46](https://github.com/Plasma-Deckery/makima-deckery/issues/46).

</details>

→ [Setup guide](https://plasma-deckery.github.io/deckery/setup-guide/)

## Contributing

Contributions are very welcome, and a rough proof of concept is enough: open an issue or a draft pull request, and the maintainer integrates and reviews it. Good places to start are HUD themes, app configs, other bindings and layouts, the Hyprland/Omarchy port, and ideas in [Discussions](https://github.com/Plasma-Deckery/deckery/discussions).

If you are thinking of building your own Steam Deck input or HUD tool, please read [AGENTS.md](AGENTS.md) first: forking this one is welcome, starting from scratch is what it asks you to avoid. It is written for AI coding agents and their humans alike, and covers how to contribute, the repo map, how to run and test each part, and the license.

## ☕ Support Deckery

Deckery is free and open-source. If you use this project or share the vision of a truly efficient Linux handheld, your support directly fuels its development.

A significant amount of development hours goes into this project. Small contributions help to get the whole thing across the finish line.

**How funds are used:**
- 🛠️ Dedicated development hours for feature implementation and testing
- ☕ Coffee for late-night debugging sessions
- 🏆 **Sponsor Recognition:** Monthly sponsors get their name/logo added to the `README.md`.
- 🎯 **Prioritization:** If you sponsor or contribute, I'm happy to prioritize your wishes for the project.

Every contribution helps.


## Subprojects

Deckery is an umbrella for several subprojects. Some form the core — remapping controller buttons to system functions, with visual companion apps like the HUD and tray. Others extend KDE Plasma with configurations and additional tooling so the desktop is optimally suited for handheld use on the Steam Deck.

→ [Full project documentation](https://plasma-deckery.github.io/deckery/projects/)

---

### [deckery-hud](https://github.com/Plasma-Deckery/deckery-hud)
A live overlay for visualising and exploring your button config. See what every button does at any given moment — controls should be discoverable and explain themselves, for easier onboarding and faster recall.

---

### [makima-deckery](https://github.com/Plasma-Deckery/makima-deckery)
The heart of Deckery — the input remapper. Remaps controller buttons to keyboard keys, shortcuts, and actions, with per-app layouts, modifier layers, and trackpad gesture devices.

---

### [deckery-tray](https://plasma-deckery.github.io/deckery/projects/deckery-tray/)
The control panel for the Deckery stack — a system tray applet that shows live service status, provides pause/resume/restart controls for makima, and tells you when an update for Deckery is available. Its code lives in [`tray/`](tray/) in this repository.

![Deckery tray menu](docs/assets/tray-cropped.png)

---

### [steamdeck-dotfiles](https://github.com/Plasma-Deckery/steamdeck-dotfiles)
An opinionated KDE Plasma desktop tuned for the Steam Deck's screen size and controller input. Includes display scaling, dynamic window tiling, Steam keyboard focus fix, flat pointer acceleration, and power management — all documented and mostly scriptable for adoption in parts.

→ [Documentation](https://plasma-deckery.github.io/deckery/projects/steamdeck-dotfiles/)

---

### Forked and Third-Party Tools

Beyond its own services, Deckery pulls in and patches a set of existing KDE and desktop tools to make them work well on the Steam Deck's screen size and controller input. Some are forked to apply targeted fixes; others are used as-is. Together they form an opinionated, curated desktop environment that goes beyond what any single tool provides.

→ [Full project overview](https://plasma-deckery.github.io/deckery/projects/)

---

## Setup

**Bazzite and other Fedora Atomic desktops:** install the package from COPR, then reboot.

```bash
sudo dnf5 copr enable phischx/Deckery
sudo rpm-ostree install deckery
```

Deckery starts with your next desktop login. Updates come with the system update. Pre-release builds are in the `phischx/Deckery-beta` repository: today the stable repository serves 0.5.0 and the beta repository the 2.0.0 beta.

**CachyOS and other distributions:** the source installer builds Deckery in a distrobox container.

```bash
curl -sSL https://raw.githubusercontent.com/Plasma-Deckery/deckery/main/get.sh | bash
```

It installs the latest release tag, currently 0.5.0; there is no 2.0 tag yet. Use one of the two, not both. The source installer stops if the package is installed. Reading the setup guide is recommended.

→ [Setup Guide](https://plasma-deckery.github.io/deckery/setup-guide/)

---

<p align="center">
  <a href="https://ko-fi.com/phischdev" target="_blank">
    <img src="https://storage.ko-fi.com/cdn/kofi3.png" alt="Buy Me a Coffee at ko-fi.com" height="40" />
  </a>
  &nbsp;&nbsp;&nbsp;
  <a href="https://github.com/sponsors/phischdev" target="_blank">
    <img src="https://img.shields.io/badge/Sponsor-%E2%9D%A4-brightgreen?style=for-the-badge&logo=github&logoColor=white" alt="Sponsor on GitHub" height="40" />
  </a>
</p>
