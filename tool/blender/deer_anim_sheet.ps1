# usage: powershell -File tool/blender/deer_anim_sheet.ps1 <dir> <prefix> [cols]
# tiles every <prefix>_*.png of a --still run into <dir>\<prefix>_sheet.png with the pose name written on each tile.
param($d, $prefix, $cols = 4)
Add-Type -AssemblyName System.Drawing
$files = Get-ChildItem -Path $d -Filter ($prefix + '_*.png') | Where-Object { $_.Name -notlike '*_sheet.png' } | Sort-Object Name
$tw = 420; $th = 336
$rows = [Math]::Ceiling($files.Count / $cols)
$bmp = New-Object System.Drawing.Bitmap ($tw * $cols), ($th * $rows)
$g = [System.Drawing.Graphics]::FromImage($bmp); $g.Clear([System.Drawing.Color]::FromArgb(48, 48, 54)); $g.InterpolationMode = 'HighQualityBicubic'
$font = New-Object System.Drawing.Font 'Consolas', 13
$i = 0
foreach ($f in $files) {
  $im = [System.Drawing.Image]::FromFile($f.FullName)
  $x = ($i % $cols) * $tw; $y = [Math]::Floor($i / $cols) * $th
  $g.DrawImage($im, $x, $y, $tw, $th)
  $g.DrawString(($f.BaseName -replace ($prefix + '_'), ''), $font, [System.Drawing.Brushes]::White, $x + 6, $y + 4)
  $im.Dispose(); $i++
}
$bmp.Save((Join-Path $d ($prefix + '_sheet.png')), [System.Drawing.Imaging.ImageFormat]::Png)
