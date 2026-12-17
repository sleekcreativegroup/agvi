@echo off
rem Mo Antigravity voi giao dien tieng Viet (chay an, khong giu cua so nay)
cd /d "%~dp0"
where pythonw >nul 2>nul
if %errorlevel%==0 (
  start "" pythonw agvi.py chay
) else (
  start "" /min python agvi.py chay
)
