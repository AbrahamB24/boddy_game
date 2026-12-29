@echo off
rem Oktopus: alle Animationen rendern. Fertige Bilder werden uebersprungen.
cd /d "%~dp0..\.."
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set OUT=%CD%\docs\renders\monsters\octopus\anim
if not exist "%OUT%" mkdir "%OUT%"
echo Battle-Ansichten ...
%BL% --background --factory-startup --python tool\blender\octopus_anim.py -- "%OUT%" 1,2,3 resume > "%OUT%\night_battle.log" 2>&1
echo Karte ...
%BL% --background --factory-startup --python tool\blender\octopus_anim.py -- "%OUT%" 1,2,3 map resume > "%OUT%\night_map.log" 2>&1
echo Fertig.
