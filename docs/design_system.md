# Boddy Game – Design-System

Stand: 2026-12-24, nach dem UI-Durchgang (Adaptivität). Das Spiel läuft durchgehend im **Querformat** (Referenz 932×430, Pflicht bis 568×320). Der Look: Pixel-Schrift (Jersey 15), blau-teal Karten, goldene Primäraktion, Voxel-Icons.
Neue Screens benutzen nur die Bausteine unten. Keine eigenen Farben, Buttons, Eingabefelder, Spinner oder Tab-Leisten.

## 1. Dateien

| Datei | Inhalt |
|---|---|
| `lib/core/theme/ui_kit.dart` | **`UiPalette`** (alle Farben), `uiCard`, `sectionCard`, `sectionLabel`, `hairline`, `MenuScaffold`, `pushMenu`, `KitCloseButton`, `goldButton`/`menuButton` (Decorations) |
| `lib/core/theme/kit_buttons.dart` | `GoldButton`, `TileButton`, `GlyphButton`, `CountBadge` |
| `lib/core/theme/kit_inputs.dart` | `KitField`, `KitSpinner`, `KitReadout`, `KitTabs` |
| `lib/core/theme/ui_layout.dart` | **Layout-Skala**: `UiSpace` (Abstände), `UiBreak` (Breakpoints), `UiTouch` (Touch-Grössen), `KitHitBox`, `KitMinHeight`, `context.uiLowHeight` / `context.uiCompactWidth` (exportiert über `ui_kit.dart`) |
| `lib/core/theme/ui_theme.dart` | Typografie `Ui.title/value/label/dim`, Rundungen, `Ui.panel()` |
| `lib/core/theme/strategy_theme.dart` | `voxelButtonDecoration`, `PillBadge`, `RadialTimer` |
| `lib/core/theme/voxel_kit.dart` / `voxel_icons.dart` | `VoxelShape`, `VoxelBar`, `GameIcon`, `PixelIcon` |
| `lib/core/theme/ui_art.dart` | nur noch das Verzeichnis der HUD-Pixelglyphen (`UiArt.px`) |
| `lib/core/ui/snack.dart` | `context.snack(text, error:)`, die einzige Meldung (kein rohes `SnackBar`) |
| `lib/core/ui/game_text.dart` | `Text` mit Emoji-Unterstützung (`import … hide Text`) |
| `lib/features/creatures/widgets/` | Monster: `creature_card.dart`, `creature_family.dart`, `slot_kit.dart`, `versus_kit.dart`, `picker_stage.dart` |

## 2. Farben (`UiPalette`)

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

- **Screen:** `pushMenu(context, Seite())`; Seite = `MenuScaffold(title:, trailing: KitReadout('3 friends'), child: …)`. Inhalt in `uiCard` / `sectionCard`, im Querformat Zweispalter (Liste links, Detail rechts).
- **Buttons:** `GoldButton(label, onTap:, expand:, danger:, icon:, sub:)` für die eine Hauptaktion. `TileButton` für Sekundäres. `GlyphButton(Icons.x, gold:, danger:, badge:)` rund für kleine Zeilen-Aktionen. Deaktiviert = `onTap: null`, der Grund steht im Label. Standardhöhe 38 px (GoldButton, TileButton, GlyphButton, KitCloseButton; Touch-Ziel, seit 2026-11-26), Tabs 36 px. Kleiner nur, wo der Platz es erzwingt.
- **Auswahl vs. Aktion:** Gold-FÜLLUNG gibt es nur für die Primäraktion. Ein gewählter Tab, Filter oder Schalter (Tabs, Element-Filter, AUTO, Team-Pill) trägt `selectedTab()` (blaue Platte mit Goldkante) und `selectedTabInk` (helles Gold) als Schrift.
- **Eingaben:** `KitField(controller:, hint:, leading:, trailing:, keyboardType:, inputFormatters:, obscureText:, focusNode:, enabled:, numeric:, padX:)` (`numeric: true` = Zahlenfeld in Wert-Schrift, z. B. Mengen-Stepper). Slider: `KitSlider(value:, max:, onChanged:)` (Gold-Spur, eckiger Pixel-Daumen, 40 px Gestenhöhe; `onChanged: null` = gesperrt). Kein roher `TextField`/`Slider` mehr ausser dem Login-Feld (eigene Optik, bewusst). Spinner: `KitSpinner()`. Tabs: `KitTabs<T>(items:, value:, onChanged:, badges:, expand:, height: 36)` — `expand: true` für einen Zweier-Schalter über die ganze Breite (Login, Lairs). Grosse Bereichs-Tabs mit Statuszeile (Work/Housing, Breeding Hut/Hatchery, Sell/Exchange/Shop): `KitSegment(title:, sub:, icon:|emoji:, selected:, onTap:, stacked:, subWarn:, badge:)` in `Expanded`.
- **Dialoge:** `kitConfirm` / `kitPrompt` / `kitChoose` (kit_parts.dart) auf einer `uiCard`, Buttons aus dem Kit (Höhe 38). `confirmDialog` (social_actions.dart) ist nur noch ein Alias auf `kitConfirm`. Was sich nicht rückgängig machen lässt (Löschen, Verlassen, Entfernen, Intro überspringen) bekommt `danger: true`. Dialog- und Sheet-Titel: `UiHeading(title:, large: true)` (18 px, normale Schreibung); ohne `large` ist `UiHeading` eine Abschnittsüberschrift (13 px Versalien).
- **Trading-Card-Drehung:** `FlipCard(front:, back: (ctx) => …, flipped:)` (common/widgets/flip_card.dart) — Rückseite lazy, nicht gespiegelt, `RepaintBoundary`. Nie zwei Bedeutungen auf einem Tap: eine Karte, die schon eine Tap-Aktion hat, dreht über einen eigenen Knopf. Eingesetzt bei `EnemyCard` (Tap = drehen; Rückseite: "Beat it with", "It hits hard", Werte, Attacken).
- **Meldungen:** `context.snack('Text', error: true)`.
- **Icons:** `PixelIcon(Icons.x)` oder `GameIcon('key')`. Jedes Material-Icon wird in `voxel_icons.dart` einem Pixel-Icon zugeordnet; neues Icon = Zeile in `_iconKeys` + Datei in `assets/images/icons/`.
- **Monster:** `CreatureCard` (Kachel, feste Breite `kMonsterTileWidth`), `CreatureAvatar` (klein), `SockelAvatar` (Kampf), Picker über `PickerStage`.
- **Balken:** `VoxelBar`, HP-Farbe `creatureHpColor`.

## 3a. Layout-Skala und Adaptivität (seit 2026-12-24)

- **Abstände** nur aus `UiSpace`: 2 · 4 · 6 · 8 · 12 · 16 · 24.
- **Breakpoints** (`UiBreak`), immer auf den VERFÜGBAREN Platz (`LayoutBuilder`), nie auf Gerätenamen: kompakt < 700 Breite, weit > 1000 Breite, niedrig < 360 Höhe. `MenuScaffold` schrumpft auf niedriger Höhe Kopf, Ränder und Haarlinie selbst.
- **Seitenkörper** liegen in `KitMinHeight` (in `MenuScaffold` eingebaut): unter 240 px Körperhöhe (wächst mit der Textskala) scrollt die Seite, statt ihre `Expanded`-Teile zu quetschen. Eigene Spalten in fester Höhe: `KitMinHeight(minHeight: …)` darum.
- **Kopfzeile:** der Titel behält mindestens 96 px (oder seine ganze Breite), `trailing`/`center` schrumpfen per `FittedBox`, nie über den Titel oder das Schliessen-Kreuz.
- **Touch:** sichtbar 38 px (`UiTouch.button`), Trefferfläche mind. 44 px (`UiTouch.min`) — `Pressable` (und damit jeder Kit-Knopf) legt eine `KitHitBox` um sich, die knappe Fehltreffer auf den Knopf zieht, ohne Layout zu ändern. Auf 568×320 nie unter 40 (`UiTouch.minLow`).
- **Kartenhöhen** als Untergrenze (`constraints: BoxConstraints(minHeight:)`), nicht als feste `height:`; Zeilen mit `stretch` über `IntrinsicHeight`.
- **Lange Namen** in engen Kacheln: `FitText` (schrumpft bis 65 %, dann Ellipse) statt `FittedBox` (das schrumpft unlesbar klein).
- **Dialoge:** `kitDialogShell` (kit_parts.dart) ist die eine Hülle: Breite gedeckelt (320), Rand 16/8 auf niedriger Höhe, Text scrollt, Knöpfe bleiben angepinnt sichtbar.
- **HUD:** unter 760 px Breite fällt die Raten-Zeile (+x/h) der Ressourcen-Zellen weg, die Warnfarbe wandert auf die Zahl.
- **Textskala:** `VoxelTextScaler` (main.dart) setzt app-weit Faktor 1,12 und hebt alles auf mind. 13 px; die System-Schriftgrösse wird bewusst NICHT übernommen. Der Smoke-Test prüft 1,3× trotzdem als weiche Stufe.
- **Prüfen:** `test/ui_responsive_smoke_test.dart` pumpt jede Hauptseite und jeden Dialog in 932×430 · 844×390 · 740×360 · 667×375 · 568×320 · Notch 44 · Text 1,3 und schlägt bei jedem Layout-Fehler fehl (`SMOKE_OUT=<ordner>` schreibt PNGs + problems.txt). Neue Seiten dort eintragen.
- **Seiten mit Seitenspalte** (Gilde, Arena): Die Seite misst ihre EIGENE Breite per `LayoutBuilder` (nicht die des Bildschirms, denn Social teilt sie mit der Konversationsliste). Gilde: unter 700 wird die Schiene zur Icon-Leiste (`RailItem(compact: true)`, 52 px, Tooltip, 40 px hoch), Seitenspalten schrumpfen auf 72 % (`_side`), Kopfzeilen sind `Wrap`. Arena: unter 520 px Breite stapelt der Kopf, Gegnerzeilen zeigen keine Monster-Miniaturen. Kopfzeilen mit Chips: `Wrap` oder `Flexible`, `gChip` kürzt selbst (Ellipse).
- **Zwei Spalten mit `Spacer`** (Gründen, Verwalten, Leihbörse): die Spalte in `KitMinHeight(minHeight: …)`, sonst Overflow auf niedriger Höhe.
- **Smoke-Test-Daten** für Seiten ohne Server: `test/ui_smoke_seeds.dart` (Arena-, Gilden-Seeds). Neue Seiten mit `@visibleForTesting`-Seed dort anschliessen.

## 4. Typografie

Jersey 15 für alles (eine Schrift, keine Fett-Schnitte). `Ui.title(size)`, `Ui.value(size)`, `Ui.label(size)`, `Ui.dim(size)`. Nicht kleiner als 10, Zähler/Badges/Bildunterschriften 11. Titel: Menüseite 21, Dialog/Sheet 18. Lange Namen: `ellipsis` oder `FittedBox`.

## 5. Regeln

1. Querformat 932×430 planen, bis 568×320 prüfen (Smoke-Test, Abschnitt 3a).
2. Eine Primäraktion pro Karte; Pills/Medaillons sind immer klickbar.
3. Farben nur aus `UiPalette`. Neue Farbe = neues Token dort. **Auf Gold (und Koralle, hellem Akzent) immer dunkle Schrift**: `UiPalette.ink` bzw. `goldButtonInk()` — Weiss auf Gold misst ca. 1,9:1. Gilt auch für ausgewählte Tabs/Pills (`on ? UiPalette.ink : UiPalette.text`).
3a. Grosse Zahlen über `shortNumber`/`shortNumberAbove` (core/ui/number_format.dart), nie roh `toStringAsFixed(0)`. Spielertexte nennen keine Migrationen/Rohfehler (`$e`): gefangene Fehler laufen durch `friendlyError(e, where:, action:)` (core/ui/friendly_error.dart).
3b. "Etwas ist fertig" bekommt einen `CountBadge` am Knopf, der dorthin führt (z. B. gelandete Hunts am Expedition-Knopf, schlüpfbereite Eier am Hatchery-Tab).
3c. Jersey 15 hat KEINE Pfeile/Häkchen/Sterne (→ ← ↑ ↓ ▸ ▾ ▲ ▼ ✓ ✕ ★ ↻): diese Zeichen laufen über `game_text.dart` als Pixel-Icons (`kEmojiToIcon`, Quelle `tool/icons/icons_extra.js`). Neues Symbol = Eintrag dort, nie ein rohes `Icon(Icons.x)` (Material-Font) — immer `PixelIcon`.
4. Keine Material-Buttons, `SnackBar`, `AlertDialog`, `TabBar`, kein eigenes `TextField`-Styling.
5. `Row` mit `crossAxisAlignment.stretch` in einer Liste: `IntrinsicHeight` verwenden.
6. Painter nie mit unendlicher Breite; für Löcher `saveLayer` + `BlendMode.clear`, nicht `Path.combine(difference)` (Flutter-Web-Fehler).
7. Tests: leere UND gefüllte Zustände; Bilder brauchen `precacheImage` in `runAsync`.
8. Visuell prüfen: `flutter run -d web-server` + Playwright, Klick-Koordinaten in CSS-Pixeln.
