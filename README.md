# NSO GameCube Controller Bridge (Windows, USB)

Makes the **Nintendo Switch Online (Switch 2) GameCube controller** work on Windows 10/11 over
**USB-C**, as a virtual **Xbox 360 controller**, **with rumble and analog triggers**. Works with
Dolphin, Steam, and any XInput game.

> Unofficial. Not affiliated with or endorsed by Nintendo. Use at your own risk.
> Wired USB only (no Bluetooth). Tested on one controller / one PC so far — bug reports and `--dump` logs are welcome!

## Download

Grab the latest Windows executable from the **[GitHub Releases page](https://github.com/nickey-diorio/NSO_Gamecube_Controller_Windows/releases/latest)** (`NSO-GC-Bridge.exe` + SHA-256 checksum), or run `python nso_gc_bridge.py` directly from source.

## One-time setup

1. **Install ViGEmBus** (virtual controller driver): download `ViGEmBus_Setup_x64.msi` from
   <https://github.com/nefarius/ViGEmBus/releases>, install, and reboot if prompted.
2. **Install WinUSB on the controller's vendor interface** with [Zadig](https://zadig.akeo.ie):
   plug the controller in with USB-C, open Zadig, *Options > List All Devices*, choose the entry
   for the controller that says **Interface 1** (`VID 057E`, `PID 2073`), select **WinUSB**, click
   *Install/Replace Driver*, then unplug and replug the controller.
   Do **not** change Interface 0 — that is the normal HID interface the program reads input from.
   (Interface 1 is required because the controller stays silent until it receives setup commands.)

## Use

Run **`NSO-GC-Bridge.exe`** (or `python nso_gc_bridge.py`) to open the desktop app with:
- **Live visual input monitor** (Control Stick, yellow C-Stick, L/R analog trigger bars + digital click highlight, D-Pad, and face buttons)
- **One-click Start / Stop Bridge**, **Test Rumble**, **Player LED (1–4)**, **Deadzone slider**, and **Rumble toggle**
- **Scan Devices**, built-in **Setup Guide**, and **Copy Log** for troubleshooting

Leave it open while you play and start it **before** launching games or emulators. Close other controller software (such as Steam Input for Switch controllers or other bridges) so nothing else holds the controller.

Prefer a terminal? Pass `--cli` (for example `python nso_gc_bridge.py --cli --dump`).

Dolphin: *Controllers > GameCube Port 1 > Standard Controller > Configure*, device
`XInput/0/Gamepad`.

| GameCube | Xbox 360 (XInput) |
|---|---|
| A / B / X / Y | A / B / X / Y |
| Z | RB |
| L / R analog | LT / RT (digital end-click forces `255` full press) |
| "ZL" bit | LB |
| Start | Start |
| Home | Guide |
| Capture | Back |
| C button | R3 |
| D-pad, both sticks | D-pad, both sticks |

Edit `BUTTON_MAP` at the top of `nso_gc_bridge.py` to remap.

### Options

```text
--player 1-4            player LED pattern (default 1)
--deadzone 0.05         radial stick deadzone 0.0..0.5 (default 0.05)
--no-rumble             disable rumble forwarding
--rumble-interval-ms 4  rumble pulse period in ms, >= 1 (default 4)
--test-rumble           buzz twice after connecting
--minimal-init          send only report-format + LED setup commands
--no-init               skip USB setup commands (diagnostics)
--hid-index N           pick a different HID entry if several are listed
--list-devices          list detected USB/HID entries and exit
--dump                  print raw input reports (diagnostics)
--version               print version and exit
```

## Troubleshooting

| Symptom | Try |
|---|---|
| "Could not create the virtual Xbox 360 controller" | Install ViGEmBus, reboot |
| "Access denied" / "could not open vendor interface" | Install WinUSB on **Interface 1** (Zadig); close Steam/other tools; replug |
| "no input reports received" | Run `--list-devices`, try `--minimal-init`, `--hid-index 1`, or replug |
| Game reacts twice | Hide the physical controller with [HidHide](https://github.com/nefarius/HidHide) |
| Windows SmartScreen / antivirus warning | Common for unsigned PyInstaller executables; build it yourself (below) or run the `.py` |

## Build the exe yourself

Run `build_exe.bat` on Windows (Python 3.9+), or push a version tag like `v1.0.1` to trigger the
included GitHub Actions workflow (`.github/workflows/release.yml`), which runs unit tests, builds
`NSO-GC-Bridge.exe`, generates a SHA-256 checksum, and attaches both to the GitHub Release.

## Run unit tests

```text
python -m unittest discover -s tests -v
```

## How it works

Setup commands go to the vendor interface's bulk endpoints (`pyusb` / `libusb`), input reports
(report id `0x0A`, or unified `0x05`) are read from the HID interface (`hidapi`), converted, and
sent to a ViGEm virtual Xbox 360 pad (`vgamepad`). The GameCube controller's on/off ERM rumble motor
is driven with HID output reports (report id `3`), pulsed using error diffusion so different
strengths feel distinct.

## Credits

Protocol knowledge from the community: the Linux kernel `hid-nintendo` Switch 2 patches (Vicki
Pfau), [NSO-GameCube-Controller-Pairing-App](https://github.com/RyanCopley/NSO-GameCube-Controller-Pairing-App)
(RyanCopley, BLE notes), [BlueRetro](https://github.com/darthcloud/BlueRetro) and
[ndeadly/switch2_controller_research](https://github.com/ndeadly/switch2_controller_research).
Built with [vgamepad](https://github.com/yannbouteiller/vgamepad), ViGEmBus, hidapi and PyUSB.

Project by **Nickey Diorio** — [nickeydiorio.com](https://nickeydiorio.com)
