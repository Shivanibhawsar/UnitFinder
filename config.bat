@echo off

rem Create the "logs" directory if it doesn't exist
if not exist logs mkdir logs

for /f "usebackq tokens=*" %%a in (`powershell Get-Date -Format "yyyy-MM-dd_HH-mm-ss"`) do set timestamp=%%a
set MAX_REQUEST_QUEUE_SIZE=100
set LOGFILE=logs\waitress_logs_%timestamp%.txt

(
    echo Starting Waitress Server at %timestamp%
    call ".venv\Scripts\activate.bat" & waitress-serve --listen=0.0.0.0:9000 --threads=100 app:app.server
) > %LOGFILE% 2>&1

echo Waitress Server has stopped. Logs saved to %LOGFILE%
