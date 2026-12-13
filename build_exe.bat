@echo off
chcp 65001 >nul
cd /d %~dp0
python -m pip install --upgrade pyinstaller
python -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --name FocusWord ^
  --add-data "data/words.json;data" ^
  main.py
echo.
echo 生成结果: dist\FocusWord.exe
pause
