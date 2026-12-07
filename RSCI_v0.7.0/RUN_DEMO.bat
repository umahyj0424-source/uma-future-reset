@echo off
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
  python tools\deck_engine.py examples\middle_alternative.json -o examples\middle_alternative_result.json
) else (
  py -3 tools\deck_engine.py examples\middle_alternative.json -o examples\middle_alternative_result.json
)
pause
