# usage: powershell -File tool/blender/otter_cmp.ps1 <render dir>   -> <dir>/cmp.png (sheet on top, renders below)
param([string]$d)
Add-Type -AssemblyName System.Drawing
$root=Split-Path (Split-Path $PSScriptRoot)
$views='front','q','side','back'; $w=336
$ref=[System.Drawing.Image]::FromFile((Join-Path $root 'docs\reference\otter_sheet.jpg'))
$bmp=New-Object System.Drawing.Bitmap 1344,(756 + $w*3)
$g=[System.Drawing.Graphics]::FromImage($bmp); $g.Clear([System.Drawing.Color]::FromArgb(40,40,44))
$g.DrawImage($ref,0,0,1344,756)
for($s=0;$s -lt 3;$s++){for($v=0;$v -lt 4;$v++){$im=[System.Drawing.Image]::FromFile("$d\otter_s$($s)_$($views[$v]).png");$g.DrawImage($im,$v*$w,756+$s*$w,$w,$w);$im.Dispose()}}
$bmp.Save("$d\cmp.png"); $g.Dispose(); $bmp.Dispose()
