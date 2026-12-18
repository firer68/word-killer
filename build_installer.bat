@echo off
chcp 65001 >nul
cd /d %~dp0

if not exist "dist\FocusWord\FocusWord.exe" (
    echo 未找到 dist\FocusWord\FocusWord.exe，请先运行 build_exe.bat
    pause
    exit /b 1
)

set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" (
    echo 未找到 Inno Setup，请先安装：winget install JRSoftware.InnoSetup
    pause
    exit /b 1
)

"%ISCC%" "installer\FocusWord.iss"
echo.
echo 安装包生成在 dist\ 目录
pause
