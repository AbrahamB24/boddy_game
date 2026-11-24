# usage: powershell -File tool/blender/turtle_cmp.ps1 <render dir> <sheet png> [stages e.g. 0,1,2]
# writes cmp_s0..2.png: top row = sheet crops (front, 3/4, side, back), bottom row = renders (side mirrored to face left like the sheet)
param([string]$d, [string]$sheetPath, [string]$stages = '0,1,2')
Add-Type -AssemblyName System.Drawing
$sheet=[System.Drawing.Image]::FromFile($sheetPath)
$X=@(@(15,225),@(275,490),@(530,775),@(805,1015))
$Y=@(@(30,155),@(215,342),@(378,548))
$views='front','q','side','back'
function Fit($g,$im,$sr,$dx,$dy,$dw,$dh,$flip){
  $sw=$sr.Width;$sh=$sr.Height;$k=[Math]::Min($dw/$sw,$dh/$sh);$w=$sw*$k;$h=$sh*$k
  $x=$dx+($dw-$w)/2;$y=$dy+($dh-$h)/2
  if($flip){$g.DrawImage($im,(New-Object System.Drawing.Rectangle ([int]($x+$w)),([int]$y),(-[int]$w),([int]$h)),$sr,[System.Drawing.GraphicsUnit]::Pixel)}
  else{$g.DrawImage($im,(New-Object System.Drawing.Rectangle ([int]$x),([int]$y),([int]$w),([int]$h)),$sr,[System.Drawing.GraphicsUnit]::Pixel)}
}
foreach($s in ($stages -split ',')){
 $s=[int]$s
 $bmp=New-Object System.Drawing.Bitmap 1320,660
 $g=[System.Drawing.Graphics]::FromImage($bmp);$g.Clear([System.Drawing.Color]::FromArgb(43,43,43));$g.InterpolationMode='NearestNeighbor';$g.PixelOffsetMode='Half'
 for($i=0;$i -lt 4;$i++){
  $sr=New-Object System.Drawing.Rectangle $X[$i][0],$Y[$s][0],($X[$i][1]-$X[$i][0]),($Y[$s][1]-$Y[$s][0])
  Fit $g $sheet $sr ($i*330) 0 330 320 $false
  $f="$d\turtle_s${s}_$($views[$i]).png"
  if(Test-Path $f){$im=[System.Drawing.Image]::FromFile($f)
   Fit $g $im (New-Object System.Drawing.Rectangle 0,0,$im.Width,$im.Height) ($i*330) 330 330 320 ($views[$i] -eq 'side');$im.Dispose()}
 }
 $bmp.Save("$d\cmp_s$s.png",[System.Drawing.Imaging.ImageFormat]::Png);$g.Dispose();$bmp.Dispose()
}
