@echo off
rem Creates a Windows task that runs the ATM 200 watchdog every 5 minutes, 09:32 to 15:32, Monday to Friday
rem (computer clock, so keep it on India time). It places nothing: when a trade is held and no check has
rem finished for more than 10 minutes, it sends a Telegram alert and writes an AI request card to the Relay
rem inbox (ATM200_AI_INBOX, default D:\Github\Relay\duet-inbox\openalgo), once a day.
rem Run once; run again to replace the task.
rem To remove it:  schtasks /delete /tn "OpenAlgo ATM200 watchdog" /f
rem To run it now: schtasks /run /tn "OpenAlgo ATM200 watchdog"
schtasks /create /tn "OpenAlgo ATM200 watchdog" /tr "\"%~dp0sandbox_bot_atm200.cmd\" watchdog" /sc weekly /d MON,TUE,WED,THU,FRI /st 09:32 /ri 5 /du 06:01 /f
if errorlevel 1 (
  echo The task was not created. Open this file as Administrator or check the message above.
  exit /b 1
)
echo Created. It runs every 5 minutes from 09:32 to 15:32 on weekdays and writes to log\sandbox_bot_atm200.log.
echo The computer must be on, and you must be signed in, at that time.
