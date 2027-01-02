@echo off
setlocal
REM Builds dist\NSO-GC-Bridge.exe (requires Windows Python 3.10+, tested on 3.12)

where python >nul 2>nul
if errorlevel 1 (
  echo Error: Python 3.10+ was not found on PATH.
  pause
  exit /b 1
)

set VGAMEPAD_SKIP_VIGEMBUS_INSTALL=true
python -m pip install --require-hashes --no-deps -r requirements-lock.txt
if errorlevel 1 (
  echo Error: Failed to install locked dependencies.
  pause
  exit /b 1
)

python -m PyInstaller --noconfirm --onefile --windowed --name NSO-GC-Bridge ^
  --icon "assets\app.ico" --add-data "assets\app.ico;assets" ^
  --collect-all vgamepad --collect-all libusb_package ^
  --hidden-import hid --hidden-import usb.backend.libusb1 --hidden-import nso_gc_gui --hidden-import driver_setup --hidden-import tray_icon ^
  nso_gc_bridge.py
if errorlevel 1 (
  echo Error: PyInstaller build failed.
  pause
  exit /b 1
)

echo.
echo Done. Your program is: dist\NSO-GC-Bridge.exe
pause
