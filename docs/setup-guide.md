# Setup Guide

## 1. Installation

There are two ways to install Deckery. Use one of them, not both.

- **Package (recommended):** Bazzite and other Fedora Atomic desktops with KDE Plasma. Deckery is a system package and is updated with your system.
- **Source install:** CachyOS and other distributions, and developers. A script builds Deckery in a distrobox container.

Which version you get today (November 2026):

| Path | Version |
|---|---|
| `phischx/Deckery` (stable) | 0.5.0 |
| `phischx/Deckery-beta` | 2.0.0 beta (`2.0.0~beta1`) |
| `get.sh` | the latest release tag, currently 0.5.0; there is no 2.0 tag yet |
| `get.sh --main` | the current `main` branch (development) |

### Bazzite / Fedora Atomic: package

**Requirements:** Bazzite or another Fedora Atomic desktop with KDE Plasma 6 (Wayland), Fedora 43 or 44, x86_64.

Enable the Deckery repository and install the package:

```bash
sudo dnf5 copr enable phischx/Deckery
sudo rpm-ostree install deckery
```

Then restart your device. Deckery starts with your next desktop login: the tray icon, a small D-pad icon, appears in the taskbar. If it shows all services as active, the installation is complete. No further setup command is needed; the package enables its services for every user.

**Beta channel:** pre-release builds are published in a separate repository, `phischx/Deckery-beta`. To use it, enable it instead of the stable one:

```bash
sudo dnf5 copr disable phischx/Deckery
sudo dnf5 copr enable phischx/Deckery-beta
```

Then update as described under [Updates](#updates). Keep only one of the two repositories enabled.

### Other distributions: source install

**Requirements:**

- KDE Plasma 6 (Wayland)
- [`distrobox`](https://distrobox.it/#installation)
- Internet connection

Paste this into a terminal. It clones the repo, checks out the latest release and runs the installer:

```bash
curl -sSL https://raw.githubusercontent.com/Plasma-Deckery/deckery/main/get.sh | bash
```

Or, if you prefer to inspect first (this installs the `main` branch, not a release):

```bash
git clone https://github.com/Plasma-Deckery/deckery.git ~/.local/share/deckery/deckery
bash ~/.local/share/deckery/deckery/install.sh
```

Re-running is safe — the script is idempotent. The installer stops if Deckery is already installed as a package. See [Installer Script](reference/installer-script.md) for details.

After setup, the tray icon, a small D-pad icon, appears in the taskbar. If it shows all services as active, the installation is complete.

### Starting the tray again

Deckery starts with your desktop session. If you quit the tray, start it again with **Deckery** in your application launcher.

## 2. Configure Steam Input for coexistence

Steam has its own default button mapping for desktop mode. Deckery disables it entirely using Steam's own **Local Selection** mechanism: it writes a single entry into `configset_controller_neptune.vdf` that points Steam's Desktop controller profile to its built-in `empty.vdf`, which contains no bindings at all. No sudo is required, and Steam updates work normally.

### The Steam Input tray item

The Deckery tray checks the configset file every 2 seconds and shows the current state in the menu:

| Indicator | Label | Meaning |
|---|---|---|
| Green | **Steam Input: disabled** | The configset entry is in place — no action needed |
| Yellow | **Steam Input: still active — click to disable** | The entry is missing — click to disable |
| | **Steam Input: not logged in** | No Steam account has logged in on this device yet. Start Steam and log in once |
| | **Steam Input: config missing** | Steam is logged in, but its controller config file was not found |

Clicking the yellow item closes Steam if it is running, then writes the configset entry. Start Steam again afterwards.

On a package install this tray item is the only way to do it: after the first login, click the yellow item once.

### During a source install

When it runs in an interactive terminal, the installer asks whether you want to disable Steam Input now. With `curl … | bash` it cannot ask, and you do it with the yellow tray item instead.

## 3. First steps

- Press the **left stick (L3)** to show or hide the HUD overlay. It shows what every button does right now.
- Double-click the **QAM (···)** button to turn Gaming Mode on or off. Gaming Mode also turns on by itself when a Steam game or Big Picture has focus.
- To change bindings, see [Configuration](configuration.md).

## Updates

### Package install

When a new version is available in your repository, the tray shows **Update available: vX**. Click it, then **Update now**. A terminal window opens and runs

```bash
rpm-ostree refresh-md -f
rpm-ostree upgrade
```

This updates your whole system, not only Deckery, and can take a while. [Updates](reference/updates.md#packaged-installs) explains how the tray decides that an update is available. Restart your device afterwards. Until you do, the tray shows **Restart to finish updating to vX**.

You can run the same two commands yourself. Bazzite's automatic update can skip an update that only changes layered packages such as Deckery, so use **Update now** or the commands above.

If no Deckery repository is enabled, the tray shows **Updates not available**.

### Source install

Use the **Check for Updates** entry in the Deckery tray menu. When a new release is found, it shows **Update available: vX — Install**; clicking it opens a terminal that runs `get.sh`.

To update manually:

```bash
bash <(curl -sSL https://raw.githubusercontent.com/Plasma-Deckery/deckery/main/get.sh)
```

This fetches the latest release tag and re-runs the installer — the same steps the tray menu triggers. See [Updates](reference/updates.md#source-installs) for details.

!!! warning "Do not use `git pull && install.sh` to update"
    That would stay on the `main` branch rather than checking out the latest release tag. Use `get.sh` to update a source install.

## Uninstall

### Package install

If you want Steam's own desktop controller bindings back, restore them **before removing the package**, with Steam closed. The command is part of the package and is gone once it is removed:

```bash
python3 /usr/lib/deckery/tray/steam_bridge.py --remove
```

Then remove the package, disable the repository and restart:

```bash
sudo rpm-ostree uninstall deckery
sudo dnf5 copr disable phischx/Deckery
```

Use `phischx/Deckery-beta` in the second command if you enabled the beta channel. `rpm-ostree uninstall deckery` also removes the Deckery packages it pulled in, unless you installed one of them separately; check with `rpm-ostree status`.

Your own config files in `~/.config/deckery/` (and the HUD's settings in `~/.config/deckery-hud/`, if present) are kept.

### Source install

To remove all Deckery services, binaries, and the distrobox container:

```bash
bash ~/.local/share/deckery/deckery/uninstall.sh
```

This will ask for confirmation before doing anything. Pass `--yes` to skip:

```bash
bash ~/.local/share/deckery/deckery/uninstall.sh --yes
```

**What gets removed:**

- All Deckery systemd user services (stopped, disabled, and deleted)
- Installed binaries and symlinks in `~/.local/bin/`
- The Steam Input entry Deckery wrote, so Steam's desktop controller bindings come back
- The `deckery` distrobox container
- The app icon and `.desktop` launcher
- The cloned repos in `~/.local/share/deckery/`, including the configs Deckery ships

**What is kept:**

- Your own config files in `~/.config/deckery/`

Anything you wrote or overrode yourself survives an uninstall. To remove that too, delete `~/.config/deckery/` manually afterwards.
