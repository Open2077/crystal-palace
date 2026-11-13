@echo off
title Crystal Palace - deploy to the staging server
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Deploy-CrystalPalace.ps1" -Where Staging %*
echo.
pause
