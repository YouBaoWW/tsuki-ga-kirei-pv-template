@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONUTF8=1
set PY=
where py >nul 2>nul && py -3 -c "import sys;sys.exit(sys.version_info<(3,9))" >nul 2>nul && set PY=py -3
if not defined PY where python >nul 2>nul && python -c "import sys;sys.exit(sys.version_info<(3,9))" >nul 2>nul && set PY=python
if not defined PY (start "" "engine\need_python.html" & echo Python 3.9+ not found. See the page that just opened. & pause & exit /b 1)
if not exist ".venv\ready.txt" %PY% tools\setup_env.py || (pause & exit /b 1)
".venv\Scripts\python.exe" -X utf8 moban.py render
pause
