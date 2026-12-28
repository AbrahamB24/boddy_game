# usage: powershell -NoProfile -File tool/blender/montage.ps1 <dir> <prefix e.g. gorilla> <stages 0,1,2> <views front,q,side,back> <out png> [cell px] [bg r,g,b]
# Grid of <dir>\<prefix>_s<stage>_<view>.png: one row per stage, one column per view, labelled "Stufe N / view".
param([string]$d, [string]$prefix, [string]$stages, [string]$views, [string]$out, [int]$cell = 330, [string]$bg = '44,58,44')
Add-Type -AssemblyName System.Drawing
$st = $stages.Split(','); $vw = $views.Split(',')
$c = $bg.Split(',')
$bmp = New-Object System.Drawing.Bitmap ($vw.Count * $cell), ($st.Count * $cell)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.Clear([System.Drawing.Color]::FromArgb([int]$c[0], [int]$c[1], [int]$c[2]))
$g.InterpolationMode = 'HighQualityBicubic'
$font = New-Object System.Drawing.Font('Arial', 11)
$br = [System.Drawing.Brushes]::White
for ($r = 0; $r -lt $st.Count; $r++) {
  for ($i = 0; $i -lt $vw.Count; $i++) {
    $f = Join-Path $d ("{0}_s{1}_{2}.png" -f $prefix, $st[$r], $vw[$i])
    if (Test-Path $f) { $m = [System.Drawing.Image]::FromFile($f); $g.DrawImage($m, $i * $cell, $r * $cell, $cell, $cell); $m.Dispose() }
    $g.DrawString(("Stufe {0} / {1}" -f ([int]$st[$r] + 1), $vw[$i]), $font, $br, ($i * $cell + 6), ($r * $cell + 4))
  }
}
$bmp.Save($out, [System.Drawing.Imaging.ImageFormat]::Png); $g.Dispose(); $bmp.Dispose()
