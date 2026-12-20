@echo off
cd /d "%~dp0"
py -3 -m PyInstaller --clean --noconfirm --onefile --windowed --name StudentExpenses-Lite --add-data "app\icons;icons" app\main.py
if errorlevel 1 pause
