# Changelog

## v1.2.0-beta.2 (Jan 2027, Pre-release)
- Added a native Windows system tray icon (`tray_icon.py`, zero extra dependencies)
- Minimizing or closing (`X`) the window now hides it to the system tray (the `^` chevron area by the clock) so the bridge keeps running in the background
- Left-click or double-click the tray icon to reopen; right-click for Open Window, Start/Stop Bridge, and Exit
- Added a "To Tray" button and a "Minimize/close to tray" toggle in the footer (on by default)
- Tray tooltip tracks live bridge status and shows a one-time notice the first time it hides

## v1.2.0-beta.1 (Jan 2027, Pre-release)
- Kept on separate branch `beta/one-click-setup` (stable `main` / `v1.1.3` unchanged)
- Added `driver_setup.py` to check ViGEmBus and `057E:2073` USB interface drivers live without needing admin rights
- Setup Guide is now a live One-Click Driver Setup assistant that launches the bundled signed `ViGEmBusSetup_x64.msi` and downloads/SHA-256-verifies official `zadig-2.9.exe`
- Warns immediately if Interface 0 (`MI_00`) looks replaced with WinUSB
- Shows a setup banner on the main window when ViGEmBus is missing
- Added unit tests for PnP parsing, Zadig `oem*.inf` detection, MSI lookup, and checksum verification (14/14 passing)

## v1.1.3 (Jan 2027)
- Set `VGAMEPAD_SKIP_VIGEMBUS_INSTALL=true` during installs so `vgamepad`'s `setup.py` does not launch an interactive ViGEmBus MSI wizard and hang headless CI builds
- Added a 15-minute job timeout to the build job

## v1.1.2 (Jan 2027)
- Pinned dependencies with a hashed Windows Python 3.12 lockfile (`requirements-lock.txt`)
- Hardened the release workflow with SHA-pinned actions, split permissions, and build provenance attestation
- Added `docs/SETUP.md`, `SECURITY.md`, Dependabot config, and updated `.gitignore`
- Built and attached the Windows exe and SHA-256 checksum directly through GitHub Actions

## v1.1.1 (Jan 2027)
- Widened the main window so buttons, the status badge, and the Minimal init checkbox do not clip at 125%+ Windows scaling
- Made the Setup Guide dialog taller with the app icon so the bottom buttons fit cleanly
- Added space between the trigger readouts and the Z/ZL pills
- Rewrote the README with beginner setup steps and UI screenshots

## v1.1.0 (Jan 2027)
- Added a desktop GUI with a live input monitor (sticks, analog triggers, D-pad, buttons)
- Added Start/Stop Bridge, Test Rumble, Player LED picker, deadzone slider, Rumble toggle, Scan Devices, Setup Guide, and Copy Log
- Added custom app icon, PyInstaller build script, unit tests, and GitHub Actions release workflow

## v1.0.0 (Nov 2026)
- Initial command-line bridge for the NSO (Switch 2) GameCube controller over USB-C to a virtual Xbox 360 pad with analog triggers and rumble
