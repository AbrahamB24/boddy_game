@echo off
rem Korallenschildkroete: alle Animationen rendern. Fertige Bilder werden uebersprungen.
cd /d "%~dp0..\.."
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set OUT=%CD%\docs\renders\monsters\coralturtle\anim
if not exist "%OUT%" mkdir "%OUT%"
echo Kampfansichten ...
%BL% --background --python tool\blender\coralturtle_anim.py -- "%OUT%" 1,2,3 resume > "%OUT%\night_battle.log" 2>&1
echo Karte ...
%BL% --background --python tool\blender\coralturtle_anim.py -- "%OUT%" 1,2,3 map resume > "%OUT%\night_map.log" 2>&1
echo Fertig.
