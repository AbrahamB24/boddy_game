# UI-Rest-Liste 2026-12-25 (Folge zu 2026-12-24)

Fortsetzung von `docs/qa/ui/2026-12-24/inventar.md`. Neu in den Responsive-Smoke-Test aufgenommen (`test/ui_smoke_seeds.dart` liefert die Server-losen Daten):

| Oberfläche | Datei | Befund (vorher) | Fix | Status |
|---|---|---|---|---|
| Arena-Tab (Social) | features/arena/arena_pane.dart | Rechte Spalte nur ~250 px bei 568: Kopf, Gegnerzeilen (Zeile 284/385/408) liefen bis 135 px über, ab 740x360 | `LayoutBuilder` im Pane, unter 520 px: Kopf gestapelt, Gegnerzeile ohne Miniaturen, Rang-Chip in FittedBox | behoben |
| Arena leer | dto. | Kopf (284) bei 667/568 | dto. | behoben |
| Gilde Übersicht | features/guild/guild_screen.dart | Titelzeile "Level + Chip" (1577) ab 740x360 | Chip in Flexible, Rail kompakt | behoben |
| Gilde Turm | dto. | Kopf, Marken-/Knopfzeile, 4 Belohnungskacheln (792/831/879) ab 740 | Wrap, Pips in FittedBox, Kacheln Expanded, Seitenspalte 72 % | behoben |
| Gilde Mitglieder | dto. | Zeilen und Detailspalte bei 568 | Seitenspalte 72 %, Rail kompakt | behoben |
| Gilde Chat | dto. | Namenszeile der Nachricht, Mitgliederspalte | Flexible+Ellipse, Seitenspalte 72 % | behoben |
| Gilde Hilfe | dto. | Kachelzeile 568, Knopf 28 hoch | Flexible, Knopf 36, Kachelhöhe 120 | behoben |
| Gilde Brett (Leihbörse) | dto. | Zeile + "Yours"-Kachel bei 667/568 (bis 51 px unten) | kleineres Bild kompakt, Chip Flexible, KitMinHeight | behoben |
| Gilde Boss | dto. | Kopf-, Fuss- und Listenzeile (bis 218 px) ab 740 | Wrap, Seitenspalte 72 %, kurze Titel | behoben |
| Gilde Anfragen | dto. | Zeile bei 568 | Avatar 30 kompakt, rechte Kachel entfällt (steht unter Verwalten) | behoben |
| Gilde Verwalten | dto. | 24–37 px unten ab 740x360 | KitMinHeight, Kronen-Kachel 72 % | behoben |
| Gilde ohne Gilde | dto. | Zeile 607 bei 568 | Stufe/Mitglieder in Untertitel, Spalte entfällt kompakt | behoben |
| Gilde gründen | dto. | bis 58 px unten, ab 844x390 | linke Spalte in KitMinHeight | behoben |
| Gilden-Schiene | features/guild/guild_kit.dart | Schiene 168 px fest, 30 px hoch | `RailItem(compact)`: Icons, 52 px, 40 px hoch, Tooltip; normal 34 | behoben |
| Gilde Hilfe-Knopf | features/guild/guild_help.dart | handgebauter Knopf mit Roh-TextStyle | GoldButton/TileButton | behoben |
| Heldenersteller | features/avatar/hero_creator_screen.dart | handgebauter "Use hero"-Knopf, Roh-TextStyle | GoldButton, Ui.label | behoben |
| FX-Lab (Dev) | features/dev/fx_lab_screen.dart | 18 px Overflow bei 568 | Wrap | behoben |
| ResetPasswordScreen, IntroCardPanel | auth / onboarding | nicht im Smoke-Test | Fälle ergänzt | geprüft |

Bewusst nicht im Smoke-Test (private Klassen, nur über Taps erreichbar): _TeamPickerScreen, _MovePickerScreen, _AmountDialog, _NameDialog, _ResetDialog, SettlementScreen (HUD, braucht Karte/Assets). Im Pass 2026-12-24 live geprüft.
