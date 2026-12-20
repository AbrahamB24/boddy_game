# Builds docs/renders/mockups/<id>/uebersicht.png from <id>_01..10.png (2 x 5, numbered,
# ONE common scale so footprints compare). Usage:
#   powershell -File tool/blender/make_overview.ps1 -Id large_house -Names "A","B",...
param([string]$Id, [string[]]$Names, [double]$Factor = 0.36)
if ($Names.Count -eq 1) { $Names = $Names[0] -split ',' }
Add-Type -AssemblyName System.Drawing
$dir = Join-Path (Split-Path (Split-Path $PSScriptRoot)) "docs\renders\mockups\$Id"
$cw = 420; $ch = 540
$bmp = New-Object System.Drawing.Bitmap ($cw * 5), ($ch * 2)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.Clear([System.Drawing.Color]::FromArgb(205, 226, 190))
$g.InterpolationMode = 'HighQualityBicubic'
$f = New-Object System.Drawing.Font('Segoe UI', [single]18, [System.Drawing.FontStyle]::Bold)
for ($i = 0; $i -lt 10; $i++) {
    $img = [System.Drawing.Image]::FromFile(("$dir\{0}_{1:00}.png" -f $Id, ($i + 1)))
    $x = ($i % 5) * $cw; $y = [math]::Floor($i / 5) * $ch
    $w = $img.Width * $Factor; $h = $img.Height * $Factor
    $g.DrawImage($img, [single]($x + ($cw - $w) / 2), [single]($y + $ch - $h - 8), [single]$w, [single]$h)
    $g.DrawString(("{0}  {1}" -f ($i + 1), $Names[$i]), $f, [System.Drawing.Brushes]::Black, [single]($x + 8), [single]($y + 6))
    $img.Dispose()
}
$bmp.Save("$dir\uebersicht.png", [System.Drawing.Imaging.ImageFormat]::Png)
