@echo off
title Crystal Palace - undo the newest deploy on the staging server
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Rollback-CrystalPalace.ps1" -Where Staging %*
echo.
pause
