# Changelog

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
