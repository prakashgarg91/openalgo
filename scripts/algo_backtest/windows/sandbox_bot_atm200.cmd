@echo off
rem Runs the Sandbox executor of the frozen ATM 200-wide rule: "entry" at 10:16, "check" every 5 minutes.
rem It refuses to place anything unless OpenAlgo is in Analyze mode. Usage: sandbox_bot_atm200.cmd entry|check [--auto-unwind]
rem 30 Nov 2026: the entry command always adds --auto-unwind (set below) so a lone hedge is sold at once when the sold call does not fill.
cd /d "%~dp0..\..\.."
if not exist log mkdir log
set SSLKEYLOGFILE=
set EXTRA=%2
if /i "%1"=="entry" set EXTRA=--auto-unwind
echo ==== %date% %time% %1 >> log\sandbox_bot_atm200.log
uv run python scripts\algo_backtest\sandbox_bot_atm200.py %1 %EXTRA% >> log\sandbox_bot_atm200.log 2>&1
