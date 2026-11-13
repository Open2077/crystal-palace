@echo off
title Crystal Palace - deploy to the staging server, then LIVE
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Deploy-CrystalPalace.ps1" -Where Both %*
echo.
pause
