# Updates

The tray checks for new Deckery versions on its own and shows the result in its menu. How it checks and what a click does depends on how Deckery was installed:

- **Packaged install** (RPM from COPR, e.g. layered on Bazzite with `rpm-ostree install deckery`): the tray asks the enabled COPR channel. Deckery is updated by the system update, never by the tray itself.
- **Source install** (`get.sh` / `install.sh`, e.g. on CachyOS): the tray compares git tags and installs a new release by running `get.sh`.

The tray decides this once at startup. It counts as packaged when the running tray is not inside a git checkout **and** its files are owned by an RPM (`is_packaged_install()` in `tray/updater.py`). A source install never even calls `rpm`.

## Schedule (both install types)

- **30 seconds** after tray startup: first check
- **Every hour** after that
- A failed check shows "Update check failed — retry" and is retried at the next hourly check, or on click

On a source install the hourly check stops once an update or rollback is offered, because the next step is the user's click. On a packaged install it keeps running, so the label follows newer builds and moves on to "Restart to finish…" after the update.

## Packaged installs

### Which channel is checked

The tray reads every `*.repo` file in `/etc/yum.repos.d` and looks for the two Deckery COPR repos, as written by `dnf copr enable`:

| Repo id | Channel |
|---|---|
| `copr:copr.fedorainfracloud.org:phischx:Deckery` | stable |
| `copr:copr.fedorainfracloud.org:phischx:Deckery-beta` | beta |

A repo counts when it is enabled (a missing `enabled=` counts as enabled, as in dnf) and has a `baseurl`. If both channels are enabled, both are checked and the newer build wins, just as the system update would do.

### How the version is compared

For each enabled channel the tray downloads `repodata/repomd.xml` from the repo's `baseurl` (with `$releasever` and `$basearch` filled in from `/etc/os-release` and the machine architecture), then the primary metadata it points to (`primary.xml.gz`, `primary.xml.zst` or plain `primary.xml`). That is the same data the system update reads, for your own Fedora release and architecture, so a build that does not exist for your system is never offered. Zstandard metadata needs Python 3.14 or newer; on older Pythons the check shows its error state instead of a wrong answer.

The newest binary `deckery-tray` build in the metadata is compared with the installed `deckery-tray` package by RPM version rules (epoch, version, release), using `python3-rpm` or, without it, `rpm`'s own `vercmp`. The menu shows the plain version (`v2.0.0~beta1`); when only the package release changed, it adds the release without the Fedora suffix (`v0.5.0-3`), so the label never names the version you already have.

On rpm-ostree systems the tray also reads `rpm-ostree status --json`. If the deployment for the next boot is not the booted one and already contains the newer `deckery-tray`, the update is downloaded and only waits for a restart.

### Menu states

| State | Label | Clickable | Click |
|---|---|---|---|
| `IDLE` | Check for Updates | yes | start a check |
| `CHECKING` | Checking for updates… | no | — |
| `UP_TO_DATE` | Up to date | yes | check again |
| `UPDATE_AVAILABLE` | Update available: vX.Y.Z | yes | dialog with **Update now** / **Later** |
| `UPDATE_AVAILABLE` (system update cannot be started, see below) | Update available: vX.Y.Z — comes with your next system update | yes | information dialog |
| `RESTART_REQUIRED` | Restart to finish updating to vX.Y.Z | yes | information dialog ("Restart your device to start using it.") |
| `UNAVAILABLE` | Updates not available | no | — |
| `ERROR` | Update check failed — retry | yes | check again |

`UNAVAILABLE` means no Deckery channel is enabled (or the enabled one has no build): nothing can update Deckery on this system, so the tray does not claim "Up to date". The tray icon gets its update badge for `UPDATE_AVAILABLE` and `RESTART_REQUIRED`, not for `UNAVAILABLE`.

### Update now

The **Update now** button is offered only on rpm-ostree systems (`rpm-ostree` present and `/run/ostree-booted` exists) with a terminal. On other systems, for example plain Fedora with dnf, the dialog only explains that Deckery comes with the next system update.

**Update now** opens a terminal window (Konsole, else Ptyxis, else `xdg-terminal-exec`) that runs:

1. `rpm-ostree refresh-md -f`: refreshes the repository metadata first. Without it, `rpm-ostree upgrade` trusts its cached copy for up to 48 hours and would miss the build the tray just found. If this fails, the window says "Could not check for new updates. Check your internet connection, then close this window and try again later." and stops.
2. `rpm-ostree upgrade --unchanged-exit-77`, then reports the result:
    - exit 0: "Done. Restart your device to finish the update."
    - exit 77 (nothing new was staged): "No update was found. Try again later."
    - anything else: "The update did not finish. You can close this window and try again later."

The window waits for Enter before it closes. No `sudo` is needed: the image's polkit rules allow the active local user to refresh and upgrade. This updates the whole system, not only Deckery. `ujust update` is not used, because it skips updates that only touch layered packages, and a Deckery release is exactly that.

When the window closes, the tray checks again, so the menu moves on to "Restart to finish updating to vX.Y.Z".

## Source installs

### How the version is detected

The local version is the tag at HEAD of the deckery checkout:

```bash
git describe --tags --exact-match HEAD
```

The remote version is the highest release tag from the GitHub tags API (no GitHub Release needs to be published, a pushed tag is enough). The tray reads every page of it (100 tags per page, following the `Link: rel="next"` header, at most 10 pages), because the API returns only 30 tags by default and does not sort them by version:

```
GET https://api.github.com/repos/Plasma-Deckery/deckery/tags?per_page=100
```

Tags are ranked with the same rule `get.sh` uses (`tray/versions.py`), so the tray never offers a tag that `get.sh` would not install:

- A release tag is `v` plus dotted numbers, optionally followed by `-alphaN`, `-betaN` or `-rcN`. Anything else (`backup-…`, `v2.0.0-foo`) is skipped.
- Numbers compare numerically (`0.1.10` > `0.1.9`).
- Pre-releases sort below their release, alpha < beta < rc, then by number: `v0.5.0` < `v2.0.0-beta1` < `v2.0.0-beta2` < `v2.0.0-rc1` < `v2.0.0` < `v2.0.1`.

Source installs have no separate beta channel: the newest tag is offered whether it is a pre-release or not. A source install on `v0.5.0` is offered `v2.0.0-beta1`, and one on `v2.0.0-beta1` is offered `v2.0.0` once that tag exists.

The 0.5.0 tray predates this rule and ignores pre-release tags. To move a source install from 0.5.0 to a pre-release, run `get.sh` once by hand (see [Installer script](installer-script.md)); from then on the tray offers newer tags itself.

If the local version is lower than the latest tag, an update is available. If HEAD is not on a release tag, the commit timestamps decide (see `AHEAD_OF_RELEASE` below).

### Menu states

| State | Label | Clickable | Click |
|---|---|---|---|
| `IDLE` | Check for Updates | yes | start a check |
| `CHECKING` | Checking for updates… | no | — |
| `UP_TO_DATE` | Up to date | yes | check again |
| `UPDATE_AVAILABLE` | Update available: vX.Y.Z — Install | yes | run `get.sh` |
| `AHEAD_OF_RELEASE` | Rollback to vX.Y.Z | yes | confirmation dialog, then run `get.sh` |
| `ERROR` | Update check failed — retry | yes | check again |

**`AHEAD_OF_RELEASE`** fires when HEAD is not at an exact tag but its commit timestamp is *newer* than the latest tag: you are running a development snapshot from a commit ahead of the release. This is not an error and the tray icon stays unchanged. Clicking the item runs `get.sh`, which checks out the latest release tag, so it is a rollback to the last release. The timestamps come from local `git log --format=%ct` on HEAD and on the tag; if HEAD is untagged and not newer, the tray offers a normal update.

### Confirmation dialog

- **Rollback** (`AHEAD_OF_RELEASE`): a confirmation dialog is always shown.
- **Update** (`UPDATE_AVAILABLE`): a dialog is shown only if `git status --porcelain` finds uncommitted files in the deckery checkout. With a clean tree, the click runs `get.sh` directly.

If uncommitted files are found, the dialog lists them and uses `WARNING` severity, otherwise `QUESTION`. It defaults to **Cancel**: closing it or pressing Escape does nothing. The dialog texts are currently in German.

### Update flow

Clicking "Install" (or confirming the rollback) opens a Konsole window on the host (`distrobox-host-exec konsole --noclose`) that runs `get.sh` from the checkout:

1. `get.sh` fetches all tags from GitHub with `--force`, so re-tagged releases overwrite stale local refs.
2. It refuses to continue if Deckery is also installed as a system package (see [Installer script](installer-script.md#refusing-a-source-install-on-top-of-the-package)).
3. It finds the highest `v<digit>` tag by version sort, with `versionsort.suffix` set for `-alpha`, `-beta` and `-rc` so a pre-release sorts below its release (`v2.0.0-beta1` < `v2.0.0`, but above `v0.5.0`).
4. It checks out that tag (with `--force`, overwriting manually modified files), exports `DECKERY_RELEASE_TAG` and calls `install.sh`.
5. `install.sh` checks out the same tag in `makima-deckery` and `deckery-hud`, so the three repos are always on the same version.
6. It builds and installs all components.
7. It restarts `deckery-tray.service`, which takes `makima.service` and `deckery-hud.service` with it.

If `install.sh` fails, `get.sh` checks out the previously installed tag again and reinstalls it. The Konsole window stays open after the install (`--noclose`) so any errors are visible.

### Release pinning

All three repos are tagged with the same version on every release:

| Repo | Role |
|---|---|
| `Plasma-Deckery/deckery` | Source of truth for the version; holds `get.sh` and `install.sh` |
| `Plasma-Deckery/makima-deckery` | Must have the matching tag; the installer stops if it is missing |
| `Plasma-Deckery/deckery-hud` | Must have the matching tag; the installer stops if it is missing |

If a sub-repo tag is missing, the installer prints an error and exits:

```
✗ ERROR: Release tag 'vX.Y.Z' not found in makima-deckery.

  This means makima-deckery has not yet published a matching release.
  All three repos must be tagged together for a release to be installable.

  → https://github.com/Plasma-Deckery/makima-deckery/releases
```
