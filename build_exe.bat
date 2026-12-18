@echo off
chcp 65001 >nul
cd /d %~dp0
python -m pip install --upgrade pyinstaller
python -m PyInstaller --noconfirm --clean --onedir --windowed ^
  --name FocusWord ^
  --icon "assets/app.ico" ^
  --collect-data cv2 ^
  --add-data "data/words.json;data" ^
  --add-data "assets;assets" ^
  main.py
echo.
echo 生成结果: dist\FocusWord\FocusWord.exe（整个 FocusWord 文件夹一起分发）
pause
