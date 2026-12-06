@echo off
cd /d "%~dp0.."
set "PYTHONPATH=%~dp0.."
python backend\run.py --host 127.0.0.1 --port 18080
