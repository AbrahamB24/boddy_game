# usage: powershell -File tool/blender/deer_frames_sheet.ps1 <sheet.png> <frameW> <frameH> <cols> <frames> <step> <out.png> [tilecols]
# picks every <step>th frame of a baked sprite sheet (png copy) into a labelled contact sheet.
param($sheet, $fw, $fh, $cols, $n, $step, $out, $tc = 5)
Add-Type -AssemblyName System.Drawing
$im = [System.Drawing.Image]::FromFile((Resolve-Path $sheet))
$idx = @(); for ($i = 0; $i -lt [int]$n; $i += [int]$step) { $idx += $i }
$rows = [Math]::Ceiling($idx.Count / [int]$tc)
$bmp = New-Object System.Drawing.Bitmap (([int]$fw) * [int]$tc), (([int]$fh) * $rows)
$g = [System.Drawing.Graphics]::FromImage($bmp); $g.Clear([System.Drawing.Color]::FromArgb(48, 48, 54))
$font = New-Object System.Drawing.Font 'Consolas', 12
$k = 0
foreach ($i in $idx) {
  $sx = ($i % [int]$cols) * [int]$fw; $sy = [Math]::Floor($i / [int]$cols) * [int]$fh
  $dx = ($k % [int]$tc) * [int]$fw; $dy = [Math]::Floor($k / [int]$tc) * [int]$fh
  $g.DrawImage($im, (New-Object System.Drawing.Rectangle $dx, $dy, ([int]$fw), ([int]$fh)), (New-Object System.Drawing.Rectangle $sx, $sy, ([int]$fw), ([int]$fh)), [System.Drawing.GraphicsUnit]::Pixel)
  $g.DrawString("f$i", $font, [System.Drawing.Brushes]::White, $dx + 4, $dy + 2)
  $k++
}
$bmp.Save($out, [System.Drawing.Imaging.ImageFormat]::Png)
