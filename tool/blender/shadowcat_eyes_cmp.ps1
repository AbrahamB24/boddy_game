# usage: powershell -File tool/blender/shadowcat_eyes_cmp.ps1 <render dir> <phoenix png (docs/renders/monsters/phoenix/cinderchick_s1.png)>
# eyes_cmp.png: per stage a row [phoenix eye crop | front head close-up | 3/4 head close-up] (nearest-neighbour zoom of the 360 px renders)
param([string]$d, [string]$ph)
Add-Type -AssemblyName System.Drawing
$bmp=New-Object System.Drawing.Bitmap 1080,1080
$g=[System.Drawing.Graphics]::FromImage($bmp);$g.Clear([System.Drawing.Color]::FromArgb(43,43,43));$g.InterpolationMode='NearestNeighbor';$g.PixelOffsetMode='Half'
$pi=[System.Drawing.Image]::FromFile($ph)
$box=@{ 'front'=@(95,40,170,170); 'q'=@(170,50,170,170) }
for($s=0;$s -lt 3;$s++){
  $g.DrawImage($pi,(New-Object System.Drawing.Rectangle 0,($s*360),360,360),(New-Object System.Drawing.Rectangle 300,215,140,140),[System.Drawing.GraphicsUnit]::Pixel)
  $i=1
  foreach($v in 'front','q'){
    $f="$d\shadowcat_s${s}_$v.png"; $b=$box[$v]
    if(Test-Path $f){$im=[System.Drawing.Image]::FromFile($f);$g.DrawImage($im,(New-Object System.Drawing.Rectangle ($i*360),($s*360),360,360),(New-Object System.Drawing.Rectangle $b[0],$b[1],$b[2],$b[3]),[System.Drawing.GraphicsUnit]::Pixel);$im.Dispose()}
    $i++
  }
}
$bmp.Save("$d\eyes_cmp.png",[System.Drawing.Imaging.ImageFormat]::Png)
