# usage: powershell -File tool/blender/turtle_eyes_cmp.ps1 <render dir> <phoenix still png>
# eyes_cmp.png: per stage a row [phoenix eye crop | turtle front | 3/4 | side] close-ups
param([string]$d, [string]$ph)
Add-Type -AssemblyName System.Drawing
$bmp=New-Object System.Drawing.Bitmap 1440,1080
$g=[System.Drawing.Graphics]::FromImage($bmp);$g.Clear([System.Drawing.Color]::FromArgb(43,43,43));$g.InterpolationMode='NearestNeighbor';$g.PixelOffsetMode='Half'
$pi=[System.Drawing.Image]::FromFile($ph)
for($s=0;$s -lt 3;$s++){
  $g.DrawImage($pi,(New-Object System.Drawing.Rectangle 0,($s*360),360,360),(New-Object System.Drawing.Rectangle 150,160,160,160),[System.Drawing.GraphicsUnit]::Pixel)
  $i=1
  foreach($v in 'front','q','side'){
    $f="$d\eye_s${s}_$v.png"
    if(Test-Path $f){$im=[System.Drawing.Image]::FromFile($f);$g.DrawImage($im,($i*360),($s*360),360,360);$im.Dispose()}
    $i++
  }
}
$bmp.Save("$d\eyes_cmp.png",[System.Drawing.Imaging.ImageFormat]::Png)
