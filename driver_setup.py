"""
driver_setup.py - One-click driver status checks and safe helpers for Windows.

Helps users install the two required signed drivers without hunting through
browsers or guessing whether the controller is detected:
  1. ViGEmBus (launches the official signed MSI bundled with vgamepad).
  2. WinUSB on Interface 1 (057E:2073, MI_01) using SHA-256 verified zadig-2.9.exe.
"""
import ctypes
import hashlib
import os
import re
import subprocess
import sys
import tempfile
import urllib.request

TARGET_VID_PID = "VID_057E&PID_2073"
ZADIG_URL = "https://github.com/pbatard/libwdi/releases/download/v1.5.1/zadig-2.9.exe"
ZADIG_SHA256 = "4ecaa95df3da3621486a043aef8b3050b8bafe7c901402871e816229ef82039b"
ZADIG_FILENAME = "zadig-2.9.exe"
VIGEM_NAME_TOKEN = "nefarius virtual gamepad emulation bus driver"


def _asset_root():
    return getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))


def is_vigembus_installed():
    """Return True if ViGEmBus appears in the Windows uninstall registry."""
    if os.name != "nt":
        return False
    import winreg

    roots = [
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
    ]
    for hive, subkey in roots:
        try:
            with winreg.OpenKey(hive, subkey) as key:
                count = winreg.QueryInfoKey(key)[0]
                for i in range(count):
                    try:
                        name = winreg.EnumKey(key, i)
                        with winreg.OpenKey(key, name) as item:
                            display, _ = winreg.QueryValueEx(item, "DisplayName")
                            if isinstance(display, str) and VIGEM_NAME_TOKEN in display.lower():
                                return True
                    except OSError:
                        continue
        except OSError:
            continue
    return False


def get_bundled_vigembus_msi():
    """Locate the official signed ViGEmBusSetup_x64.msi bundled with vgamepad.

    Uses importlib.util.find_spec so it never executes vgamepad/__init__.py
    on machines where ViGEmBus is not installed yet.
    """
    candidates = [
        os.path.join(_asset_root(), "vgamepad", "win", "vigem", "install", "x64", "ViGEmBusSetup_x64.msi"),
    ]
    try:
        import importlib.util
        spec = importlib.util.find_spec("vgamepad")
        if spec and spec.origin:
            candidates.insert(
                0,
                os.path.join(os.path.dirname(spec.origin), "win", "vigem", "install", "x64", "ViGEmBusSetup_x64.msi"),
            )
    except Exception:
        pass
    for path in candidates:
        if os.path.isfile(path):
            return path
    return None


def parse_pnputil_devices(text):
    """Parse `pnputil /enum-devices /connected` output for NSO GameCube USB interfaces.

    Returns dict with:
      - present: bool (any 057E:2073 device connected)
      - mi00_driver: str (driver name/inf for Interface 0, if found)
      - mi01_driver: str (driver name/inf for Interface 1, if found)
      - mi01_winusb_ready: bool (Interface 1 bound to WinUSB)
      - mi00_wrong_driver: bool (True if Interface 0 looks replaced with WinUSB)
    """
    present = False
    mi00_driver = ""
    mi00_class = ""
    mi01_driver = ""
    mi01_class = ""

    blocks = re.split(r"\r?\n\s*\r?\n", text or "")
    for block in blocks:
        if TARGET_VID_PID.lower() not in block.lower():
            continue
        present = True
        inst_m = re.search(r"Instance ID:\s*(.+)", block, re.IGNORECASE)
        drv_m = re.search(r"Driver Name:\s*(.+)", block, re.IGNORECASE)
        cls_m = re.search(r"Class Name:\s*(.+)", block, re.IGNORECASE)
        inst = inst_m.group(1).strip().lower() if inst_m else ""
        drv = drv_m.group(1).strip() if drv_m else ""
        cls = cls_m.group(1).strip() if cls_m else ""
        if "mi_00" in inst:
            mi00_driver = drv or cls
            mi00_class = cls
        elif "mi_01" in inst:
            mi01_driver = drv or cls
            mi01_class = cls

    mi01_low = mi01_driver.lower()
    mi00_low = mi00_driver.lower()
    # Zadig generates an oem*.inf whose Class Name is USBDevice (Universal Serial Bus devices)
    mi01_winusb = "winusb" in mi01_low or (
        mi01_low.startswith("oem") and mi01_class.lower() in ("usbdevice", "universal serial bus devices")
    )
    mi00_wrong = "winusb" in mi00_low or (
        mi00_low.startswith("oem") and mi00_class.lower() in ("usbdevice", "universal serial bus devices")
    )
    return {
        "present": present,
        "mi00_driver": mi00_driver,
        "mi01_driver": mi01_driver,
        "mi01_winusb_ready": mi01_winusb,
        "mi00_wrong_driver": mi00_wrong,
    }


def detect_controller_drivers():
    """Run read-only PnP enumeration to inspect 057E:2073 interfaces."""
    empty = {
        "present": False,
        "mi00_driver": "",
        "mi01_driver": "",
        "mi01_winusb_ready": False,
        "mi00_wrong_driver": False,
    }
    if os.name != "nt":
        return empty
    try:
        # Hide console flash when invoked from the windowed GUI exe
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        res = subprocess.run(
            ["pnputil", "/enum-devices", "/connected"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=6,
            creationflags=flags,
        )
        return parse_pnputil_devices(res.stdout)
    except Exception:
        return empty


def check_all_status():
    """Return full non-admin setup status snapshot for the UI."""
    usb = detect_controller_drivers()
    return {
        "vigembus": is_vigembus_installed(),
        "vigembus_msi": get_bundled_vigembus_msi() is not None,
        **usb,
    }


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().lower()


def verify_sha256(path, expected_hex):
    return os.path.isfile(path) and sha256_file(path) == expected_hex.lower()


def install_vigembus():
    """Launch the bundled signed ViGEmBusSetup_x64.msi via Windows installer."""
    msi = get_bundled_vigembus_msi()
    if not msi:
        raise FileNotFoundError("Bundled ViGEmBus MSI was not found. Use the manual download link below.")
    if os.name != "nt":
        raise RuntimeError("Driver installation is Windows-only.")
    subprocess.Popen(["msiexec", "/i", msi])
    return msi


def download_and_verify_zadig(target_dir=None):
    """Download official zadig-2.9.exe and verify its SHA-256 checksum.

    Reuses an already-downloaded copy in temp if its hash matches.
    Deletes the file and raises ValueError if the hash does not match.
    """
    folder = target_dir or os.path.join(tempfile.gettempdir(), "nso-gc-bridge")
    os.makedirs(folder, exist_ok=True)
    dest = os.path.join(folder, ZADIG_FILENAME)

    if verify_sha256(dest, ZADIG_SHA256):
        return dest

    req = urllib.request.Request(ZADIG_URL, headers={"User-Agent": "NSO-GC-Bridge"})
    tmp_path = dest + ".part"
    with urllib.request.urlopen(req, timeout=30) as resp, open(tmp_path, "wb") as out:
        while True:
            chunk = resp.read(65536)
            if not chunk:
                break
            out.write(chunk)

    actual = sha256_file(tmp_path)
    if actual != ZADIG_SHA256:
        try:
            os.remove(tmp_path)
        except OSError:
            pass
        raise ValueError(f"Checksum mismatch for {ZADIG_FILENAME}: got {actual}")

    os.replace(tmp_path, dest)
    return dest


def launch_zadig(exe_path):
    """Launch the verified Zadig executable with UAC elevation."""
    if os.name != "nt":
        raise RuntimeError("Zadig is Windows-only.")
    rc = ctypes.windll.shell32.ShellExecuteW(None, "runas", exe_path, None, None, 1)
    if rc <= 32:
        raise RuntimeError(f"Could not launch Zadig (code {rc}).")
