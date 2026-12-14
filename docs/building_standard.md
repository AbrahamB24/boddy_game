# Gebäude-Standard (Burg + Spital)

Gilt für **jedes** Gebäude, das neu gemacht wird. Ergänzt `building_gold_standard.md`
(Spital-Defektliste) um das, was die Burg zusätzlich festlegt. Ablauf pro Gebäude:
**10 Vorschauen → User wählt eins → Ausbau nach diesem Standard → Freigabe → Final-Render.**

## 1. Rolle und Lesbarkeit
- Der Zweck ist auf einen Blick lesbar: Silhouette als Wahrzeichen + Gildenzeichen
  (Banner/Schild/Flagge mit **Monster-Wappen**, nie ein Kreuz) + Hof-Requisiten, die zeigen, was dort geschieht.
- Wichtige Gebäude sind grösser als unwichtige (Stufen S Burg 10x10, A 4x6–5x5, B 4x4–5x4, C 3x3 / 2x3, D 2x2).
  1 Kachel = 5 m. Nur reale Grössen, nichts schrumpft.
- Jedes Zeitalter-Gebäude ist ein **eigenes Modell** mit dem Material/der Ware seiner Ära, keine Farbvarianten.
- Nicht immer ein Gebäude: ein Tor/Portal/Hof darf auch leer sein, wenn es Sinn macht.

## 2. Material und Stil
- Voxel-Render (8 cm Block, `fw_kit.VOX`), Palette `civic_kit.vivid(base_materials())`.
- Fachwerk-Putz-Holz über Steinsockel, Ziegeldach; Stein für Wehr/Sockel. Gemeinsame Teile aus `fw_kit` / `civic_kit`,
  **keine eigenen Fenster/Türen** (`F.window`, `F.door`, `hall()`).
- Alles aus Stein, wo es Stein sein soll (Treppen, Brüstungen, Zaun ersetzen) – keine Holzplanken-Mischlösungen.
- Jedes Detail >= 2 Voxel breit und >= 1.2 Voxel erhaben; Ringe/Reifen ganz, breit, erhaben; nie koplanar (Material-Tie).
- Nichts verdeckt nichts: Pfosten/Streben aus Öffnungen samt Läden heraus, Dachflächen echte Kehlen oder klar getrennt.

## 3. Alle vier Seiten, drehbar
- Alle vier Fassaden modelliert (`s`,`n`,`e`,`w`); Gebäude dreht in 4 Stufen (`<id>`, `_r1.._r3`).
- Eingang als `ENTRANCE = (face, k)` (Burg: Liste); Weg endet exakt dort; Strasse nur vor dem Eingang.
- Tore stehen **offen**: nichts quer über dem Durchgang auf Monsterhöhe, Flügel zurückgeschlagen.
- Ein **gerader** Steinweg vom Tor durch den Hof, nichts darauf. `WALKWAY_TO` gesetzt, damit Monster hineinlaufen
  (Tiefenkarte wird mitgerendert; **keine** Zwei-Hälften-Aufteilung, vom User verworfen).

## 4. Zubehör, das jedes Gebäude hat
- >= 1 Kamin pro Flügel (Rauchanker `CHIMNEY` = ein Punkt), Laternen zwischen den Pfosten auf Ketten, Fenster mit Licht.
- Flaggen: eine pro Flügel + eine übergrosse am Tor. **Flagge steht auf Zinnen/First, nicht im Boden/Eck**; nur der
  Stoff bewegt sich, nie die Stange; Stoff weht realistisch (Wind, Welle, hängendes Ende, 2 Bänder).
- Efeu/Moos: fleckig, kleine Blätter, **an beiden Mauerseiten**, klettert vom Boden hoch; weder keins noch ein Vorhang.
- Hof ist benutzt: Beete, Büsche, Fässer/Säcke/Kisten, ein zweckgebundenes Requisit (Wagen, Amboss, Trebuchet …).
- Bäume gross (Standardmodell, in den Ecken innerhalb der Mauer, frei von Dach/Mauer/einander).
- Brunnen/Wasser: sichtbar gross, spritzt (Tropfenbögen, je ein eigener Anim-Pfad).

## 5. Animation (Teil jedes Modells)
- `with anim(name, 'sway'|'bob', pivot, amp, period)`; Amplituden gross genug für Karten-Massstab.
- Laternen eigener Sway + eine von 6 Flacker-Materialien (`LAMP_GLOW`), schwach und ungleichzeitig.
- Pflanzen, Flaggen, Wäscheleine, Büsche, Blumen, Wasserstrahlen schwingen. Emissive Materialien = Glow-Layer.

## 6. Das Wichtigste, was die Burg an Zurufen gelehrt hat
- Wege nach oben gibt es **innen** (Turm), aussen nur Treppen mit echtem Geländer; jede Treppe endet an etwas Festem.
- Türen statt Fenster, wo man hinaustreten soll (Wehrgang). Nichts „geht in die Mauer": Zinnen halten Abstand zu Türen.
- Kein Grün-Loch unter Durchgängen: Steinboden unter dem ganzen Durchgang, Pflaster bis zur Schwelle.
- Jede Idee zuerst als Vorschau (10 Stück), nie gleich das Endmodell.
- Immer **alle Instanzen** eines Defekts beheben, überall gleich machen.

## 7. Ablauf Vorschau (10 Möglichkeiten)
1. `tool/blender/building_mockups.py -- <id> <outdir>` rendert 10 Konzepte glatt, niedrige Samples, gleiche Kamera + 1.8-m-Figur.
2. Pro Konzept 1 Idee der Silhouette/des Wahrzeichens (nicht nur Farbe): unterschiedliche Baukörper, Dachformen, Wahrzeichen.
3. Übersichtsbild `docs/renders/mockups/<id>/uebersicht.png` (2x5, nummeriert) + Einzelbilder.
4. User nennt die Nummer; erst dann Ausbau nach Abschnitten 1–5 und Defektliste aus `building_gold_standard.md` §7.

## 8. Vom User festgelegt (2026-12-12)
- **Mindestens ein Fenster pro Seite** (s, n, e, w), bei jedem Gebäude.
- **Grundfläche frei**: jedes Gebäude darf eine komplett neue Grösse bekommen, und die 10 Vorschläge dürfen
  verschiedene Grundflächen haben (`SIZES` in `building_mockups.py` pro Konzept, nicht pro Gebäude).
- **Der Weg führt zum Strassenanschluss und ist logisch**: Tür → Vordach/Hof → ein gerader Weg zur Mitte der
  Eingangszelle (`entrance_point`), Tür möglichst direkt über dieser Zelle, kein Zickzack, nichts im Weg.

## 9. Raster-Regel und Prüfliste (gelernt am Kleinen Haus, 2026-12-12)
Die Voxel-Umwandlung legt ein Raster (`fw_kit.VOX` = 8,3 cm) über alles. Jede Fläche, die mitten durch eine
Voxelreihe läuft, gibt dort die Farbe der Fläche dahinter ab. Das ergibt **helle Linien/Streifen neben Balken,
am Sockel, an Ecken**. Wirkt in der 818-px-Vorschau und im Spiel, auch bei 128 Samples (kein Entrauscher-Effekt).
- **Alles auf ganze Voxel legen:** Wandebenen (`hall()` macht es), Sockelhöhe (`DIM['plinth']` = 6 Voxel), Traufe
  (`on_grid`), Balkenstärke (3 Voxel), **Aussenebene jedes Balkens** (`timber_off`) – auch Giebelbalken
  (`gable_wall`), Stützen/Pfosten (`snapc` für Mittelpunkte), Tür- und Dachvorbauten.
- **Eckpfosten sind EINE massive Säule**, 4 Voxel im Quadrat (kein Doppelpfosten – dazwischen blieb Putz sichtbar).
- **Stützen auf einer Linie:** gleiche Koordinate (gerastert) für alle Pfosten einer Reihe.
- **Fass:** Reifen 2 Voxel hoch, 1,2 Voxel erhaben, geschlossener Kreis (32 Segmente), 3 Stück, oberster unter dem Deckel.
- **Holzstapel:** Pultdach aus Planken (kein Ziegel) auf Stützpfosten.
- **Beete und Zäune:** Zaun schirmt zur Strasse hin ab (Strassenseite = Seite des Eingangs), nie zum Haus.
- **Nichts zweckloses:** kein Holzboden unter dem Weg; Weg beginnt an der Türschwelle; Vordach bleibt innerhalb der Wandlänge.
- **Blumen und Grün (alle Gebäude):** Blumenkasten an jedem Fenster, Beet am Fuss der Erdgeschossfenster
  (`hall(planters=True, beds=True)`), Kletterpflanzen teilweise an den Wänden (`civic_kit.climber`).
- **Prüfen bei jedem Gebäude (Vorschau-Blatt UND vergrössert):** `BUILD_RENDER_SCALE=20 ... --preview` für
  Details, bei Zweifel Vorschau mit 24 und 128 Samples vergleichen. Zu prüfen sind **alle vier Seiten, Giebelflächen,
  Dachteile (First, Traufe, Ortgang), Sockel, Ecken, Fensterlaibungen, Fass/Zaun**, nicht nur eine Seite.
  Gefundene Fehlerart **überall** beheben (Kit, nicht nur Gebäude), dann alle bisher gebauten Gebäude neu bauen.
- Ausschnitte des Users sind massgeblich: erst genau die gezeigte Stelle vergrössert reproduzieren, nicht raten.

## 10. Gelernt am Handelsposten (ummauerter Marktplatz, 6×6, 2026-12-13)
Rund 14 Rückmelderunden. Das Gebäude ist ein **Verbund** (mehrere Häuser + Mauer + Turm). Alles, was bei einem
Verbund schiefging, steht hier, damit das nächste Mehrhaus-Gebäude es von Anfang an richtig macht.

**Wo Teile aufeinandertreffen (die meisten Beanstandungen):**
- **Nie ein Teil in ein anderes hineinlaufen lassen.** Mauern enden an der *Aussenebene* des Nachbarn (nicht 0,1 darin),
  und zwar auf der Ebene, die dort wirklich steht: ein Haus mit Überhang (`jetty`) hat unten den *Sockel* (um 0,1 eingerückt)
  und oben die *Wand* (0,1 weiter draussen). Ein Wehrgang in Obergeschosshöhe endet an der Wand, ein Mauerfuss am Sockel.
- **Sockel erweitern, nicht die Mauer verbiegen:** steht eine Mauer weiter aussen als der Sockel des Hauses, den Haus-Sockel
  bis zur Mauerfläche verlängern (Steinbox), statt die Mauer zu versetzen.
- **Gleiche Dicke überall:** alle Mauerstücke eines Verbunds gleich dünn (0,12), an Pfeilern nur kurze Anschlussstummel.
  Eine Ecke bekommt einen kleinen höheren Pfosten mit Verzierung (`corner_post`).
- **Balkenköpfe (Deckenbalken) weglassen**, wo ein Steinbau/Wehrgang direkt anschliesst (`T.wing(jskip_e=…)`), sonst ragen
  Holzstummel aus dem Stein.
- **Eckpfosten an einspringenden Ecken** stehen *vor* dem Putz (halb draussen wie die Fachwerkpfosten), nicht in der Putzbox –
  sonst sind sie unsichtbar. Gleiche Regel für jeden zusätzlichen Balken, den man auf eine Wand setzt.
- **Verbindungstrakt zwischen zwei Häusern:** niedriger als beide, ohne Fenster und ohne Zusatzbalken, kein Überstand
  (`oh=0.1`, `oe=0`), sein First endet *im Dach* des einen und stösst an die Wand des anderen. Der Durchgang liegt in der
  Mitte der Lücke: dafür das Nachbarhaus kürzen (Linie der Strasse bleibt `entrance_point`).
- **Dach ohne Spalt:** Wenn unter einer Traufe ein heller Streifen bleibt, Überstand erhöhen (die Traufe taucht ab).
- **Dachüberstand am Giebel** wie bei allen anderen Gebäuden (`oe=0.14`), nicht auf 0 setzen, um ein Clipping zu verstecken –
  das Clipping an der Quelle beheben (anderes Teil verschieben/kürzen).
- **Stein→Putz sauber:** ein Sims (`stone_dk`) rund um die Oberkante der Steinwand und eine Holzschwelle unter jedem Giebel.

**Fenster, Türen, Licht:**
- **Kein Fenster, auch kein kleines, berührt einen Balken.** Dachstockfenster sitzen unter dem Kehlbalken
  (`zc = Traufe + 0,45·Anstieg − 0,09 − h/2`) und entfallen, wo kein Platz ist. Fensterabstand ≥ 0,8 (`wstep`).
- **Fenster, die hinter einem anderen Dach hervorschauen, löschen** (`skip=[(face, a, hw)]`) – ein türkiser Laden-Rest war
  zweimal der Grund einer Beanstandung.
- **Lampen hängen am Türsturz, nicht an der Türschwelle, und nie an einer Gebäudeecke.** Mehr Licht an jeder Tür;
  an dicken Mauern/Pfeilern Fackeln (`torch`). Wehrgang-Tür bekommt ihre Lampe auf der freien Seite.
- Jedes Haus eines Verbunds hat mindestens eine Tür zum Hof.
- **Aushängeschilder/Konsolen** nur, wo hinter der Wand Luft ist: ein Schild an der Hauswand über dem Bogengang ragte mit
  den Streben in den Stein (der „kleine Balken in der Mauer").

**Mauern und Wehrgang:** Zinnen *auf* einer durchgehenden Brüstung (nichts schwebt); Eckzinnen weglassen, wo ein Pfosten
steht (Turm-Lookout steht auf der Brüstung, nicht in der Zinne). Der Boden *zwischen* den Zinnen ist Stein, der Rest des
Wehrgangs Holz. Geländer läuft bis an die Hauswand, Zinnen halten Abstand zu Balkenköpfen.

**Dinge, die erkennbar sein müssen:**
- **Das Münz-Symbol** nicht frei nachbauen: das Spiel-Icon (`assets/images/icons/coin.webp`, 48×48, per
  `@napi-rs/canvas` in `tool/icons` ansehen) zellenweise nachbauen: dunkle Kontur, Goldrand, Fläche diagonal geteilt
  (oben links gelb, unten rechts braun), quadratisches Loch mit dunklem Rahmen (`coin_emblem`). Ein Emblem auf einem Banner
  steht *vor* der Bannerfläche (fixed = Bannerfläche), sonst steckt es im Banner.
- **Kisten:** ein Kit-Bauteil mit Varianten (`F.crate(kind=…)`, Auswahl nach Position): Plankenkiste mit Latten (1),
  Lattenkiste (2), offene Apfelkiste (3), Eisenkiste (6, Bänder müssen um die Ecken reichen – keine Lücken), Balkenkiste (9),
  Truhe (4). Eine Kiste muss auf 2 Pixeln Breite als Kiste lesbar sein: heller Körper, dunkler Rahmen.
- **Hängende Last (Kran):** das Seil endet am Haken, vom Haken führen Schlingen zu den Oberkanten der Kiste.
- **Markisen** als Treppe aus ganzen Voxeln, Streifen 6 Voxel breit (sonst ausgefranst). Marktstände: ein einzelner Tresen
  mit Rahmen (Pfosten, Leisten, Füllungen) – eine zweite, erhöhte Stufe dahinter wirkt wie ein zweiter Tresen.
- **Wagen/Handkarren:** Rad rund (Felge aus Balken, 6 Speichen, Nabe), Deichseln gerade und parallel, gerader Griff.

**Spiel-Anbindung eines Verbunds:**
- `WALKWAY_TO = [(cx, cy), …]` im Modul: Hofzellen, die Monster begehen dürfen. **cy zählt von Norden** (wie
  `entrance_grid`): Blender-Süden ist grid +y. Die Zeile des Eingangs ist `H-1-k`.
- Animationen (`with F.anim(name, 'sway', pivot, amp, period)`): Kran als *eine* Gruppe (Pfosten, Ausleger, Seil, Kiste,
  Pivot am Fuss), Banner, Torschild, Fahnen. Beleuchtete Fenster und Lampen laufen von selbst (Glow/Flicker).
- Neue Grundfläche: `building_definitions.dart` (gridW/gridH), Migration `supabase/migrations/…`, `building_roster.sql` per
  `flutter test test/gen_building_sql_test.dart`, Tests, danach Voll-Render (schreibt Art-Box/Anim/Entrance/Walkway).

**Arbeitsweise, die Rückfragen spart:**
- Ausschnitte des Users immer **in genau der Ansicht** vergrössern, die er zeigt (jedes Blatt hat 4 Kameras, ein Fehler
  erscheint oft nur in einer). Eine Stelle, die ich nicht sicher finde, benennen und nachfragen, statt eine andere zu „fixen".
- Vor jedem Render alle Anmerkungen einer Runde abarbeiten; nach dem Render die betroffenen Stellen im Zoom prüfen, nicht
  nur das Blatt. Ein Render des Blatts dauert ~5 Minuten – Rundenweise bündeln.
- Mehrere Kit-Änderungen wirken in anderen Gebäuden erst beim Neu-Render; neue Gebäude sollten die Kit-Parameter
  (`wstep`, `jstep`, `jskip_e`, `oh/oe`, `passage`, `base_only`) kennen.
- Perl-Mehrfachzeilen-Edits: immer mit `die`-Marke und danach `grep`/`sed` prüfen (ein Edit hat einmal einen `def`-Kopf gefressen).
