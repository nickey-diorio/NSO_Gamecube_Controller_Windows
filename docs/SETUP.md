# Setup Guide (Windows 10 / 11)

This guide walks through setting up the NSO GameCube Controller Bridge from start to finish. It takes about 10 minutes the first time. After that, you just double-click the app and play.

## What you need

- Windows 10 or 11 (64-bit)
- Nintendo Switch Online (Switch 2) GameCube controller
- A **USB-C data cable** (some cheap charging cables do not carry data)
- About 10 minutes for the one-time driver setup

## Easiest path: download the exe (no Python needed)

Note: right now the `v1.1.1` GitHub release does not have the exe attached yet while the release workflow is being fixed. Until that is updated, you can grab `NSO-GC-Bridge.exe` from the [v1.1.0 release](https://github.com/nickey-diorio/NSO_Gamecube_Controller_Windows/releases/tag/v1.1.0) or run the Python source below.

## Step-by-step setup

### 1. Install ViGEmBus (one time)
ViGEmBus lets Windows create a virtual Xbox 360 controller. It is a retired project, so stick to the official download.

1. Download `ViGEmBus_Setup_x64.msi` from [nefarius/ViGEmBus releases](https://github.com/nefarius/ViGEmBus/releases).
2. Run the installer and finish the wizard.
3. Reboot Windows if it asks.

*(Screenshot to add later: `assets/screenshots/setup-vigembus-done.png`)*

### 2. Plug in the controller
Connect the NSO GameCube controller to your PC using a USB-C data cable.

### 3. Install WinUSB on Interface 1 using Zadig (one time)
The controller does not send input over USB until it gets a short wake-up sequence on its vendor interface (Interface 1).

1. Download and open [Zadig](https://zadig.akeo.ie).
2. Click **Options > List All Devices**.
3. Open the dropdown and select the entry for your controller that says **Interface 1** (`VID 057E`, `PID 2073`).
   **Do not replace Interface 0.** Interface 0 is the normal HID interface where button and stick data comes from.
4. Make sure the driver box on the right says **WinUSB**.
5. Click **Install Driver** (or **Replace Driver**).
6. Unplug the controller and plug it back in.

*(Screenshot to add later: `assets/screenshots/setup-zadig-interface1.png`)*

### 4. Run `NSO-GC-Bridge.exe`
1. Put `NSO-GC-Bridge.exe` in a folder you can find again (like `Desktop` or `Games`).
2. Double-click it. If Windows SmartScreen says "Windows protected your PC", click **More info > Run anyway**. (That happens because the exe is unsigned.)
3. The app opens and looks for your controller automatically. Wait until the top-right status badge says **Connected**.

![Main app window](../assets/screenshots/ui-main.png)

4. Press a few buttons, pull L and R, and move both sticks to confirm the live monitor reacts.

![Live input monitor reacting to button and stick input](../assets/screenshots/ui-active.png)

Leave the app open while you play, and open it **before** starting your game or emulator.

### 5. Set up Dolphin or Steam
- Close other controller tools (like Steam Input for Switch controllers) if they grab the pad first.
- In Dolphin: open **Controllers > GameCube Port 1 > Standard Controller > Configure**, and pick `XInput/0/Gamepad` under Device.

*(Screenshot to add later: `assets/screenshots/setup-dolphin-xinput.png`)*

## Check that Windows sees it (`joy.cpl`)

1. Press `Win + R`, type `joy.cpl`, and press Enter.
2. You should see **Controller (XBOX 360 For Windows)** listed.
3. Click **Properties** and test the axes and buttons there.

## Troubleshooting

- **"Could not create the virtual Xbox 360 controller":** ViGEmBus is missing or needs a reboot. Re-run step 1.
- **"Access denied" or could not open vendor interface:** WinUSB is not on **Interface 1**, or another program (like Steam) already opened it. Redo step 3, close Steam/other tools, and replug.
- **Connected, but no input moves:** Click **Scan Devices** in the app, try toggling **Minimal init**, or swap to a known USB-C data cable.
- **Game sees two controllers at once:** Hide the physical controller with [HidHide](https://github.com/nefarius/HidHide) so games only see the virtual Xbox 360 pad.
- **Charge-only cable:** Some USB-C cables only carry power. If the controller does not show up in Zadig or Scan Devices, try another cable.
- **Steam Input grabs it:** Disable Switch controller support in Steam controller settings while using this bridge.
- **Stops working after sleep or replug:** Click **Stop Bridge**, unplug and replug the controller, then click **Start Bridge**.

## How to undo everything

The app itself is portable and does not install anything on your PC. Just delete `NSO-GC-Bridge.exe` when you are done with it.

To undo the drivers:
1. Open **Device Manager**, find the controller's **Interface 1** entry under **Universal Serial Bus devices**, right-click it, choose **Uninstall device**, and check **Attempt to remove the driver** if shown. (Or switch it back in Zadig.)
2. Open **Settings > Apps > Installed apps** and uninstall **ViGEmBus** if you no longer use it for other controller tools.

## Verify a download

After downloading `NSO-GC-Bridge.exe` and `NSO-GC-Bridge.exe.sha256` from the same release, run this in PowerShell:

```powershell
Get-FileHash .\NSO-GC-Bridge.exe -Algorithm SHA256
Get-Content .\NSO-GC-Bridge.exe.sha256
```

The two hashes should match exactly.

Once releases are built with GitHub build provenance attestation, you can also verify with the GitHub CLI:

```powershell
gh attestation verify .\NSO-GC-Bridge.exe --repo nickey-diorio/NSO_Gamecube_Controller_Windows
```

## Run from source (optional)

Requires Python 3.10 or newer (tested on Python 3.12 on Windows):

```text
python -m pip install --require-hashes --no-deps -r requirements-lock.txt
python nso_gc_gui.py
```

For command-line mode, run `python nso_gc_bridge.py --cli` (useful flags: `--list-devices`, `--dump`, `--player 1-4`, `--deadzone 0.05`, `--no-rumble`, `--test-rumble`, `--minimal-init`, `--hid-index N`).

## FAQ

- **Does Bluetooth work?** No, wired USB-C only.
- **Does it work on Mac or Linux?** Not right now. It uses Windows-only ViGEmBus.
- **Does this work with Nintendo Switch games?** No, this is only for using the controller on Windows PCs.
- **Is it safe?** The code is MIT-licensed and open source. Check the SHA-256 checksum, verify the GitHub attestation once enabled, or run the Python files directly / build the exe with `build_exe.bat`.
