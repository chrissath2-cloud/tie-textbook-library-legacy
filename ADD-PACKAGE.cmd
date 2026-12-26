@echo off
rem Drag an update package (ZIP) onto this file. It is checked, and copied only when everything is right.
rem The first time only: drag the folder of the new, empty repository onto it.
setlocal
title ADD-PACKAGE
cd /d "%~dp0"
set "WHAT=%~1"
if not defined WHAT set /p "WHAT=Drag the package (ZIP) into this window and press Enter: "
if not defined WHAT goto :end
set "WHAT=%WHAT:"=%"
set "PY="
call :try py -3
call :try python
call :try python3
if defined PY goto :check
echo NOTHING WAS COPIED.
echo This check needs Python 3.9 or newer. Install it from python.org and try again.
goto :end

:check
%PY% tools\preupload.py open "%WHAT%"

:end
echo.
pause
exit /b

:try
if defined PY exit /b
%* -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>nul
if errorlevel 1 exit /b
set "PY=%*"
exit /b
