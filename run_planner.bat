@echo off
cd /d "%~dp0"
py daily_planner.py
if errorlevel 1 pause
