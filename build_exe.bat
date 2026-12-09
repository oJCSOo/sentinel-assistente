@echo off
cd /d "%~dp0"
echo [1/3] Instalando dependencias...
py -3 -m pip install -r requirements.txt pyinstaller
if errorlevel 1 goto erro
echo.
echo [2/3] Gerando icone...
py -3 sentinel.py --gerar-icone
if errorlevel 1 goto erro
echo.
echo [3/3] Gerando o executavel (demora alguns minutos)...
py -3 -m PyInstaller --noconsole --noconfirm --name Sentinel --icon sentinel.ico --hidden-import pystray._win32 --hidden-import mss.windows --collect-all ddgs --collect-all webview --add-data "sentinel_app\ui\web;sentinel_app\ui\web" --add-data "security\identidade.json;security" --add-data "security\dono.json;security" --collect-submodules sentinel_app sentinel.py
if errorlevel 1 goto erro
echo.
echo Pronto! O programa esta em: dist\Sentinel\Sentinel.exe
pause
exit /b
:erro
echo.
echo ======== DEU ERRO ========
echo Tire um print desta janela e guarde a mensagem de erro.
pause
