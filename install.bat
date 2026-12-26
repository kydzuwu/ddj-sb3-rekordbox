@echo off
rem Installs the DDJ-SB3 mapping and jog bridge for rekordbox (asks for administrator rights)
powershell -NoProfile -ExecutionPolicy Bypass -Command "Start-Process powershell -Verb RunAs -ArgumentList '-NoProfile -ExecutionPolicy Bypass -File \"%~dp0install.ps1\"'"
