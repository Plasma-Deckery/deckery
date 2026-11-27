# Installer Script

!!! note "Source installs only"
    This page is about the source installer (`get.sh` / `install.sh`), used where no Deckery package exists, for example on CachyOS. On Bazzite and other Fedora systems Deckery is installed as a package from COPR and updated by the system update; do not run `get.sh` there. The installer refuses to run on top of the package anyway (see below).

`install.sh` is the umbrella installer for the full Deckery stack. It is idempotent: re-running is safe and updates the components (to the pinned release tag, or to the latest `main` in development mode).

## What it does

### Refusing a source install on top of the package

If Deckery is installed as a system package (`deckery`, `deckery-tray`, `makima-deckery` or `deckery-hud` found by `rpm -q` on the host, or requested/layered in any `rpm-ostree` deployment), the installer stops before touching anything and names the packages. It tells you to update via the system update (`rpm-ostree upgrade`, or `sudo dnf upgrade` on non-atomic Fedora), or to remove the packages first (`rpm-ostree uninstall …` and reboot, or `sudo dnf remove …`) to switch to a source install. A source install next to the packages would shadow them, and their updates would stop having any effect.

The check runs on the host also when the installer runs inside a container (via `distrobox-host-exec`). Developers who want both anyway set `DECKERY_FORCE_SOURCE=1` or pass `--force-source` (to `get.sh` or `install.sh`). `get.sh` runs the same check (`package-guard.sh`, read from the fetched `origin/main`) before it checks out any tag; on a fresh clone it then removes the clone again.

### Steps

1. **Check for distrobox**: if `distrobox` is missing, the installer stops and asks you to install it with your distribution's package manager.

2. **Clone / update sub-repos**: clones `makima-deckery` and `deckery-hud` next to the deckery repo. When running from a tagged release, each sub-repo is checked out at the **same tag** as the main repo; if a matching tag is missing in a sub-repo, the installer exits with an error. In development mode (no tag) each sub-repo is fast-forwarded to `origin/main`; a checkout on another branch, with local commits or with uncommitted changes in the way is left untouched with a warning. A one-line summary per repo (branch, upstream, last commit) follows. See [Updates](updates.md#release-pinning) for the release-pinning mechanism.

3. **Create the distrobox container**: runs `distrobox create --name deckery --image archlinux:latest` if no `deckery` container exists. The container is shared by all three services.

4. **Prepare the user config directory**: creates `~/.config/deckery/` if it is missing. Nothing is copied or symlinked: makima reads the shipped configs straight out of the repo and treats a user file of the same name as an override (see [Configuration](../configuration.md)).

    Installs predating that model have a copy of every shipped config sitting in the user directory. As overrides those copies shadow the shipped file forever, so they are cleared out, but as a **one-time migration**, recorded by a stamp file (`~/.config/deckery/.copy-scheme-migrated`), and by **moving** rather than deleting:

    - A file in `~/.config/deckery/` carrying the name of a shipped config is also exactly what the documentation tells you to create in order to customise one. A sweep that ran on every update would delete the customisation it had just asked for.
    - A leftover copy and a deliberate override cannot be told apart by then, so the ambiguity is resolved by keeping the file. Everything swept lands in `~/.config/deckery/replaced-by-update/` for you to check and delete. The old installer's `*.toml.old` backups are moved there too.
    - `preferences.toml` is never swept: it is your own state, not a config copy.
    - Symlinks are skipped outright. The old scheme copied, so a link is somebody's dotfile manager pointing at its own store.
    - Names that used to be shipped and are not any more are swept too. The loop enumerates what ships *today*, so without that list a copy of the old base config would survive and go on claiming the same controller.

    After the stamp is set, nothing under `~/.config/deckery/` is ever swept again.

5. **Install Deckery Tray**: installs the tray's Python/GTK3 packages inside the container, links `deckery-tray-launch` to `~/.local/bin/deckery-tray`, links `systemd/deckery-tray.service` into `~/.config/systemd/user/`, enables it and restarts it. The tray comes first because `makima.service` and `deckery-hud.service` are bound to its unit, which must exist before either is started.

6. **Build and install Makima**: delegates to `makima-deckery/install.sh`, which installs the udev rule for `/dev/uinput` (asks for `sudo` once, only when the rule changed), installs the build packages in the container, compiles the Rust binary there and installs `makima.service`.

7. **Install Deckery HUD**: delegates to `deckery-hud/install.sh`, which installs Python/GTK4 packages inside the container and links and enables `deckery-hud.service`.

8. **Remove the legacy Steam Input file**: deletes `~/.config/deckery/desktop_neptune.vdf` if it is present from a previous install.

9. **Install the app icon and `.desktop` launcher**: copies the icon to the hicolor icon theme and installs `deckery.desktop` into `~/.local/share/applications/` (and onto `~/Desktop` if that folder exists), so Deckery appears in the application launcher.

After step 9 the installer checks whether Steam Input is already disabled for the Desktop. If not, it asks once (only when run in a terminal; skipped in non-interactive mode):

- **Disable Steam Input**: writes the `configset_controller_neptune.vdf` entry that points Steam's Desktop controller profile to `empty.vdf`. You can always do this later via the tray (yellow indicator).

If the run was a rollback after a failed update (see below), the final banner says "Update failed" and names the version that was restored.

## Service hierarchy

Deckery-tray manages the entire stack. On a source install these are user units in `~/.config/systemd/user/`:

```
graphical-session.target   ← desktop session; the tray skips itself while gamescope-session* is active
    └── deckery-tray.service   ← starts on login, owns the distrobox container
            ├── makima.service         (BindsTo tray — cannot run without it)
            └── deckery-hud.service    (BindsTo tray — cannot run without it)
```

Starting the tray starts everything (`makima.service` and `deckery-hud.service` are `WantedBy=deckery-tray.service`). Stopping it stops everything cleanly. The source tray unit starts the container itself (`ExecStartPre=podman start deckery`). The packaged units differ; see [Deckery Tray](../projects/deckery-tray.md#packaged-and-source-units).

## Manual invocation

```bash
# First install / update of a source install: always use get.sh
bash <(curl -sSL https://raw.githubusercontent.com/Plasma-Deckery/deckery/main/get.sh)

# Install the current main branch instead of the newest tag (development / testing)
bash <(curl -sSL https://raw.githubusercontent.com/Plasma-Deckery/deckery/main/get.sh) --main
```

`get.sh` clones the deckery repo to `~/.local/share/deckery/deckery` (or fetches all tags into an existing clone), runs the package check, and then:

- **default**: checks out the newest `v<digit>` tag, including pre-release tags. Pre-releases sort below their release (`v2.0.0-beta1` < `v2.0.0-rc1` < `v2.0.0`) but above every older release. It sets `DECKERY_RELEASE_TAG` to that tag and calls `install.sh`. If no tag exists, it falls back to `main`.
- **`--main`**: checks out and pulls `main`, sets `DECKERY_RELEASE_TAG` empty, and calls `install.sh` in development mode.
- **`--force-source`**: skips the package check (same as `DECKERY_FORCE_SOURCE=1`).

If `install.sh` fails during an update and the previous install was on a release tag, `get.sh` checks out that tag and runs `install.sh` again with `DECKERY_ROLLBACK=1`.

The tray ranks tags with the same rule, so it offers exactly the tag `get.sh` will install, pre-releases included. Only the 0.5.0 tray ignores pre-release tags; from 0.5.0, run `get.sh` by hand once to reach a pre-release (see [Updates](updates.md#source-installs)).

Running `install.sh` directly uses the tag at HEAD if there is one (`git describe --tags --exact-match`); on an untagged commit it runs in development mode (sub-repos are fast-forwarded to their `main` instead of a matching tag).
