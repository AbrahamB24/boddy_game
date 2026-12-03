# usage: powershell -File tool/blender/deer_headcmp.ps1 <render dir with deer_sN_hfront/hside.png>
# writes <dir>\headcmp.png: per stage a row [sheet front | render front | sheet side | render side] (head close-ups).
param($d)
Add-Type -AssemblyName System.Drawing
$sheet=[System.Drawing.Image]::FromFile((Resolve-Path 'docs\reference\deer_sheet.jpg'))
# sheet head crops: stage -> front rect, side rect (x0,y0,x1,y1)
$CF=@(@(105,70,240,180),@(105,305,235,415),@(115,545,240,655))
$CS=@(@(840,55,960,150),@(770,300,880,395),@(770,555,890,660))
$flipSide=@($true,$false,$false)   # stage 1 side of the sheet faces right, mine faces left
function Fit($g,$im,$sr,$dx,$dy,$dw,$dh,$flip){
  $k=[Math]::Min($dw/$sr.Width,$dh/$sr.Height);$w=$sr.Width*$k;$h=$sr.Height*$k
  $x=$dx+($dw-$w)/2;$y=$dy+($dh-$h)/2
  if($flip){$g.DrawImage($im,(New-Object System.Drawing.Rectangle ([int]($x+$w)),([int]$y),(-[int]$w),([int]$h)),$sr,[System.Drawing.GraphicsUnit]::Pixel)}
  else{$g.DrawImage($im,(New-Object System.Drawing.Rectangle ([int]$x),([int]$y),([int]$w),([int]$h)),$sr,[System.Drawing.GraphicsUnit]::Pixel)}
}
$cw=340
$bmp=New-Object System.Drawing.Bitmap ($cw*4),($cw*3)
$g=[System.Drawing.Graphics]::FromImage($bmp);$g.Clear([System.Drawing.Color]::FromArgb(40,40,44));$g.InterpolationMode='HighQualityBicubic'
$dir=Resolve-Path $d
for($s=0;$s -lt 3;$s++){
 $q=$CF[$s];Fit $g $sheet (New-Object System.Drawing.Rectangle $q[0],$q[1],($q[2]-$q[0]),($q[3]-$q[1])) 0 ($s*$cw) $cw $cw $false
 $q=$CS[$s];Fit $g $sheet (New-Object System.Drawing.Rectangle $q[0],$q[1],($q[2]-$q[0]),($q[3]-$q[1])) ($cw*2) ($s*$cw) $cw $cw $false
 foreach($pair in @(@('hfront',1,$false),@('hside',3,$flipSide[$s]))){
  $f=Join-Path $dir "deer_s${s}_$($pair[0]).png"
  if(Test-Path $f){$im=[System.Drawing.Image]::FromFile($f);Fit $g $im (New-Object System.Drawing.Rectangle 0,0,$im.Width,$im.Height) ($pair[1]*$cw) ($s*$cw) $cw $cw $pair[2];$im.Dispose()}
 }
}
$bmp.Save((Join-Path $dir 'headcmp.png'),[System.Drawing.Imaging.ImageFormat]::Png)
