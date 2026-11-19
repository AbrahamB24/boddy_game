# Boddy Game – Design-System

Stand: 2026-11-19. Gilt für alle Screens. Das Spiel läuft **durchgehend im Querformat** (Referenz 932×430, geprüft bis 800×360).
Neue Screens verwenden ausschliesslich die unten genannten Bausteine – keine eigenen Farben, Rahmen oder Buttons pro Screen.

## 1. Grundprinzip

- Die Voxel-Spielwelt steht im Vordergrund. Das UI ist eine Spielfigur-Fassung aus denselben Materialien wie die Gebäude: Holz, Putz, Ziegel, Eisen, Gold.
- Jede Information hat eine Ebene: Karte (Fläche) → Abschnittstitel (flach, nie als Pill) → Inhalt. **Pills und Medaillons sind immer anklickbar.**
- Kein Scrollen für Kerninhalte. Reicht der Platz nicht, wird die Detailebene ein Dialog, Sheet oder Tab.
- Meldungen/Snackbars sind app-weit absichtlich abgeschaltet (`core/ui/snack.dart`). Erklärungen stehen am Element selbst (z. B. grauer Button mit Grund).

## 2. Dateien und Zuständigkeiten

| Datei | Inhalt |
|---|---|
| `lib/core/theme/cream_kit.dart` | **Hauptkit.** `CreamPalette`, `creamCard`, `sectionCard`, `sectionLabel`, `hairline`, `MenuScaffold`, `pushMenu`, `KitCloseButton`, `EmptySeat`, `kBoxInk*` |
| `lib/core/theme/ui_art.dart` | Gerenderte Chrome-Teile: `UiBar`, `UiBoard`, `UiGround`, `UiFrame`, `IronButton`, `WoodMedal`, `CompassButton`, `EnergyEmblem`, `UiBell` |
| `lib/core/theme/fachwerk.dart` | Fachwerk-Material: `TimberPlate`, `RoofTileStrip`, `StoneCourseStrip`, `FiligreeFrame` |
| `lib/core/theme/strategy_theme.dart` | `Strategy`-Farben, `ChunkyButton`, `PillBadge`, `GemBadge`, `ChunkyBar`, `SelectChip`, `RadialTimer`, `StrategyScaffold` |
| `lib/core/theme/foe_theme.dart` | Rundungen, Tap-Ziel, Typo-Helfer (`FoE.title/value/label/dim`) |
| `lib/core/theme/voxel_kit.dart` / `voxel_icons.dart` | `VoxelShape`, `VoxelBar`, `GameIcon`, `PixelIcon` (Voxel-Icons) |
| `lib/core/ui/game_text.dart` | `Text` mit Emoji-Unterstützung (immer statt `material.Text` importieren: `hide Text`) |
| `lib/features/creatures/widgets/` | Monster-Familie: `creature_card.dart` (Kachel), `creature_family.dart` (`CreatureAvatar`, `SockelAvatar`), `slot_kit.dart`, `versus_kit.dart`, `picker_stage` |

## 3. Design-Tokens

### Farben (`CreamPalette`)
| Token | Wert | Verwendung |
|---|---|---|
| `paperTop` / `paperBottom` | `#244B52` / `#1F434B` | Kartenfläche |
| `tileTop` / `tileBottom` | `#35656E` / `#2E5B63` | kleine Kacheln auf Karten |
| `groundTop` / `groundBottom` | `#3A6A73` / `#0B252A` | Screen-Hintergrund (`kMenuGround`) |
| `tan` / `tanShadow` | `#5F9AA3` / `#0B252A` | Karten-Rand / harter Schatten |
| `accent` | `#A9C9CC` | Sekundärtext, Linien |
| `ink` | `#0D292F` | Text auf hellen Flächen |
| `gold` / `goldDeep` / `goldInk` | `#EBB752` / `#A0762A` / `#F0D08A` | Primäraktion, Hervorhebung |
| `better` | `#4AE08F` | besser / verfügbar |
| `warn` | `#FF8A5C` | fehlt / Problem |
| `dim` | `#0B252A` @ 62 % | Abdunkelung hinter Dialogen |
| `lockedTop/Bottom` | `#395B5F` / `#305056` | gesperrt |

Text auf Karten: `kBoxInk` (`#EBF5F5`), `kBoxInkSoft` (92 %), `kBoxInkFaint` (72 %).
Elementfarben kommen aus `ElementType.color` (Monster-Hintergründe, Primärbutton im Starter-Picker).

### Rundung, Abstand, Tap-Fläche
- `FoE.radius` 16, `FoE.radiusSmall` 11, Voxel-Ecken über `vr(...)` / `VoxelShape`.
- Mindest-Tap-Ziel `FoE.tapTarget` = 48 dp.
- Kartenabstand im Querformat: 8–12 dp; Text innerhalb Karten 10–12 dp.

### Typografie
- Pixel-Schrift, vier Stufen über `FoE.title(size)`, `FoE.value(size)`, `FoE.label(size)`, `FoE.dim(size)`.
- Titel 13–14, Werte 12–13, Labels 10–11 (Grossbuchstaben für Abschnittstitel), Gedimmt 10.
- Kein Text kleiner als 10 dp. Lange Namen: `FittedBox` oder `overflow: ellipsis`, nie umbrechen lassen, wenn die Zeilenhöhe fix ist.

### Schatten und Tiefe
- Karten: harter Schatten (`tanShadow`), kein weicher Blur.
- Buttons: 3 px harte Unterkante. Gedrückt = Kante verschwindet.

### Animation
- Dezent: Press-Feedback (`core/ui/pressable.dart`), Atmen/Idle der Monster, Glocke, Energie-Füllung.
- `Feel.*` (`core/ui/feel.dart`) für Ton/Haptik bei Ereignissen (fanfare, alert).

## 4. Komponenten

### Screen-Gerüst
```dart
pushMenu(context, const MeineSeite());           // immer so öffnen
MenuScaffold(title: 'Titel', trailing: readout, child: ...)
```
- Titelkarte mit goldenem Schliessen-/Zurück-Knopf (`KitCloseButton`, Pfeil wenn über anderem Menü geöffnet).
- Inhalt in `creamCard` / `sectionCard`; Zweispalter im Querformat (Liste links, Detail rechts) ist das Standardmuster.
- `showHeader: false` nur, wenn es nichts zum Zurückgehen gibt (Starterwahl).

### Karten
- `creamCard` – Fläche. `sectionCard(title, child)` – Karte mit **flachem** Titel + Haarlinie. `raisedTile` – kleine helle Kachel.
- `hairline` / `vHairline` – Trenner. `sectionLabel` – Abschnittstitel mit Glyph.

### Buttons
- **Primär:** `goldButton({active})` (liefert eine `Decoration`: gold, dunkle Schrift; auf `Container`/`Pressable` setzen). Ein Primärbutton pro Karte, Preis/Grund steht im Button.
- **Deaktiviert:** grau mit Begründung im Label ("Win battle 1 first", "Catch a monster first").
- **Rund/Medaillon:** `IronButton`, `WoodMedal` für Werkzeuge in der Kopfzeile (Suche, Filter, Sortierung).
- **Hauptmenü-Dock:** `QuickRail` / `QuickDock` (`settlement/widgets/quick_pad.dart`), Kacheln mit Voxel-Icon + Name.

### Ressourcen- und Statusanzeigen
- Kopfband: Ressourcenzellen (Icon, Menge, +pro Stunde, Füllbalken), Energie-Batterie in der Mitte, Gold, Wohnraum, Idle.
- Balken: `VoxelBar` / `ChunkyBar`. HP-Farbe über `creatureHpColor` (cyan → amber < 60 % → coral < 30 %).
- Warnung nur mit `CreamPalette.warn`, Erfolg mit `better`.

### Monster
- **Kachel** `CreatureCard`: Elementfuss, Monster 1.12× Kachelbreite, Name+Geschlecht, "Lv n ⚡Kraft", Rarität, HP-Rand unten. Feste Grösse `kMonsterTileWidth` = 96, nie aus der Bildschirmbreite ableiten.
- **Klein:** `CreatureAvatar` (gleiche Form in jeder Grösse). **Kampf:** `SockelAvatar` (Podest, HP als Rand).
- Zusatzwerte nur über `extras: [TileValue(...)]` (max. 3).
- Auswahl-Screens: `PickerStage` / `PickerDetailPanel` (erst Vorschau, dann bestätigen).

### Dialoge und Sheets
- Dialoge sind creamCards über der abgedunkelten Karte (`dim`), ohne eigene Platte.
- Eigenständige Screens bleiben eigene, undurchsichtige Screens (kein Dialog über Menü, wenn es ein ganzer Screen ist).
- Bestätigung zerstörerischer Aktionen: `confirmDialog` (`social_actions.dart`); "Reset" verlangt getipptes `RESET`.

### Icons
- Voxel-Icons über `GameIcon` (`voxel_icons.dart`), Quelle `assets/images/icons/*.webp`, Pipeline in `tool/icons`.
- Kein Material-Icon im sichtbaren Spiel-UI, ausser Dev-Mode.

## 5. Regeln für neue Screens

1. Querformat 932×430 planen, bei 800×360 prüfen. Höhen nie als Bruchteil der alten Hochformat-Höhe.
2. `MenuScaffold` + `pushMenu`; Inhalt in `creamCard`/`sectionCard`.
3. Farben nur aus `CreamPalette`/`kBoxInk*`/Elementfarben. Kein `Colors.blue` o. ä. (aktuell ~50 Dateien enthalten noch Roh-`Color(0x…)`, grösstenteils Painter/Effekte).
4. Eine Primäraktion, deaktivierte Zustände begründen.
5. Listen aus fixen Kacheln: `GridView.builder` mit `monsterTileGridDelegate`.
6. `Row` mit `CrossAxisAlignment.stretch` in einer scrollbaren Liste immer in `IntrinsicHeight` einwickeln (bekannter Absturz bei unbegrenzter Höhe).
7. Painter nie mit unendlicher Breite zeichnen lassen; für Löcher `saveLayer` + `BlendMode.clear`, kein `Path.combine(difference)` (Flutter-Web-Fehler).
8. Tests: leere UND gefüllte Zustände seeden; Bilder brauchen `UiArt.precache` innerhalb `runAsync`.
9. Visuell prüfen mit Playwright gegen `flutter run -d web-server` (Klick-Koordinaten in CSS-Pixeln).
