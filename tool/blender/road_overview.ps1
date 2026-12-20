# Builds docs/renders/mockups/roads/uebersicht.png from road_01..10.png (2 columns x 5 rows, numbered).
#   powershell -File tool/blender/road_overview.ps1
param([double]$Factor = 0.5)
$names = 'Rundkiesel (heute)','Bruchsteinplatten','Ziegel Fischgraet','Erdweg mit Spurrillen','Kies mit Holzrand','Granit-Wuerfel','Trittsteine im Gras','Prachtstrasse','Verwildert','Schachbrett-Platten'
Add-Type -AssemblyName System.Drawing
$dir = Join-Path (Split-Path (Split-Path $PSScriptRoot)) "docs\renders\mockups\roads"
$src = New-Object System.Drawing.Rectangle 0, 160, 1560, 760
$cw = [int]($src.Width * $Factor); $ch = [int]($src.Height * $Factor) + 10
$bmp = New-Object System.Drawing.Bitmap ($cw * 2), ($ch * 5)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.Clear([System.Drawing.Color]::FromArgb(40, 44, 40))
$g.InterpolationMode = 'HighQualityBicubic'
$f = New-Object System.Drawing.Font('Segoe UI', [single]22, [System.Drawing.FontStyle]::Bold)
for ($i = 0; $i -lt 10; $i++) {
    $img = [System.Drawing.Image]::FromFile(("$dir\road_{0:00}.png" -f ($i + 1)))
    $x = ($i % 2) * $cw; $y = [math]::Floor($i / 2) * $ch
    $dst = New-Object System.Drawing.Rectangle $x, $y, ($cw), ($ch - 10)
    $sr = New-Object System.Drawing.Rectangle 0, 160, ([math]::Min(1560, $img.Width)), 760
    $g.DrawImage($img, $dst, $sr.X, $sr.Y, $sr.Width, $sr.Height, [System.Drawing.GraphicsUnit]::Pixel)
    $g.DrawString(("{0}  {1}" -f ($i + 1), $names[$i]), $f, [System.Drawing.Brushes]::White, [single]($x + 12), [single]($y + 8))
    $img.Dispose()
}
$bmp.Save("$dir\uebersicht.png", [System.Drawing.Imaging.ImageFormat]::Png)
