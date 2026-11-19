# Boddy Game – Design-System

Stand: 2026-11-19, nach der Vereinheitlichung. Das Spiel läuft durchgehend im **Querformat** (Referenz 932×430, geprüft bis 800×360). Der Look: Pixel-Schrift (Jersey 15), blau-teal Karten, goldene Primäraktion, Voxel-Icons.
Neue Screens benutzen nur die Bausteine unten. Keine eigenen Farben, Buttons, Eingabefelder, Spinner oder Tab-Leisten.

## 1. Dateien

| Datei | Inhalt |
|---|---|
| `lib/core/theme/cream_kit.dart` | **`CreamPalette`** (alle Farben), `creamCard`, `sectionCard`, `sectionLabel`, `hairline`, `MenuScaffold`, `pushMenu`, `KitCloseButton`, `goldButton`/`menuButton` (Decorations) |
| `lib/core/theme/kit_buttons.dart` | `GoldButton`, `TileButton`, `GlyphButton`, `CountBadge` |
| `lib/core/theme/kit_inputs.dart` | `KitField`, `KitSpinner`, `KitReadout`, `KitTabs` |
| `lib/core/theme/foe_theme.dart` | Typografie `FoE.title/value/label/dim`, Rundungen, `FoE.panel()` |
| `lib/core/theme/strategy_theme.dart` | `voxelButtonDecoration`, `PillBadge`, `RadialTimer` |
| `lib/core/theme/voxel_kit.dart` / `voxel_icons.dart` | `VoxelShape`, `VoxelBar`, `GameIcon`, `PixelIcon` |
| `lib/core/theme/ui_art.dart` | nur noch das Verzeichnis der HUD-Pixelglyphen (`UiArt.px`) |
| `lib/core/ui/snack.dart` | `context.snack(text, error:)`, die einzige Meldung (kein rohes `SnackBar`) |
| `lib/core/ui/game_text.dart` | `Text` mit Emoji-Unterstützung (`import … hide Text`) |
| `lib/features/creatures/widgets/` | Monster: `creature_card.dart`, `creature_family.dart`, `slot_kit.dart`, `versus_kit.dart`, `picker_stage.dart` |

## 2. Farben (`CreamPalette`)

| Token | Wert | Verwendung |
|---|---|---|
| `paperTop` / `paperBottom` | `#244B52` / `#1F434B` | Kartenfläche |
| `tileTop` / `tileBottom` | `#35656E` / `#2E5B63` | Kacheln auf Karten |
| `groundTop` / `groundBottom` | `#3A6A73` / `#0B252A` | Screen-Hintergrund |
| `well` | `#18383E` | eingelassene Fläche (Balken, Bildfenster) |
| `tan` / `tanShadow` | `#5F9AA3` / `#0B252A` | Linien / harter Schatten |
| `text` / `textSoft` / `textFaint` | `#EBF5F5` voll / 92 % / 72 % | Text auf Karten |
| `ink` | `#0D292F` | Text auf Gold |
| `gold` / `goldDeep` / `goldInk` | `#EBB752` / `#A0762A` / `#F0D08A` | Primäraktion / Gold als Schrift |
| `better` / `warn` / `warnDeep` | `#4AE08F` / `#FF8A5C` / `#7A2E15` | gut / Warnung / Warn-Schatten |
| `hairline` | `#EBF5F5` @ 20 % | Haarlinie |
| `lockedTop/Bottom` | `#395B5F` / `#305056` | gesperrt |

Elementfarben (Monster) kommen aus `ElementType.color`. Keine `Colors.red/blue/…`, keine braunen/orangen Rohwerte.

## 3. Bausteine

- **Screen:** `pushMenu(context, Seite())`; Seite = `MenuScaffold(title:, trailing: KitReadout('3 friends'), child: …)`. Inhalt in `creamCard` / `sectionCard`, im Querformat Zweispalter (Liste links, Detail rechts).
- **Buttons:** `GoldButton('Label', onTap:, expand:, danger:)` für die eine Hauptaktion. `TileButton` für Sekundäres. `GlyphButton(Icons.x, gold:, badge:)` rund für kleine Zeilen-Aktionen. Deaktiviert = `onTap: null`, der Grund steht im Label.
- **Eingaben:** `KitField(controller:, hint:, leading:)`. Spinner: `KitSpinner()`. Tabs: `KitTabs<T>(items:, value:, onChanged:, badges:)`.
- **Dialoge:** `parchmentConfirm` / `parchmentPrompt` / `parchmentChoose` (parchment_kit.dart) auf einer `creamCard`, Buttons aus dem Kit.
- **Meldungen:** `context.snack('Text', error: true)`.
- **Icons:** `PixelIcon(Icons.x)` oder `GameIcon('key')`. Jedes Material-Icon wird in `voxel_icons.dart` einem Pixel-Icon zugeordnet; neues Icon = Zeile in `_iconKeys` + Datei in `assets/images/icons/`.
- **Monster:** `CreatureCard` (Kachel, feste Breite `kMonsterTileWidth`), `CreatureAvatar` (klein), `SockelAvatar` (Kampf), Picker über `PickerStage`.
- **Balken:** `VoxelBar`, HP-Farbe `creatureHpColor`.

## 4. Typografie

Jersey 15 für alles (eine Schrift, keine Fett-Schnitte). `FoE.title(size)`, `FoE.value(size)`, `FoE.label(size)`, `FoE.dim(size)`. Nicht kleiner als 10. Lange Namen: `ellipsis` oder `FittedBox`.

## 5. Regeln

1. Querformat 932×430 planen, bei 800×360 prüfen.
2. Eine Primäraktion pro Karte; Pills/Medaillons sind immer klickbar.
3. Farben nur aus `CreamPalette`. Neue Farbe = neues Token dort.
4. Keine Material-Buttons, `SnackBar`, `AlertDialog`, `TabBar`, kein eigenes `TextField`-Styling.
5. `Row` mit `crossAxisAlignment.stretch` in einer Liste: `IntrinsicHeight` verwenden.
6. Painter nie mit unendlicher Breite; für Löcher `saveLayer` + `BlendMode.clear`, nicht `Path.combine(difference)` (Flutter-Web-Fehler).
7. Tests: leere UND gefüllte Zustände; Bilder brauchen `precacheImage` in `runAsync`.
8. Visuell prüfen: `flutter run -d web-server` + Playwright, Klick-Koordinaten in CSS-Pixeln.
