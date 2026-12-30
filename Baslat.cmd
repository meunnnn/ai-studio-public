@echo off
setlocal
cd /d "%~dp0"
set "CHECK=import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)"
for %%P in ("py -3" "python" "python3") do (
 %%~P -c "%CHECK%" >nul 2>nul && (
  %%~P studio.py --open
  if errorlevel 1 pause
  exit /b
 )
)
echo Python 3.11 veya uzeri bulunamadi.
echo https://www.python.org/downloads/ adresinden kurup bu dosyayi yeniden ac.
pause
exit /b 1
