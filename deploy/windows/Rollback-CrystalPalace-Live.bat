@echo off
title Crystal Palace - undo the newest deploy on the LIVE server
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Rollback-CrystalPalace.ps1" -Where Live %*
echo.
pause
