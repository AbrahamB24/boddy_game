param([string]$Dir)
Add-Type -AssemblyName System.Drawing
$sheet=[System.Drawing.Image]::FromFile("c:\Users\hirschi\Documents\GitHub\boddy_game\docs\reference\jellyfish_sheet.jpg")
# sheet crops: rows (y,h) per stage; columns front (0..345) and 3/4 (345..690)
$rows=@(@(40,180),@(280,215),@(510,240)); $cols=@(@(0,345),@(345,690),@(690,1030),@(1030,1376)); $views='front','q','side','back'
$bm=New-Object System.Drawing.Bitmap 1600,1500
$g=[System.Drawing.Graphics]::FromImage($bm); $g.Clear([System.Drawing.Color]::White)
$g.InterpolationMode='NearestNeighbor'
for($s=0;$s -lt 3;$s++){ for($v=0;$v -lt 4;$v++){
 $r=$rows[$s];$c=$cols[$v]
 $src=New-Object System.Drawing.Rectangle $c[0],$r[0],($c[1]-$c[0]),$r[1]
 $g.DrawImage($sheet,(New-Object System.Drawing.Rectangle ($v*400),($s*500),200,250),$src,'Pixel')
 $im=[System.Drawing.Image]::FromFile("$Dir\jelly_s${s}_$($views[$v]).png")
 $g.DrawImage($im,($v*400+200),($s*500),200,200); $im.Dispose() } }
$bm.Save("$Dir\cmp.png")
