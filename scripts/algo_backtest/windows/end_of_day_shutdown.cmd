@echo off
rem Weekday 16:00 end of day (owner's choice, 21 Nov 2026): capture the day's option candles, save the
rem day to the data repository, then switch the computer off about 3 minutes later whatever the result.
rem Replaces the separate 16:00 capture task, so the capture always finishes before the shutdown.
rem Cancel a pending shutdown with: shutdown /a
rem Skip the switch-off for ONE day (owner, 3 Dec 2026): put that day's date, as YYYY-MM-DD, in D:\tmp\no_shutdown_today.flag.
cd /d "%~dp0..\..\.."
if not exist log mkdir log
echo ==== %date% %time% end of day with shutdown >> log\finish_day.log
call "%~dp0capture_option_candles.cmd"
call "%~dp0finish_day.cmd"
for /f %%d in ('powershell -NoProfile -Command "Get-Date -Format yyyy-MM-dd"') do set TODAY=%%d
set FLAGDAY=
if exist "D:\tmp\no_shutdown_today.flag" set /p FLAGDAY=<"D:\tmp\no_shutdown_today.flag"
if "%FLAGDAY%"=="%TODAY%" (
  echo ==== %date% %time% shutdown skipped by the one-day flag >> log\finish_day.log
  exit /b 0
)
shutdown /a >nul 2>&1
shutdown /s /t 180 /c "OpenAlgo: end of day, switching off in 3 minutes. Cancel with: shutdown /a"
