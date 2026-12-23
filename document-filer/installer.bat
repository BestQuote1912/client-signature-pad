@echo off
setlocal
title BestQuote Document Filer - install
set "DEST=%USERPROFILE%\BestQuote-Document-Filer"
echo.
echo  Installing the BestQuote Document Filer. This takes a minute or two.
echo.

set "PY="
py -3 --version >nul 2>nul && set "PY=py -3"
if not defined PY python --version >nul 2>nul && set "PY=python"
if defined PY goto havepython
echo  Python isn't on this PC yet, so Windows is fetching it first...
winget install -e --id Python.Python.3.13 --scope user --silent --accept-package-agreements --accept-source-agreements
set PY="%LocalAppData%\Programs\Python\Python313\python.exe"
%PY% --version >nul 2>nul
if errorlevel 1 goto nopython
:havepython

if not exist "%DEST%\data" mkdir "%DEST%\data"
rem Ask a copy that's already running to close, so it can be updated.
type nul > "%DEST%\data\stop.flag"
%PY% -c "import sys,pathlib,time; t=open(sys.argv[1],encoding='utf-8').read().split('\n#=FILE ')[1:]; [pathlib.Path(sys.argv[2],p.split('\n',1)[0].strip()).write_text(p.split('\n',1)[1],encoding='utf-8') for p in t]; time.sleep(2)" "%~f0" "%DEST%"
if errorlevel 1 goto failed
del "%DEST%\data\stop.flag" >nul 2>nul

if not exist "%DEST%\.venv\Scripts\python.exe" %PY% -m venv "%DEST%\.venv"
if errorlevel 1 goto failed
echo  Adding the document readers...
"%DEST%\.venv\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check -r "%DEST%\requirements.txt"
if errorlevel 1 goto failed
"%DEST%\.venv\Scripts\python.exe" "%DEST%\app.py" --setup
if errorlevel 1 goto failed

start "" "%DEST%\.venv\Scripts\pythonw.exe" "%DEST%\app.py"
echo.
echo  Done. The app is opening now, and there's an icon on your desktop.
echo.
if not defined FILER_NO_PAUSE pause
exit /b 0

:nopython
echo.
echo  Python couldn't be installed automatically. Install it from
echo  https://www.python.org/downloads/ and then run this file again.
if not defined FILER_NO_PAUSE pause
exit /b 1

:failed
echo.
echo  Something went wrong. Take a photo of this window and send it to Claude.
if not defined FILER_NO_PAUSE pause
exit /b 1

