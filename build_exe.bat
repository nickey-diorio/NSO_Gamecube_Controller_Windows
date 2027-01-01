@echo off
setlocal
REM Builds dist\NSO-GC-Bridge.exe (GUI app with GameCube icon)

where python >nul 2>nul
if errorlevel 1 (
  echo Error: Python 3.9+ was not found on PATH.
  pause
  exit /b 1
)

python -m pip install -r requirements.txt pyinstaller
if errorlevel 1 (
  echo Error: Failed to install dependencies.
  pause
  exit /b 1
)

python -m PyInstaller --noconfirm --onefile --windowed --name NSO-GC-Bridge ^
  --icon "assets\app.ico" --add-data "assets\app.ico;assets" ^
  --collect-all vgamepad --collect-all libusb_package ^
  --hidden-import hid --hidden-import usb.backend.libusb1 --hidden-import nso_gc_gui ^
  nso_gc_bridge.py
if errorlevel 1 (
  echo Error: PyInstaller build failed.
  pause
  exit /b 1
)

echo.
echo Done. Your program is: dist\NSO-GC-Bridge.exe
pause
