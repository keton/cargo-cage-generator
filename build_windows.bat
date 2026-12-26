@echo off
setlocal
cd /d "%~dp0"
if not defined PYTHON set "PYTHON=python"

if not exist ".venv\Scripts\python.exe" "%PYTHON%" -m venv .venv
if errorlevel 1 exit /b 1

".venv\Scripts\python.exe" -m pip install -r requirements.txt pyinstaller==6.22.3 || exit /b 1

".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onefile --windowed --name cargo-cage-gui --distpath dist --workpath build\windows --specpath build\windows --collect-all nanocct --collect-all build123d --collect-all lib3mf --collect-binaries nanocct.libs "%~dp0src\cargo_cage_gui.py" || exit /b 1
