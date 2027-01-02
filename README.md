# NSO GameCube Controller Bridge (Windows, USB)

> **Beta branch (`beta/one-click-setup`, `v1.2.0-beta.2`):** This branch tests the in-app One-Click Driver Setup assistant and minimize/close to Windows system tray. For the stable release, stick to [`main`](https://github.com/nickey-diorio/NSO_Gamecube_Controller_Windows/tree/main) and [v1.1.3 (`releases/latest`)](https://github.com/nickey-diorio/NSO_Gamecube_Controller_Windows/releases/latest).

This tool lets you use the Nintendo Switch Online (Switch 2) GameCube controller on Windows 10 or 11 over USB-C. It exposes the controller as a virtual Xbox 360 pad with analog triggers and rumble, so it works with Dolphin, Steam, and any XInput game.

<!-- NICKEY: 1-2 sentences in your words on why you built this / what was annoying to figure out -->

<p align="center">
  <img src="assets/screenshots/ui-main.png" alt="NSO GameCube Controller Bridge main window" width="640">
</p>

Limits: unofficial project, not affiliated with Nintendo. Wired USB-C only (no Bluetooth), and Windows only.

## Setup

Full step-by-step instructions (with `joy.cpl` check, troubleshooting, how to undo, checksum check, and FAQ) are in **[docs/SETUP.md](docs/SETUP.md)**.

Short version:
1. Download `NSO-GC-Bridge.exe` from the [latest release](https://github.com/nickey-diorio/NSO_Gamecube_Controller_Windows/releases/latest) (plus the `.sha256` checksum if you want to verify it).
2. Install [ViGEmBus](https://github.com/nefarius/ViGEmBus/releases) and reboot if asked.
3. Plug in the controller with a USB-C data cable, open [Zadig](https://zadig.akeo.ie), turn on **Options > List All Devices**, pick **Interface 1** (`057E:2073`), and install **WinUSB**. **Do not replace Interface 0.** Unplug and replug.
4. Run `NSO-GC-Bridge.exe` (if SmartScreen warns about an unsigned app, click **More info > Run anyway**), wait for **Connected**, and leave it open while you play.
5. In Dolphin, pick `XInput/0/Gamepad` under *Controllers > GameCube Port 1 > Standard Controller > Configure*.

<p align="center">
  <img src="assets/screenshots/ui-active.png" alt="Live input monitor showing sticks, analog triggers, and buttons" width="640">
</p>

<p align="center">
  <img src="assets/screenshots/ui-setup-guide.png" alt="Built-in Setup Guide window" width="460">
</p>

## Button mapping

- A / B / X / Y map to A / B / X / Y
- Z maps to RB, ZL maps to LB
- L and R analog triggers map to LT and RT (the full click snaps to 255)
- Start maps to Start, Home maps to Guide, Capture maps to Back, C maps to R3
- D-pad, Control Stick, and C-Stick map directly

Edit `BUTTON_MAP` near the top of `nso_gc_bridge.py` to change bindings.

## Troubleshooting

- Virtual controller error: install ViGEmBus and reboot.
- Access denied / vendor interface error: install WinUSB on **Interface 1** only, close Steam or other controller apps, and replug.
- Connected with no input: try **Scan Devices**, toggle **Minimal init**, or test another USB-C data cable.
- Double input in a game: hide the physical pad with [HidHide](https://github.com/nefarius/HidHide).

## Reporting a bug

Open a GitHub issue and include your Windows version, what you tried, and the output of:

```text
python nso_gc_bridge.py --list-devices
python nso_gc_bridge.py --cli --dump
```

Please do not post personal contact info. For security issues, see [SECURITY.md](SECURITY.md).

## Build or run from source

Requires Windows Python 3.10+ (tested on 3.12):

```text
python -m pip install --require-hashes --no-deps -r requirements-lock.txt
python nso_gc_gui.py
```

CLI mode: `python nso_gc_bridge.py --cli` (flags: `--player 1-4`, `--deadzone 0.05`, `--no-rumble`, `--rumble-interval-ms 4`, `--test-rumble`, `--minimal-init`, `--no-init`, `--hid-index N`, `--list-devices`, `--dump`, `--version`).

Run `build_exe.bat` to build `dist\NSO-GC-Bridge.exe`, and run tests with:

```text
python -m unittest discover -s tests -v
```

## How it works

Setup commands go to the vendor interface bulk endpoints (`pyusb` / `libusb`). Input reports (`0x0A`, or unified `0x05`) are read from HID (`hidapi`) and forwarded to a ViGEm virtual Xbox 360 controller (`vgamepad`). Rumble pulses HID output report `3` with error diffusion so different strengths feel distinct on the GameCube's on/off motor.

## Credits

Protocol notes from Linux kernel `hid-nintendo` Switch 2 patches (Vicki Pfau), [NSO-GameCube-Controller-Pairing-App](https://github.com/RyanCopley/NSO-GameCube-Controller-Pairing-App) (RyanCopley), [BlueRetro](https://github.com/darthcloud/BlueRetro), and [ndeadly/switch2_controller_research](https://github.com/ndeadly/switch2_controller_research). Built with [vgamepad](https://github.com/yannbouteiller/vgamepad), ViGEmBus, hidapi, and PyUSB.

Project by Nickey Diorio ([nickeydiorio.com](https://nickeydiorio.com)).
