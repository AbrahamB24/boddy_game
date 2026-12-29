# Ente (Puddlo, Wavebill, Maelmallard) - Abhakliste gegen die Vorlage

Vorlage: docs/reference/duck/s<N>_stil.jpg (3/4) und s<N>_plan.jpg (vorne, Seite, hinten, oben).
[x] = im Vergleichsbild gesehen und passend, [~] = sichtbar vorhanden, weicht noch ab (siehe Anmerkung).

## Stufe 1 Puddlo (Raster 9 px)
Proportionen
- [x] Kugelkopf gross, Körper tropfenförmig, Beine kurz
- [x] Seitenscheiben am Kopf, weisser Wangenfleck darauf
Gesicht
- [x] Augen 6x6 (braun umrandet, Glanzpunkt), eine Augenfamilie
- [x] weisse Gesichtsmaske zeilenweise abgezeichnet, blauer Mittelstreifen
- [x] kein Rouge (Vorlage zeigt Rosa, Regel: weglassen)
- [x] Schnabel oben mit Kerbe, offener Mund dunkelrot, Unterschnabel
Kopfschmuck
- [x] Haarlocke (Kringel) auf dem Scheitel, gerundet
Körper
- [x] weisser Bauch
- [x] Blütenkragen (Blatt-Plättchen, weisser Rand, hellblaue Mitte)
- [~] Kragenblätter sitzen etwas flacher und leuchten etwas stärker als in der Vorlage
- [x] Flügelstummel angelegt mit weissen Streifen und abstehender Spitze
- [x] Schwanzflosse gegabelt, aufsteigend
Füsse
- [x] drei Zehen mit erhöhten Graten, Schwimmhaut, Fersenzapfen
Farben
- [~] Schattenseiten im 3/4 etwas dunkler als in der Vorlage (Standardlicht bleibt unverändert)

## Stufe 2 Wavebill (Raster 5,9 px)
- [x] Kugelkopf, langer Hals, schlanker Körper, lange Zickzack-Beine
- [x] Augen (Sclera, Glanzpunkt, braune Unterkante), Maske, Wangenfleck, kein Rouge
- [x] Schnabel mit offenem Maul
- [x] Wellenschopf mit vorderem Haken und zwei hinteren Locken
- [~] Schopf wirkt kantiger als in der Vorlage, Innenseite etwas dunkler
- [x] Blütenkragen
- [~] Kragen etwas schmaler und heller als in der Vorlage
- [x] Flügel offen: Schwungfedern zeilenweise abgezeichnet, blasser Armteil mit Stufen
- [x] Flügel angelegt (Ruhepose, wie Phönix): eine Tropfenform an der Flanke, Schindelfedern, dunkle Unterkante, nichts steht ab
- [x] Schwanz: zwei obere Fächerblätter (spreizen und steigen), zwei untere mit hochgebogener Spitze
- [~] obere Blätter erscheinen aus dem hinteren 3/4 schmaler als in der Vorlage
- [x] Füsse mit drei Zehen und Schwimmhaut

## Stufe 3 Maelmallard (Raster 4,6 px)
- [x] breiter muskulöser Körper, Kopf klein, kräftige Arme, Keulen-Oberschenkel
- [x] dunkle Brauen schräg, bündig mit der Augenebene; Hakenschnabel mit schmaler Oberkante und dunkler Maulfalte
- [x] Augen (4 Reihen, z 67-70): weisser Balken aussen, dunkle Pupille, ein Glanzpunkt; in Vorne, 3/4 und Kampfkamera auf beiden Seiten lesbar
- [~] Augen eine Reihe höher als auf dem Vorderblatt (wie im Seitenblatt); in der reinen Seitenansicht ist das Auge nur 2 Voxel breit (Vorlage ca. 5)
- [~] Weiss der Augen hebt sich vom hellblauen Gesicht schwächer ab als in der Vorlage
- [x] grosse Wellenkrone mit weisser Gischt und Tropfhaken, zweite Locke
- [x] Halskranz aus weiss geränderten Federn
- [~] Brustfedern einzeln abgezeichnet, aber blockiger und weniger weich gestaffelt als in der Vorlage, Mitte weisser
- [x] Schulterplatten mit cyan Säumen
- [~] Schulterplatten kantiger als in der Vorlage
- [x] Arme mit Federbüscheln, orange Klauenhände mit grauen Krallen
- [x] Oberschenkel mit Schuppenbögen
- [x] Rücken mit V-Streifen
- [x] Flügel offen: acht Schwungfedern mit weissem Rand, blasse Deckfedern, graues Band, dunkle Vorderkante
- [x] Flügel angelegt (Ruhepose, wie Phönix): je eine Tropfenform seitlich-hinten hinter dem Arm, runde Schulter über der Schulterplatte, Federreihen nach hinten unten, Spitzen über dem Schwanzansatz
- [x] Schwanz: fünf Wellenfedern mit weissen Gischthaken
- [~] Federn des Schwanzes weniger getrennt, Haken gleichförmiger als in der Vorlage; im hinteren 3/4 Querrippen durch die Voxelstufen
- [x] Füsse mit drei Zehen vorn, einer hinten, graue Krallen

## Prüfpunkte Animation
- [x] Flügel öffnen und anlegen: kein Lösen, kein Durchstoss (Testblatt anim/s1|s2/wings.png)
- [ ] Grosse Bakes vorerst zurückgestellt (Stand 29.12.). Offen: Stufe 3 back_idle/attack/hurt (altes Gesicht), Stufe 3 Karte, Lauf-Sheets Stufe 1/2 (noch mit Körperrollen, 2,4-4 % Flackern; Skript ohne Rollen, Test Stufe 1: 0,2-0,5 %)
- Idles: Stufe 1 Gründeln, Stufe 2 Flügelschlag-Balz mit Schwanzfächer, Stufe 3 Kampfschrei
- Werte zu Flackern und Rändern im Abschlussbericht
- Aktuelle Standbilder: Stufe 1 model/s1_*_v29.png (abgenommen), Stufe 2/3 model/s2_*_v32_angelegt.png und s3_*_v32(_angelegt).png

## Neubau Stufe 2 und 3 (29.12., nach User-Abnahme, tool/blender/duck_trace.py)
Seit v31: Konturen und Farbflaechen von Hand, nichts wird mehr aus den Bildern gelesen (Standard 8.2).
- [x] Proportionen, Körper, Hals, Füsse, Kopfwelle, Kragen, Schwanz (hohle Locken Stufe 3)
- [x] Augen, Brauen, Schnabel 1:1 aus der Vorderansicht
- [x] Flügel offen 1:1 aus der Vorderansicht
- [x] Flügel angelegt, von vorne erkennbar, Rücken bei Stufe 3 bedeckt
- [x] Keine gelösten Voxel (alle vier Modelle)
- [ ] Animation Stufe 2/3 mit den neuen Modellen weder geprüft noch gebacken (nur Rig-Aufbau getestet)

## v31 (29.12., nach Feedback "zu wild, Fluegel und Schwanz")
- [x] Ruhige Farbflaechen, keine Flecken
- [x] Fluegel offen: jede Feder einzeln aus der Vorderansicht abgezeichnet
- [x] Fluegel angelegt: gestaffelte Federreihen am Koerper, keine Bueschel durch den Fluegel
- [x] Schwanz: einzelne geschwungene Federn, Stufe 3 in drei Groessen mit offener Locke

## v32 (29.12., nach Feedback "s3 ist zu klotzig", "s2 angelegte Fluegel nach aussen woelben")
- Voxelmass gemessen: die Vorlage hat rund 4,5 Pixel je Voxel (etwa 97 Voxel hoch), v31 hatte dieselbe Aufloesung.
  Trotzdem Stufe 3 um den Faktor 1,5 feiner gebaut (FINE in duck_trace.py, etwa 145 Voxel hoch, alle gleich gross).
- [x] Stufe 3: Brust mit drei spitz-runden Federn und drei Bogenreihen, weisse Kehle
- [x] Stufe 3: Schulterplatten in drei Stufen mit Bogensaum; Arme und Schenkel mit Federschuppen
- [x] Stufe 3: Schwanz aus fuenf dicken weichen Wellenfedern, am Ansatz verbunden
- [x] Stufe 3: Kopf rund, Augen frei unter den Brauen; drei flache Ellbogenfedern
- [x] Stufe 3: angelegte Fluegel als gewoelbte Schale mit gestaffelten Federn
- [x] Stufe 2: angelegte Fluegel als gewoelbte Schale mit klarem Umriss (Deckfedern, Bogenreihe, drei Schwungfedern)
- [x] Keine schwebenden Voxel; duck_anim baut Stufe 2 und 3 (keine Renders)
- [ ] Animationen, Flacker-Test, monster_check.py: nicht gemacht (zurueckgestellt)

## v33 (29.12., nach Feedback "s3 ist zu bulky")
- [x] v32 und s3_plan in gleicher Kamera ueberlagert und Breiten gemessen
- [x] Schulterplatten, Arme, Faeuste, Brust, Taille, Schenkel, Schwanzansatz schlanker (teils bewusst schlanker als der Plan)
- [x] Luft zwischen Armen und Rumpf, Hals frei, Schenkel enden hoeher
- [x] Angelegte Fluegel flach am Ruecken, offene Fluegel unveraendert gross
- [x] Stufe 1 und 2 unveraendert
- Bilder: model/s3_*_v33(_angelegt).png, Vorher/Nachher model/s3_vorne_v32_v33.png
## v34 (29.12., "die Koerperform gefaellt mir noch nicht, vor allem bei geschlossenen Fluegeln")
- Vier Koerperformen zur Auswahl: model/s3_formen_v34.png (A Vorlage, B Vogel, C schlanker Kaempfer, D rund)
- Schalter: SHAPE in tool/blender/duck_trace.py (Standard 'v33', unveraendert)
- Jede Form hat eine eigene angelegte Fluegelform (flank_wing, wie beim Phoenix an der Flanke)
- [ ] Auswahl durch den User offen; offene Fluegel, Rig und Animation fuer A-D noch nicht geprueft

## v35 – Stufe 3, Form A ausgearbeitet (SHAPE = 'A')

- [x] Flügelbug unter die Schulterkuppe gesetzt (Oberkante z etwa 47 statt 53)
- [x] Schulterplatten kleiner und tiefer, Linie fällt vom Hals ab
- [x] Angelegte Flügel: keine Höhlung zwischen Flügel und Körper (hinten in Federreihen ausgefüllt)
- [x] Angelegte Flügel von vorne lesbar (dunkle Stirnkante, feine helle Linie)
- [x] Deckfedern: einzelne Federn mit heller Kante und Fuge
- [x] Brust: einzelne Federn in Reihen mit dunkler Fuge
- [x] Hände: drei getrennte gekrümmte Zehen und Daumen mit dunklen Krallen
- [x] Offene Flügel am A-Körper angesetzt, 0 schwebende Voxel (angelegt und offen)
- [ ] Schwanzenden, Bogen der Körperform und Feinheit gegenüber der Vorlage: Abnahme durch den User offen
- [ ] Animationsframes, Flacker-Test, monster_check.py: nicht geprüft (keine Bakes gewünscht)

## v36 – Stufe 3, Flügel offen als Standardpose

User: "da die Ente noch Arme hat, müssen die Flügel gar nicht angezogen sein." Die angelegte Form entfällt für Stufe 3; Stufe 2 bleibt angelegt.

- [x] Flügel offen wie in der Vorlage (Spannweite, Höhe, Ansatz in Vorne/Hinten überlagert)
- [x] Arme dicker und länger, Bizeps, gebeugt, offene Klauen mit dunklen Krallen
- [x] Schulterplatten grösser, Linie fällt nach aussen ab
- [x] Taille schmal, Lücke zwischen Arm und Rumpf; Schenkel auf Vorlagenbreite
- [x] Brust: einzelne Federn mit Rand und Fuge (Kragen, zwei Reihen) über weissem Bauch
- [x] duck.py und duck_anim.py: Stufe 3 ohne angelegte Flügel, Clips bewegen die offenen Flügel nur leicht
- [ ] Schwanz etwas dünner als in der Vorlage (unverändert)
- [ ] Animationsframes, Flacker-Test, monster_check.py: nicht geprüft (keine Bakes gewünscht)

## v38 – Stufe 3, lange Schwungfedern breiter

User: "Die Federn am Flügel sind etwas zu schmal (die langen ganz aussen)."

- [x] Alle acht Schwungfedern neu an der Vorderansicht abgezeichnet (Ober- und Unterkante), Breite wie Vorlage
- [x] Fugen schmal, helle Unterkante und weisse Spitze, Farbbänder ohne Zacken
- [x] Federn flacher gestaffelt, weniger Voxelstufen; dunkelblaue Hinterlegung zwischen den Federwurzeln
- [x] Spannweite, Höhe, Ansatz unverändert; 0 schwebende Voxel
