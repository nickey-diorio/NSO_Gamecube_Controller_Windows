# NSO GameCube Controller Bridge (Windows, USB)

Use your **Nintendo Switch Online (Switch 2) GameCube controller** on **Windows 10 or 11** over **USB-C** — complete with **analog triggers**, **rumble**, and a **live visual input monitor**. It shows up as a standard Xbox 360 controller, so it works out of the box with **Dolphin**, **Steam**, and any XInput PC game.

<p align="center">
  <img src="assets/screenshots/ui-main.png" alt="NSO GameCube Controller Bridge desktop app window" width="640">
</p>

> **Heads up:** Unofficial hobby project, not affiliated with or endorsed by Nintendo. **Wired USB-C only** (no Bluetooth).

---

## Quick Start (5 Easy Steps)

You **do not** need Python, coding tools, or a command prompt.

### 1. Download the app
Go to the **[Releases page](https://github.com/nickey-diorio/NSO_Gamecube_Controller_Windows/releases/latest)** and download **`NSO-GC-Bridge.exe`**. Put it anywhere convenient (like your Desktop or a Games folder).

*(Windows SmartScreen may show a blue "Windows protected your PC" warning because this is a free, unsigned indie app. Click **More info → Run anyway** — or build it yourself from source below.)*

### 2. Install ViGEmBus *(one time only)*
This free driver lets Windows create a virtual Xbox 360 controller:
- Download and run **`ViGEmBus_Setup_x64.msi`** from **[ViGEmBus Releases](https://github.com/nefarius/ViGEmBus/releases)**.
- Restart your PC if it asks.

### 3. Set up the USB driver with Zadig *(one time only)*
The controller stays silent over USB until the app sends a quick wake-up command, which needs the **WinUSB** driver on **Interface 1 only**:
1. Plug your NSO GameCube controller into your PC using a **USB-C data cable**.
2. Download and open **[Zadig](https://zadig.akeo.ie)**.
3. Click **Options → List All Devices**.
4. In the dropdown menu, pick the entry that says **`Interface 1`** (USB ID **`057E 2073`**).
   > **Important:** Leave **Interface 0** alone! That is the regular controller interface the app reads buttons from.
5. Make sure the target driver on the right says **WinUSB**, then click **Install Driver** (or **Replace Driver**).
6. Unplug and plug the controller back in.

<p align="center">
  <img src="assets/screenshots/ui-setup-guide.png" alt="Built-in One-Time Setup Guide window" width="480">
</p>

### 4. Open `NSO-GC-Bridge.exe`
The app opens and automatically starts looking for your controller. Once plugged in, the badge in the top right turns green (**`● Connected`**) and you can test every stick, trigger, and button live right on screen!

<p align="center">
  <img src="assets/screenshots/ui-active.png" alt="Live visual controller input monitor showing sticks, analog triggers, and buttons" width="640">
</p>

### 5. Launch your game or emulator
**Keep the app open while you play**, and start it **before** opening Dolphin, Steam, or your game.
- **Close other controller apps** (like Steam Input for Switch controllers) if they grab the controller first.
- **In Dolphin:** go to *Controllers → GameCube Port 1 → Standard Controller → Configure*, then pick **`XInput/0/Gamepad`** from the Device dropdown.

---

## What Each Control in the App Does

| Control | What it does |
|---|---|
| **Start Bridge / Stop Bridge** | Turns the controller connection on or off |
| **Test Rumble** | Sends a quick buzz so you can verify vibration works |
| **Scan Devices** | Lists detected USB/HID devices in the log (handy if it isn't connecting) |
| **Setup Guide** | Opens the quick one-time driver checklist with direct links |
| **Player LED (1–4)** | Chooses which player light glows on the controller |
| **Deadzone** | Adjusts stick center sensitivity (`0%–30%`; default `5%`) |
| **Rumble** | Turns game vibration on or off |
| **Minimal init** | Fallback mode for troubleshooting if your controller doesn't wake up normally |
| **Copy Log / Clear** | Copies diagnostic messages to share in a bug report |

---

## Button Mapping (GameCube → Xbox 360)

| GameCube | Xbox 360 (XInput) |
|---|---|
| **A / B / X / Y** | A / B / X / Y |
| **Z** | RB |
| **L / R (analog)** | LT / RT *(full digital click snaps to `255`)* |
| **ZL** | LB |
| **Start** | Start |
| **Home** | Guide |
| **Capture** | Back |
| **C button** | R3 |
| **D-Pad & Both Sticks** | D-Pad & Both Sticks |

---

## Troubleshooting

| Problem | What to try |
|---|---|
| **"Could not create the virtual Xbox 360 controller"** | Install **ViGEmBus** (Step 2) and restart Windows. |
| **"Access denied" or can't open vendor interface** | Make sure **WinUSB** is installed on **Interface 1** only in Zadig (Step 3), close Steam/other controller apps, then unplug and replug. |
| **Connected, but no buttons react** | Check the **Activity Log** or click **Scan Devices**. Try toggling **Minimal init**, or unplug and replug the cable (make sure it's a data cable, not charge-only). |
| **Game detects two controllers at once** | Hide the raw physical controller using **[HidHide](https://github.com/nefarius/HidHide)** so games only see the virtual Xbox 360 pad. |
| **Antivirus / SmartScreen warning** | Normal for unsigned PyInstaller executables. You can inspect the code and build the `.exe` yourself below, or run `nso_gc_gui.py` directly with Python. |

---

## For Tinkerers & Developers

<details>
<summary>Command-line mode, flags, building from source, and tests</summary>

### Run from source
```text
pip install -r requirements.txt
python nso_gc_gui.py
```

### Command-line mode
Pass `--cli` to run without the desktop window (for example `python nso_gc_bridge.py --cli --dump`):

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

To remap buttons, edit `BUTTON_MAP` near the top of `nso_gc_bridge.py`.

### Build `NSO-GC-Bridge.exe` yourself
Run `build_exe.bat` on Windows (Python 3.9+), or push a version tag (like `v1.1.1`) to trigger the GitHub Actions release workflow (`.github/workflows/release.yml`).

### Run unit tests
```text
python -m unittest discover -s tests -v
```

### How it works
Setup commands go to the vendor interface's bulk endpoints (`pyusb` / `libusb`), input reports (report id `0x0A`, or unified `0x05`) are read from the HID interface (`hidapi`), converted, and sent to a ViGEm virtual Xbox 360 pad (`vgamepad`). The GameCube controller's on/off ERM rumble motor is driven with HID output reports (report id `3`), pulsed using error diffusion so different strengths feel distinct.

</details>

---

## Credits

Protocol knowledge from the community: Linux kernel `hid-nintendo` Switch 2 patches (Vicki Pfau), [NSO-GameCube-Controller-Pairing-App](https://github.com/RyanCopley/NSO-GameCube-Controller-Pairing-App) (RyanCopley, BLE notes), [BlueRetro](https://github.com/darthcloud/BlueRetro), and [ndeadly/switch2_controller_research](https://github.com/ndeadly/switch2_controller_research).  
Built with [vgamepad](https://github.com/yannbouteiller/vgamepad), ViGEmBus, hidapi, and PyUSB.

Project by **Nickey Diorio** — [nickeydiorio.com](https://nickeydiorio.com)
