@echo off
cd /d D:\Mimo-workspace\FT1-MONITOR
set PYTHONPATH=D:\Mimo-workspace\FT1-MONITOR
python backend\run.py --host 127.0.0.1 --port 18080
