@echo off
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
  python tools\test_deck.py
) else (
  py -3 tools\test_deck.py
)
pause
