@echo off
title Crystal Palace - deploy to the LIVE server
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Deploy-CrystalPalace.ps1" -Where Live %*
echo.
pause
