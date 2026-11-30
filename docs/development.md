# Development

Deckery is three repos: [deckery](https://github.com/Plasma-Deckery/deckery) (tray, shipped configs, installer, packaging), [makima-deckery](https://github.com/Plasma-Deckery/makima-deckery) (the input daemon, Rust) and [deckery-hud](https://github.com/Plasma-Deckery/deckery-hud) (the overlay, Python). Each keeps its spec files in `packaging/`. The deckery repo builds two packages: `deckery`, the meta-package that also carries the shipped configs (`/usr/share/deckery/`), and `deckery-tray`.

## Dev install

Development runs against a source install, not the RPMs. `get.sh --main` clones all three repos into `~/.local/share/deckery/` at their `main` branch and runs `install.sh`, which installs the user units into `~/.config/systemd/user/`. Without `--main`, `get.sh` checks out the newest release tag.

A source install next to the packages is a second, complete installation: its units and binaries in `~/.local` shadow the packaged ones, and package updates stop having any effect. `get.sh` and `install.sh` therefore refuse to run when a Deckery package is installed, unless you pass `--force-source` (`get.sh`) or set `DECKERY_FORCE_SOURCE=1` (`install.sh`).

## Build environment

Builds run inside the `deckery` [Distrobox](https://distrobox.it/) container (Arch Linux). The makima-deckery and deckery-hud installers create it (`distrobox create --name deckery --image archlinux:latest`) and install their build packages into it.

## Redeploying a change

Each repo has a script that puts the working tree into the installed copy and restarts its service. None of them needs sudo, and all of them deploy uncommitted changes too.

| Repo | Script | What it does |
|---|---|---|
| makima-deckery | `./redeploy.sh` | builds with `cargo build --release` inside the `deckery` container, copies the binary to `~/.local/bin/makima-deckery` and restarts `makima.service` |
| deckery-hud | `./redeploy-hud.sh` | copies `src/` into `~/.local/share/deckery/deckery-hud/src/`, removes files that no longer exist in the repo, and restarts `deckery-hud.service` |
| deckery | `./redeploy-tray.sh` | copies `tray/` into `~/.local/share/deckery/deckery/tray/` and restarts `deckery-tray.service` |

The HUD and tray scripts copy only the code. Unit files are left alone because they need a `daemon-reload`. Restarting `deckery-tray.service` restarts makima and the HUD as well, because both are bound to it (`BindsTo=deckery-tray.service`).

## Config

`~/.config/deckery/` is never touched by a redeploy or a service restart. makima reads the shipped configs in place: from `~/.local/share/deckery/deckery/configs/` on a source install, otherwise from `/usr/share/deckery/configs/` (`DECKERY_SYSTEM_CONFIG` overrides both). It watches both that directory and `~/.config/deckery/`, so a change to any `.toml` file there is picked up within a second, without a restart.

## Tests

| Repo | Command | Notes |
|---|---|---|
| makima-deckery | `distrobox enter deckery -- cargo test --workspace` | unit tests for makima and `deckery-controller`, plus end-to-end tests in `src/event_loop/tests/`: they drive the production event reader with Steam Deck input and the shipped config loading path, and read back what it emits, without `/dev/uinput` |
| deckery | `python3 -m pytest tray/tests` | tray tests; `conftest.py` mocks the GTK stack, so no display is needed |
| deckery-hud | `distrobox enter deckery -- python3 -m pytest tests` | HUD tests; run them in the container, where the HUD's Python dependencies (`tomlkit`, numpy, the fonts) are installed |

`.cargo/config.toml` in makima-deckery limits builds to two jobs, because a full `cargo test` with one job per core can run out of memory.

The deckery repo's [testing/](https://github.com/Plasma-Deckery/deckery/tree/main/testing) directory has an acceptance run against a live install (`testing/acceptance.py`), an installer self-check (`testing/test-installer-guards.sh`) and the scripts for the QEMU test VMs (Bazzite, CachyOS) with controller passthrough. Its README describes them.

## Packaging and releases

Packages are built on [COPR](https://copr.fedorainfracloud.org/coprs/phischx/) from the spec files in each repo's `packaging/` directory, through `.copr/Makefile` (`make srpm`):

| COPR project | Built from | Channel |
|---|---|---|
| `phischx/Deckery` | the `release` branch | stable |
| `phischx/Deckery-beta` | `main` | beta |

Both projects rebuild automatically on every push to their branch. There is no separate beta spec. A package only reaches users when its version-release is new, so a change that should ship comes with a `Release:` bump in its spec.

The versions move in lockstep: `deckery` and `deckery-tray` require the other components at `>= %{version}` and `< %{next_minor}` (`packaging/deckery.spec`, `packaging/deckery-tray.spec`). Patch releases update independently. For a minor bump, update `Version` and `next_minor` in both specs and tag all component repos at the same time.
