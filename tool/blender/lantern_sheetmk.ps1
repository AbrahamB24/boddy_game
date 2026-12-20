# usage: lantern_sheetmk.ps1 <dir> [cellW cellH y0]  -> <dir>\alle_stufen_alle_seiten.png (3 stages x front,q,side,back), no resampling when render width == cell width
param($dir,$cw=600,$ch=464,$y0=50)
Add-Type -AssemblyName System.Drawing
$views='front','q','side','back'
$bm=New-Object System.Drawing.Bitmap -ArgumentList ([int](4*$cw)),([int](3*$ch))
$g=[System.Drawing.Graphics]::FromImage($bm); $g.Clear([System.Drawing.Color]::FromArgb(52,53,63))
$g.InterpolationMode='HighQualityBicubic'; $g.PixelOffsetMode='Half'
for($s=0;$s -lt 3;$s++){ for($v=0;$v -lt 4;$v++){
  $im=[System.Drawing.Image]::FromFile("$dir\lantern_s${s}_$($views[$v]).png"); $w=$im.Width
  $sy=[int]($y0*$w/600); $sh=[int]($ch*$w/$cw)
  $dest=New-Object System.Drawing.Rectangle -ArgumentList ([int]($v*$cw)),([int]($s*$ch)),([int]$cw),([int]$ch)
  $g.DrawImage($im,$dest,0,$sy,$w,$sh,[System.Drawing.GraphicsUnit]::Pixel); $im.Dispose() }}
$bm.Save("$dir\alle_stufen_alle_seiten.png"); "ok"
