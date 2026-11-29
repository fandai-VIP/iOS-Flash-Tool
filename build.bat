@echo off
chcp 65001 >nul
echo Building iOS Flash Tool...

python -m pip install --upgrade pip
python -m pip install -r requirements.txt

pyinstaller --noconfirm --clean --onefile --windowed ^
  --name "IOSFlashTool" ^
  --add-data "docs;docs" ^
  src\main.py

if errorlevel 1 (
  echo BUILD_FAILED
  exit /b 1
)

if exist bin (
  xcopy /E /I /Y bin dist\bin >nul
)

echo BUILD_OK: dist\IOSFlashTool.exe
