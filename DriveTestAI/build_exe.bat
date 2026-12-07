@echo off
REM Run this on Windows. It writes dist\DriveTestAI.exe
cd /d "%~dp0"
py -3 -m pip install --upgrade pyinstaller openpyxl python-pptx pandas pyxlsb pillow matplotlib numpy
py -3 -m PyInstaller --noconfirm --clean DriveTestAI.spec
echo.
echo EXE: %~dp0dist\DriveTestAI.exe
pause
