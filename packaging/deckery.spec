Name:           deckery
Version:        2.0.0~beta1
Release:        11%{?dist}
Summary:        Steam Deck input stack for KDE Plasma — meta-package

# next_minor is the first version that would introduce a breaking change.
# Patch releases (2.0.x) are compatible and update independently.
# When a minor bump (2.1.0) happens: update Version and next_minor here and
# in deckery-tray.spec, and tag all component repos simultaneously.
%global next_minor 2.1

License:        GPL-3.0-only
URL:            https://github.com/Plasma-Deckery/deckery

Source0:        %{url}/archive/v%{version}/%{name}-%{version}.tar.gz

BuildArch:      noarch

# Exact lower bound: components must be at least this release.
# Exact upper bound: components must be below the next breaking minor.
# This allows independent patch releases while preventing mixed-minor installs.
Requires:       makima-deckery >= %{version}
Requires:       makima-deckery <  %{next_minor}
Requires:       deckery-hud    >= %{version}
Requires:       deckery-hud    <  %{next_minor}
Requires:       deckery-tray   >= %{version}
Requires:       deckery-tray   <  %{next_minor}

%description
Deckery is a Steam Deck input stack for running KDE Plasma as a desktop
without Steam. This meta-package installs all components:

  makima-deckery  — evdev/hidraw input remapper (Rust, runs as user service)
  deckery-hud     — Wayland layer-shell button layout overlay (GTK4)
  deckery-tray    — System tray applet, game detector, onboarding (GTK3)

Install this package to get the full stack. On Bazzite and other
Fedora Atomic systems:
  sudo dnf5 copr enable phischx/Deckery
  sudo rpm-ostree install deckery
On plain Fedora:
  sudo dnf copr enable phischx/Deckery
  sudo dnf install deckery

The services start automatically with the next graphical login, for every
user. To opt out for one user:
  systemctl --user mask deckery-tray.service

%prep
%autosetup -n %{name}-%{version}

%build
# Nothing to build.

%install
# App icon (for .desktop and KDE launcher)
install -Dm644 tray/icons/tray-ok.svg \
    %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/deckery.svg

# Desktop launcher
install -Dm644 deckery.desktop \
    %{buildroot}%{_datadir}/applications/deckery.desktop

# Shipped configs — read in place, never copied. makima scans this directory
# and ~/.config/deckery/, where a file of the same name overrides the one
# shipped here.
install -dm755 %{buildroot}%{_datadir}/deckery/configs/apps
find configs -name "*.toml" | while read f; do
    rel="${f#configs/}"
    install -Dpm644 "$f" "%{buildroot}%{_datadir}/deckery/configs/$rel"
done
# Explainer for ~/.config/deckery/ — makima copies it there on every start.
install -pm644 configs/README.md %{buildroot}%{_datadir}/deckery/configs/README.md

%files
%license LICENSE
%doc README.md
%{_datadir}/icons/hicolor/scalable/apps/deckery.svg
%{_datadir}/applications/deckery.desktop
%{_datadir}/deckery/

%changelog
* Sun Dec 13 2026 Philipp Schimmelfennig <philipp@plasma-deckery.dev> - 2.0.0~beta1-11
- README and configs/README.md checked against the code: install commands,
  updates, trackpad and override session keys; new Contributing section

* Sat Nov 28 2026 Philipp Schimmelfennig <philipp@plasma-deckery.dev> - 2.0.0~beta1-10
- Ship configs/README.md, so makima can copy the explainer into
  ~/.config/deckery/ for package installs too
- Description: install commands for Fedora Atomic (rpm-ostree) and plain Fedora
- Voice Control config: comment on push-to-talk in English

* Fri Nov 27 2026 Philipp Schimmelfennig <philipp@plasma-deckery.dev> - 2.0.0~beta1-9
- Trackpads config and docs: the mt-trackpad pixel_interval default is now
  12000 (needs makima-deckery 2.0.0~beta1-12)

* Fri Nov 27 2026 Philipp Schimmelfennig <philipp@plasma-deckery.dev> - 2.0.0~beta1-8
- Base config: label the Start button (F10) as Menu

* Thu Nov 26 2026 Philipp Schimmelfennig <philipp@plasma-deckery.dev> - 2.0.0~beta1-7
- Konsole config: drop the inherited Ctrl+Backspace hint, hint Alt+Backspace
  as Delete Word instead (needs makima-deckery 2.0.0~beta1-11)

* Thu Nov 26 2026 Philipp Schimmelfennig <philipp@plasma-deckery.dev> - 2.0.0~beta1-6
- Base config: Ctrl hints for Delete Word and Word Left/Right

* Thu Nov 12 2026 Philipp Schimmelfennig <philipp@plasma-deckery.dev> - 2.0.0~beta1-5
- Claude Desktop config: hint for Ctrl+Enter (Queue Message)

* Thu Nov 12 2026 Philipp Schimmelfennig <philipp@plasma-deckery.dev> - 2.0.0~beta1-4
- Shipped trackpad config: commented-out trackball example for the right pad
- Docs: trackball mode, haptic defaults, graphical-session.target service wiring

* Thu Nov 12 2026 Philipp Schimmelfennig <philipp@plasma-deckery.dev> - 2.0.0~beta1-3
- Configs: icons in action labels (B-17), Insert Desktop, Voice Input and
  Text to Speech tweaks with a binding note, R3 click silent like L2/R2

* Thu Nov 12 2026 Philipp Schimmelfennig <philipp@plasma-deckery.dev> - 2.0.0~beta1-2
- Trackpad haptics in the shipped config and docs use the binding `haptic =`
  form; movement gates (`pixel_interval`, trackball `grid`) sit in the pad section

* Thu Nov 12 2026 Philipp Schimmelfennig <philipp@plasma-deckery.dev> - 2.0.0~beta1-1
- Version aligned with makima-deckery and deckery-hud 2.0.0~beta1
- Shipped config: auto_mute = true, focus_threshold_ms = 1000, haptic ticks on L2/R2
- The new config keys need makima-deckery 2.0.0~beta1, which this package requires
- Docs for auto-mute, focus delay and binding haptics

* Tue Nov 10 2026 Philipp Schimmelfennig <philipp@plasma-deckery.dev> - 0.5.0-2
- Description: services are enabled by deckery-tray, no manual enable step

* Sun Nov 08 2026 Philipp Schimmelfennig <philipp@plasma-deckery.dev> - 0.5.0-1
- Version aligned with makima-deckery and deckery-hud 0.5.0
- All component constraints updated: >= 0.5.0, < 0.6

* Mon Sep 15 2026 Philipp Schimmelfennig <philipp@plasma-deckery.dev> - 0.4.1-1
- Add L1-R4 = Ctrl+A (Select All) to default Steam Deck config
- QAM layer: brightness, track skip, play/pause and mute, active in Gaming Mode
- QAM+R4 puts a screenshot of the current monitor into the clipboard
- Config auto-discovery: user files layer over shipped ones, broken copies fall back
- Exclusive module groups, remembered in preferences.toml
- State file moved to $XDG_RUNTIME_DIR; needs makima-deckery and deckery-hud 0.4.1
- DE-agnostic tray service: graphical-session.target + gamescope-session* guard
- Fix Steam Input setup: Steam is shut down before config is applied

* Thu Sep 11 2026 Philipp Schimmelfennig <philipp@plasma-deckery.dev> - 0.4.0-1
- Minor version bump: 0.3.0 → 0.4.0
- All component constraints updated: >= 0.4.0, < 0.5

* Thu Sep 11 2026 Philipp Schimmelfennig <philipp@plasma-deckery.dev> - 0.3.0-3
- Fix config seeding: use shutil.copytree so apps/ subdir is copied on
  first-run (os.listdir+copy2 silently skipped subdirectories)
- Fix per-app config scan: look in apps/*.toml instead of old *::*.toml glob
- Fix RPM version detection in updater: fall back to rpm -q when no git repo
  present (Copr installs always showed "update available" due to unknown version)
- Update spec for new config structure: recursive find over configs/ replaces
  manual installs; removes stale desktop_neptune.vdf and Steam Deck::*.toml refs

* Sat Aug 16 2026 Philipp Schimmelfennig <philipp@plasma-deckery.dev> - 0.3.0-1
- Initial meta-package release
- Pulls in makima-deckery, deckery-hud, deckery-tray at compatible versions
- Version range constraint: >= current minor, < next minor
  Patch releases update independently; minor bumps require coordinated release
