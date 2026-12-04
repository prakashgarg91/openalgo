@echo off
rem End of the trading day: if every part of today's run is in place, save the bid-ask files to the data
rem repository and switch the computer off after 5 minutes (cancel with: shutdown /a). Otherwise leave it on.
rem Skip the switch-off for ONE day: put that day's date, as YYYY-MM-DD, in D:\tmp\no_shutdown_today.flag.
cd /d "%~dp0..\..\.."
set SSLKEYLOGFILE=
set DATAREPO=D:\Github\openalgo-data
for /f %%d in ('powershell -NoProfile -Command "Get-Date -Format yyyy-MM-dd"') do set TODAY=%%d
echo ==== finish_day %TODAY% %time% >> log\finish_day.log
uv run python scripts\algo_backtest\day_complete.py %DATAREPO% %TODAY% %1 >> log\finish_day.log 2>&1
if errorlevel 1 (
  echo Day not complete: computer left on. >> log\finish_day.log
  exit /b 1
)
rem The ledger board of every forward ledger, saved with the day (read only).
uv run python -m scripts.algo_backtest.ledger_board --write >> log\finish_day.log 2>&1
if not exist %DATAREPO%\research\ledger_board mkdir %DATAREPO%\research\ledger_board
copy /y docs\algos\ledger-board.md %DATAREPO%\research\ledger_board\%TODAY%.md >> log\finish_day.log 2>&1
git -C %DATAREPO% add bidask recorder news context research\ledger_board >> log\finish_day.log 2>&1
git -C %DATAREPO% commit -m "data: bid-ask snapshots %TODAY%" >> log\finish_day.log 2>&1
git -C %DATAREPO% pull --rebase >> log\finish_day.log 2>&1
git -C %DATAREPO% push >> log\finish_day.log 2>&1
if errorlevel 1 (
  echo Data push failed: computer left on. >> log\finish_day.log
  exit /b 2
)
set FLAGDAY=
if exist "D:\tmp\no_shutdown_today.flag" set /p FLAGDAY=<"D:\tmp\no_shutdown_today.flag"
if "%FLAGDAY%"=="%TODAY%" (
  echo Day complete; switch-off skipped by the one-day flag. >> log\finish_day.log
  exit /b 0
)
echo Shutting down in 300 seconds. >> log\finish_day.log
shutdown /s /t 300 /c "OpenAlgo day complete. Cancel with: shutdown /a"
