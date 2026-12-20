@echo off
cd /d "%~dp0"
rem Install once: py -3 -m pip install Pillow pyinstaller
rem Output: dist\StudentExpenses-Lite.exe
py -3 -m PyInstaller --clean --noconfirm --onefile --windowed --name StudentExpenses-Lite --add-data "app\icons;icons" app\main.py
if errorlevel 1 pause
