# Offene Maengel (Audit 2026-11-24, ehrliche Sicht auf die neuesten Renders)

Bilder: docs/renders/monsters/turtle_v66/cmp_s0..2.png, docs/renders/monsters/shadowcat_v195/cmp_s0..2.png (+ alle_stufen.png).
DoD: docs/qa/turtle_shadowcat_dod.md. Bei beiden Monstern keine Animation/Bake/Integration (Gate D/E offen).

## Schildkroete (turtle.py), Gesamt ~55 % (Stufe 1 ~65, Stufe 2 ~58, Stufe 3 ~42)
Prioritaet hoch
1. Stufe 3: Sheet = dunkle olive Haut, grosser eckiger Kopf mit Schuppenrelief, Beine dicke gestufte Bloecke mit hellen Krallen. Unser Kopf ist ein glatter gruener Block, Beine duenne Staender. Panzer: Sheet = breite, flache, runde Kuppel dicht mit Moos bedeckt + Rindenstueck; unserer ein hoher Terrassenkegel ("Hochzeitstorte"), Moos zu gleichmaessig. Farne im Sheet gross, dicht, dunkel quer ueber den Ruecken; unsere kleiner/heller. Side/Back-IoU .77/.79 (< .85-Soll).
   Widerspruch klaeren: User-Regel "Stufe-3-Haut = Stufe-1/2-Gruen" vs. Sheet (olive, dunkel) - nochmal beim User absichern.
2. Alle Stufen: unser Voxelraster ist feiner/unruhiger als im Sheet (Sheet = klare grosse Bloecke, glatte Flaechen); Panzer zeigt Treppen-/Schichtstreifen, Plattenoberseiten nicht sauber lesbar. Panzer Stufe 1/2 niedriger und dunkler als im Sheet (Sheet: runde hohe Kuppel, hellere Plattenkanten).
3. Stufe 1/2: Flossen im Sheet glatt, breit, nach aussen-unten gefaechert; unsere gestreift geschichtet und zu dick; Hinterflossen im Back-View als Spitzen, Sheet: runde Paddel + kleiner Schwanz. Kopf im Sheet runder/groesser.
4. Stufe 2 Moos: Sheet = zusammenhaengende Flecken auf Plattenoberseiten + dunkle duenne Sprossen; unsere Flecken klein/verstreut.
Prioritaet mittel
5. Augen pruefen (Phoenix-Rezept komplett, max 1 Highlight-Voxel): in Front kaum lesbar.
6. Ground-/Nahtcheck statisch nicht dokumentiert (zmin im Render-Log ausgeben).
7. Optimierer-Falle: hohe IoU durch Geometrie-Kompromisse - Handarbeit (Kopf, Beine, Plattenoberseiten) + visuelle Note statt nur IoU.
Danach: Animation (3 verschiedene Idles, Kampf, Lauf), Gates, Bake, Spezies/SQL.

## Shadowcat (shadowcat.py), Gesamt ~60 % (Stufe 1 ~72, Stufe 2 ~58, Stufe 3 ~52)
Prioritaet hoch
1. Stufe 3 Loewe: Sheet = violette Maehne + breite Schweifflamme (Back: breit, rechte Haelfte). Unser Flammenband liest sich als Stacheln/Fluegel; Front zeigt vier Kristallspitzen wie Fluegel; Kopf zu klein/rund, Koerper duenner als die massige Brust im Sheet; Schweifflamme zu klein/schmal (Back: schmaler Streifen statt Sichel). User-Entscheidung klaeren: Maehne wieder sheet-getreu oder Flammen-Ersatz bewusst abnehmen.
2. Stufe 2 Luchs: Ohren rund/baerenartig, Sheet = hohe spitze Dreiecksohren mit violetter Innenseite (User wollte "zwischen S1 und S2", Front wirkt aktuell Teddy). Koerper im Sheet laenger/tiefer, Beine laenger; Rueckenflammen im Sheet gross, wellig (3-4 Zungen), Schweifflamme geschwungener Wisp; unsere Rueckenflamme ein flaches Band, Schweifflamme Teardrop.
3. Stufe 1 Kaetzchen: Kopf im Sheet breiter, Augen = grosse runde violette Scheiben; unsere Augen = grosse cremefarbene Flaechen, wirken wie Brille. Ohren im Sheet gross rund-spitz, unsere klein. Beine im Sheet dick und gerade, unsere duenn.
4. Augen: Phoenix-Rezept bleibt Pflicht; weisser Patch ist im Verhaeltnis zum dunklen Auge zu gross (Blickrichtung geht verloren) - Proportion anpassen, nicht Rezept aendern. Max 1 Highlight-Voxel pruefen.
Prioritaet mittel
5. Messung: shadowcat_measure.py Score ~.5 (Sheet-Aura verfaelscht) - Aura maskieren, IoU je Ansicht ausweisen.
6. Render-Falle: immer Stufen 0,1,2 zusammen; "UNION LOST PARTS" im Log = Fehler.
Danach: Animation (3 Idles, Kampf, Lauf), Ground/Seam-Gates, Bake, Wiring (id 'nightblade', SQL).
