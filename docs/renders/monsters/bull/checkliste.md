# Feuer-Stier (Arbeitsname `bull`) – Merkmals-Checkliste

Vorlagen: `docs/reference/bull/s0..s2_{plan,stil}.jpg`. Massgebend: Voxelraster der Planblätter
(Stufe 1: 9,48 px je Voxel, Stufe 2: 5,9, Stufe 3: 6,1 vorne / 5,15 Seite).
Abgehakt = im gerenderten Bild gesehen.

## Stufe 1 (Kälbchen)
- [x] Proportion: Kopf riesig (26 Voxel breit, 22 hoch), Rumpf klein, 46 Voxel hoch
- [x] Flaches Gesicht, Grosse runde schwarze Augen (5x6) mit je 1 länglichen Glanzlicht, ohne Rand
- [x] Schnauze creme, 3 Voxel vorstehend, Nase dunkelbraun, Lächelmund
- [x] Creme-Wangenfläche (Rouge der Vorlage bewusst weggelassen)
- [x] Dunklere Stirnzeichnung
- [x] Seitliche Ohren mit vertieftem Creme-Inneren
- [x] Zwei kleine Flammenhörner (rot-orange-gelb)
- [x] Achteckiges Creme-Brustoval, Creme-Bauch
- [x] Helle Scheibe auf dem Scheitel
- [x] Nacken in Fellfarbe geschlossen (kein Loch von hinten)
- [x] Vier kurze Beine, gespaltene dunkle Hufe
- [x] Schenkel als Relief
- [x] Kleiner Vulkan hinten: Gestein, roter/oranger Krater, Lava-Raute oben, zwei breite Lavabahnen und Adern
- [x] Dünner Schwanz mit Flammenspitze

## Stufe 2 (Jungstier)
- [x] Lange schlanke Beine, Sprunggelenk hinten, gespaltene Hufe
- [x] Geschwungene Flammenhörner (U-Form)
- [x] Ernster Blick: Augen mit weissem Aussenrand, je 1 Glanzlicht, schwere Brauen
- [x] Schnauze mit Nüstern und Mundlinie
- [x] Stirnlocke
- [x] Ohren seitlich mit Creme-Innerem
- [x] Dunkle Wamme/Hals, Creme-Brust mit dunkler V-Kerbe, Creme-Bauchband
- [x] Grosser Vulkan mit verzweigten Lava-Adern, Krater
- [x] Schulter- und Hüftmuskeln
- [x] Geschwungener Schwanz mit grosser Flamme

## Stufe 3 (mächtiger Stier)
- [x] Grosse Hörner (bis über den Vulkan)
- [x] Glühende schräge Augen, schwere Steinbrauen
- [x] Offenes Maul: Zähne oben und unten, Zunge, Unterkiefer
- [x] Lavagestein-Panzer an den Schultern mit Adern
- [x] Steinerne Knieschützer vorne
- [x] Flammenbüschel hinter den Ellbogen
- [x] Grosser Vulkan mit Adern und Krater
- [x] Creme-Brust mit V-Kerbe
- [x] Dicker Schwanz mit Gesteinsplatten, Stachelkugel-Morgenstern

## Standard (alle Stufen)
- [x] Gleich grosse Voxel, ein Voxel = eine Farbe
- [x] Licht nur aus kindlet.py
- [x] Kein Rouge
- [x] Nichts schwebt (`floating voxels removed: 0`)
- [x] Augen als Familie
- [x] Keine Krallen (Vorlage zeigt Hufe)

## Idle-Ideen (je Stufe tiertypisch)
| Stufe | Idle | Mund |
|---|---|---|
| 1 | Kälbchen tollt: zweimal Bocksprung mit ausschlagenden Hinterbeinen, Hüpfer, fröhliches Muhen | Muh |
| 2 | Scharrt dreimal mit dem Huf, schnaubt, wirft die Hörner | Schnauben, Ruf |
| 3 | Bäumt sich brüllend auf, stampft zu Boden, Hornstoss | Brüllen |

## Vergleichsblatt
`vergleich_alle_stufen_v5.png` (je Stufe oben Vorlage, unten Render, gleiche Kamera; frühere Stände:
`_v2` bis `_v4`). Einzelblätter: `s1_vergleich_v37.png`, `s2_vergleich_v34.png`, `s3_vergleich_v35.png`.

## Bekannte Abweichungen zur Vorlage
- Rosa Wangen der Stufe 1 bewusst weggelassen (kein Rouge).
- Creme-Brust liegt im Schatten des Kopfs und wirkt dunkler als in der Vorlage, vor allem Stufe 3 (Licht bleibt
  Standard, nur die Farbe wurde wärmer gewählt).
- Stufe 1: Brustoval etwas eckiger, Augen ohne den braunen Saum der Vorlage.
- Stufe 2: Scheitel glatter (keine Fell-Locken), Beine gröber gestuft, Brustrand unruhiger.
- Stufe 3: Morgenstern unregelmässiger, Lava-Adern an Stufen unterbrochener als in der Vorlage.
- Flammen ohne das Leuchten der Vorlage.
- Stufe 3: Die Draufsicht des Planblatts setzt die Hörner weiter hinten als Seiten- und Schrägansicht; gebaut
  nach Seite/Schrägbild.
