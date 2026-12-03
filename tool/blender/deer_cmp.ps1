# usage: powershell -File tool/blender/deer_cmp.ps1 <render dir> [views csv: front,q,side,back]
# writes <dir>\cmp.png: for every stage a row of sheet crops (top) over the renders (bottom). Side view renders are mirrored to face left like the sheet.
param($d, $views='front,q,side,back')
Add-Type -AssemblyName System.Drawing
$sheet=[System.Drawing.Image]::FromFile((Resolve-Path 'docs\reference\deer_sheet.jpg'))
$XRG=@{front=@(80,260);q=@(430,610);side=@(770,960);back=@(1110,1300)}
$YRG=@(@(28,232),@(262,490),@(522,745))
$vs=$views.Split(',')
function Fit($g,$im,$sr,$dx,$dy,$dw,$dh,$flip){
  $k=[Math]::Min($dw/$sr.Width,$dh/$sr.Height);$w=$sr.Width*$k;$h=$sr.Height*$k
  $x=$dx+($dw-$w)/2;$y=$dy+($dh-$h)/2
  if($flip){$g.DrawImage($im,(New-Object System.Drawing.Rectangle ([int]($x+$w)),([int]$y),(-[int]$w),([int]$h)),$sr,[System.Drawing.GraphicsUnit]::Pixel)}
  else{$g.DrawImage($im,(New-Object System.Drawing.Rectangle ([int]$x),([int]$y),([int]$w),([int]$h)),$sr,[System.Drawing.GraphicsUnit]::Pixel)}
}
$cw=300;$ch=300
$bmp=New-Object System.Drawing.Bitmap ($cw*$vs.Count),($ch*6)
$g=[System.Drawing.Graphics]::FromImage($bmp);$g.Clear([System.Drawing.Color]::FromArgb(40,40,44));$g.InterpolationMode='HighQualityBicubic'
for($s=0;$s -lt 3;$s++){
 for($i=0;$i -lt $vs.Count;$i++){
  $xr=$XRG[$vs[$i]];$yr=$YRG[$s]
  Fit $g $sheet (New-Object System.Drawing.Rectangle $xr[0],$yr[0],($xr[1]-$xr[0]),($yr[1]-$yr[0])) ($i*$cw) ($s*2*$ch) $cw $ch $false
  $f=Join-Path (Resolve-Path $d) "deer_s${s}_$($vs[$i]).png"
  if(Test-Path $f){$im=[System.Drawing.Image]::FromFile($f)
   Fit $g $im (New-Object System.Drawing.Rectangle 0,0,$im.Width,$im.Height) ($i*$cw) (($s*2+1)*$ch) $cw $ch ($vs[$i] -eq 'side');$im.Dispose()}
 }
}
$bmp.Save((Join-Path (Resolve-Path $d) 'cmp.png'),[System.Drawing.Imaging.ImageFormat]::Png)
