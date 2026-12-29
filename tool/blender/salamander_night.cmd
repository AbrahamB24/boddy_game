@echo off
rem Salamander: alle Animationen rendern (Kampf, dann Karte). Fertige Bilder werden uebersprungen (resume).
cd /d "%~dp0..\.."
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
if not exist %BL% set BL="C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
set OUT=%CD%\docs\renders\monsters\salamander\anim
if not exist "%OUT%" mkdir "%OUT%"
echo Battle-Ansichten ...
%BL% --background --python tool\blender\salamander_anim.py -- "%OUT%" 1,2,3 resume > "%OUT%\night_battle.log" 2>&1
echo Karte ...
%BL% --background --python tool\blender\salamander_anim.py -- "%OUT%" 1,2,3 map resume > "%OUT%\night_map.log" 2>&1
echo Fertig.
