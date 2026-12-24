# UI-Inventar 2026-12-24 (UI-Perfectionist)

Arbeitsliste und Beleg des UI-Durchgangs. Jede UI-Oberfläche aus `lib/` (ohne `dev/`, Vorschau- und Review-Werkzeuge), gewonnen per Grep über `class *Screen|Sheet|Dialog|Panel|Pane|Card|…` und `showDialog|showModalBottomSheet|pushMenu|kitConfirm|…`. Status: **behoben** (Befund gefixt, Smoke-Test grün), **geprüft** (im Smoke-Test und/oder live ohne Befund), **offen** (Rückfrage/zu gross für diesen Durchgang).

Prüfmittel: `test/ui_responsive_smoke_test.dart` (Viewport-Matrix 932x430, 844x390, 740x360, 667x375, 568x320, 844x390+Notch 44, 667x375 und 568x320 mit Text x1,3; befüllter Zustand aus `test/ui_smoke_fixture.dart`: 14 Monster, Name mit 34 Zeichen, Holz 1 234 567, 11 Gebäude, 1 Baustelle) plus Live-Screenshots (Playwright, Wegwerf-Account) in diesem Ordner.

## 1. Oberflächen

| Datei | Oberfläche | Auslöser | Zustände | Status | Befunde |
|---|---|---|---|---|---|
| auth/auth_screens.dart | LoginScreen / Register | App-Start ohne Sitzung | leer, Eingabe, Fehler | behoben | Unter 720 px stapelte sich das Formular UNTER Logo+Burg → auf 568x320 unsichtbar; jetzt immer nebeneinander, Marke kompakt, Burg in 3 festen Grössen. Passwort-Auge war Material-Icon (leeres Kästchen) → PixelIcon + 44-px-Trefferfläche. Live + Smoke-Matrix |
| auth/auth_screens.dart | _ResetDialog, ResetPasswordScreen | "Forgot password?" | leer, gesendet, Fehler | geprüft | gleiche Hülle wie Login (AuthShell); roher Auth-Fehlertext "Missing email or phone." → offen (Text von Supabase) |
| settlement/settlement_screen.dart | Ladescreen | App-Start | laden | behoben | Statuszeile kontrastarm auf Holz → dunkle Platte (well 0.82); Lücke über Balken an Höhe gekoppelt. Live 568/667/932 |
| settlement/settlement_screen.dart | Fehlerzustand Siedlung | Laden scheitert | Fehler | behoben | zeigte rohes e.toString() → friendlyError + VoxelGround |
| settlement/settlement_screen.dart | HUD (Ressourcen-Zellen, Energie) | Hauptscreen | normal, Warnung (über Kappe), viele Stellen | behoben | Unter 760 px Breite unlesbare Mini-Ratenzeile (+x/h, "over 500") → fällt weg, Warnfarbe wandert auf die Zahl. Live vorher/nachher 568/667/932 |
| settlement/widgets/quick_pad.dart | QuickDock | Hauptscreen rechts | Badges | geprüft | live 568/667/932: Knöpfe 38 px, nicht unter Notch |
| settlement/widgets/building_carousel.dart | Baumenü-Karussell, _TrayCard, _CarouselCard | Build-Knopf | leer, gesperrt, Umbaumodus | geprüft | Smoke-Matrix (build_carousel, ohne Karte gepumpt); nur Text ×1,3: 25 px (weich) |
| settlement/widgets/settlement_map.dart | Karte, _LifeOverlay, _SleepOverlay, Bestätigungen | Hauptscreen | Tag/Nacht, Bauen | geprüft | Overlays ohne Text; Bestätigungen über kitConfirm (zentral behoben) |
| settlement/widgets/day_night.dart | DayNightOverlay | Hauptscreen | Tag/Nacht | geprüft | keine Bedienelemente |
| settlement/widgets/kit_sheet.dart | KitSheet | diverse Sheets | - | geprüft | Baustein; Höhe begrenzt, scrollt |
| settlement/sheets/building_detail_dialog.dart | Gebäude-Detail (Castle, Hospital, Workshop, Baustelle) | Tap auf Gebäude | fertig, Baustelle, pausiert, ohne Strasse, Tutorial | behoben | 568x320: Effekte-Karte 5 px Überlauf, Upgrade-Leiste unter dem Bildschirmrand → Effekte immer scrollbar (ScrollCue nur bei Bedarf), auf niedriger Höhe Kunst-Aufstieg 20 statt 56, Mittelzeile min 100, Rand 6. Lagerkachel minHeight statt fester Höhe. Smoke-Matrix |
| settlement/sheets/building_upgrade_sheet.dart | Upgrade-Vorschau | Upgrade-Knopf | Effekte | behoben | Eck-✕ lag auf "Lv 80"; Titel 15→18 (Dialog-Norm) + Ellipse; "Crafting Crafting" → "Crafting" |
| settlement/sheets/building_preview_dialog.dart | Gebäude-Vorschau (Bauen) | Baumenü-Karte | baubar, zu teuer | geprüft | Smoke-Matrix; nur Textskala 1,3: 5 px (weich) |
| settlement/sheets/building_info_popup.dart | Gebäude-Info-Popup | Info-Knopf | - | geprüft | feste Breite, scrollt; nicht im Smoke |
| settlement/energy_screen.dart | EnergyScreen (_PoolCard, _StepsCard) | HUD Energie | voll, leer, Schritte | behoben | Überlauf ab 740x360 → Pool in KitMinHeight, Schrittkarte breitenabhängig, Werte FittedBox. Smoke-Matrix |
| settlement/work_screen.dart | Work / Housing | HUD Arbeiter/Häuser | leer, voll, sortiert | behoben | Kopfzeilen-Überlauf (MenuScaffold-Header) → zentral behoben. Smoke-Matrix |
| settlement/assign_workers_screen.dart | AssignWorkersScreen | Crew-Platz | leer, voll, Filter | geprüft | Smoke-Matrix |
| settlement/bag_screen.dart | BagScreen + Detail | Bag | leer, voll, Menge | behoben | Detailkopf eng → schmal-Layout <280; Raster-Höhe wächst mit Textskala; Mengenfeld roher TextField → KitField(numeric). Smoke-Matrix |
| settlement/crafting_screen.dart | CraftingScreen | Workshop | leer, läuft, gesperrt | behoben | Listenbreite fest → anteilig; Detail schmal-Layout (<330), Werkbank-Warnung vertikal; Colors.white70 → textFaint. Smoke-Matrix |
| settlement/market_screen.dart | Market (Sell/Exchange/Shop/Caravan) | Trading Post | leer, voll, grosse Zahlen | behoben | grosse Zahlen → shortNumberAbove; Transport-Leiste schmal-Layout; Mengen-Slider roh (26 px hoch) → KitSlider (40 px). Smoke-Matrix |
| settlement/market_screen.dart | _AmountDialog, _NameDialog | Menge/Name eingeben | leer, über Max | behoben | Eingabefeld 55 % Weiss unter fast weissen Ziffern (ca. 1,6:1) + roher TextField/TextStyle → kitDialogShell + KitField + Ui-Typo, Knöpfe 38 |
| settlement/caravan_picker_screen.dart | CaravanPickerScreen | Transport besetzen | leer, voll | geprüft | Smoke-Matrix |
| settlement/management_screen.dart | ManagementScreen (Expedition-Hub) | Menü | keine Region offen | geprüft | Smoke-Matrix |
| settlement/profile_screen.dart | Profil + Einstellungen | Profil | Übersicht, Settings | behoben | Kacheln 3 px Überlauf schon bei 932 → minHeight + IntrinsicHeight; Lautstärke-Slider roh → KitSlider. Smoke-Matrix |
| settlement/resources_screen.dart | ResourcesScreen | HUD | voll, gesperrt (Fisch) | geprüft | Smoke-Matrix |
| settlement/resource_detail_screen.dart | ResourceDetailScreen, _ResourceStorageScreen | Ressource | grosse Zahl | geprüft | Smoke-Matrix |
| creatures/collection_screen.dart | CollectionScreen (+ Starter-Fächer) | Monsters | leer, 14, lange Namen | behoben | Element-Leiste fest 46 → zweispaltig bei Platzmangel. Smoke-Matrix |
| creatures/bestiary_screen.dart | BestiaryScreen | Monsters | entdeckt/unbekannt | geprüft | Smoke-Matrix |
| creatures/creature_detail_screen.dart | CreatureDetailScreen (+ Rename/Release) | Monster-Karte | Stufe 1, hoch, langer Name | behoben | Bildspalte min 140 <700; Fakten-Wert ellipsis; Stärken-Label FittedBox. Smoke-Matrix; Textskala 1,3 568: 12 px (weich) |
| creatures/widgets/type_chart_screen.dart | TypeChartScreen, _InfoCard | Typ-Info | - | behoben | Ring fest 392 → anteilig. Smoke-Matrix |
| creatures/teams_screen.dart | TeamsScreen, _TeamEditorSheet | Teams | 3 Teams, aktiv | behoben | handgebaute Mini-Knöpfe (24 px, "✕" als Tofu) → TileButton/GoldButton/GlyphButton(danger). Smoke-Matrix |
| creatures/expeditions_screen.dart | ExpeditionsScreen | Expedition | läuft, fertig | behoben | Rückruf-"✕" (Tofu) → CancelGlyph "Recall". Smoke-Matrix |
| creatures/expedition_launch_sheet.dart | ExpeditionLaunchPanel | Hunt starten | Optionen | geprüft | im Expedition-Hub gepumpt; "★" jetzt Pixel-Stern (zentral) |
| creatures/hatchery_screen.dart | Hatchery / Breeding | Nursery | leer, Eier | behoben | Element-Leiste brach ab 740x360; Bag-Liste anteilig. Smoke-Matrix |
| creatures/breeding_screen.dart | BreedingPane | Nursery-Tab | kein Paar | geprüft | Smoke-Matrix |
| creatures/egg_picker_screen.dart | EggPickerScreen | Ei wählen | leer | geprüft | Smoke-Matrix |
| creatures/egg_detail_screen.dart | EggDetailScreen | Ei antippen | brütet, fertig | behoben | Incubate lag auf 568x320 unter dem Listenende → Aktionen angepinnt (GoldButton mit sub + TileButton); handgebauter Goldknopf mit 10-px-Unterzeile ersetzt. Smoke-Matrix (Fixture: 2 Eier + 1 brütend) |
| creatures/healing_hut_screen.dart | HealingHutScreen | Hospital | leer, Warteschlange | behoben | Mindesthöhe 330 versteckte die Bettenleiste auf 568x320 → 285. Smoke-Matrix |
| creatures/combat_school_screen.dart | CombatSchoolScreen, _MovePickerScreen | Training Grounds | - | geprüft | Smoke-Matrix |
| creatures/lair_screen.dart | LairScreen | Training | keine Lair | geprüft | Smoke-Matrix; "↻" jetzt Pixel-Icon |
| creatures/survival_screen.dart | SurvivalScreen | Overworld → Survival | Team | geprüft | Smoke-Matrix |
| creatures/overworld_screen.dart | OverworldScreen + Battle-Fokus | Fight | Battle 18, Belohnungen | behoben | "▾ more"-Lasche des ScrollCue war Tofu → Pixel-Chevron, 44-px-Trefferfläche (zentral). Smoke-Matrix |
| creatures/battle_prep_screen.dart | BattlePrepScreen, _TeamPickerScreen | Fight | 3 Gegner, langer Titel | geprüft | Smoke-Matrix |
| creatures/battle_screen.dart | BattleScreen (+ Items-Sheet, Aufgeben) | Kampf | Zug, Auto | behoben | unter 700 px verdeckte die Zugreihe das Kampflog ("The batt…") → Log mit eigenem Anteil, Zugreihe rechts daneben (4–5 Karten); schmale Namensplaketten: Typ + Level auf die HP-Zeile, der Name hat die ganze Zeile. 3 Varianten als Bild, Variante 1 gewählt; kein neuer LayoutBuilder, RepaintBoundary unverändert |
| creatures/capture_bar_screen.dart / capture_encounter_screen.dart | Fang | Hunt-Begegnung | läuft, Erfolg | geprüft | Smoke-Matrix (capture_encounter, capture_bar; Fixture-Hunt mit 3 Funden) |
| creatures/pvp_lobby_screen.dart | PvpLobbyScreen | PvP-Herausforderung | wartet | behoben | 568x320: Team-Fächer (6 Karten) 76 px Überlauf → VersusFan skaliert als Ganzes (zentral: auch Battle Prep, Encounter, Survival). Smoke-Matrix (Testmodus myIdForTest, ohne Server) |
| creatures/monster_picker_screen.dart | MonsterPickerScreen (PickerStage) | jeder Monster-Picker | 14 Monster | geprüft | Smoke-Matrix |
| creatures/starter_preview_screen.dart | StarterPreviewScreen | Starter-Fächer | - | geprüft | Smoke-Matrix |
| creatures/widgets/* | TradingCard, CreatureCard, EnemyCard, SlotCard, EggCard, PickerDetailPanel, PowerVersusBar, BattleHpBar | Bausteine | langer Name | behoben | TradingCard-Name: FittedBox (schrumpfte unlesbar) → FitText |
| creatures/widgets/stars_overview.dart | Sterne-Übersicht | Sterne-Info | - | geprüft | Smoke-Matrix; "★" jetzt Pixel-Stern |
| creatures/widgets/fight_cinema.dart | Fight-Cinema | Kampfstart | - | behoben | Colors.white70 → textFaint |
| avatar/portrait_picker_screen.dart | PortraitPickerScreen | Profilbild | - | geprüft | Smoke-Matrix |
| avatar/hero_creator_screen.dart | HeroCreatorScreen | Portrait → Held | Tabs | geprüft | Smoke-Matrix |
| guild/guild_screen.dart | GuildScreen | Social → Gilde | ohne Gilde | behoben | Gründungs-Pitch lief ab 844x390 über → scrollt, Wappen 44 auf niedriger Höhe, Knopf angepinnt. Smoke-Matrix |
| social/social_screen.dart | SocialScreen | Social | leer, Fehler | behoben | linke Spalte fest 320 → anteilig (290–320); Smoke-Matrix |
| social/friends_pane.dart | FriendsPane | Social → Freunde | leer | behoben | Activity-Spalte auf 568 ~90 px breit, Wörter brachen Buchstabe für Buchstabe → unter 420 px Breite unter der Liste |
| social/chat_pane.dart / pvp_pane.dart / ranking_pane.dart / arena/arena_pane.dart | Chat, PvP, Ranking, Arena | Social-Tabs | leer, Fehler | geprüft | socialRow minHeight statt fester Höhe, socialSection-Titel ellipsis (zentral social_kit) |
| social/visit_city_screen.dart | VisitCityScreen | Freund besuchen | langer Name | behoben | 568x320: 52 px Überlauf rechts (Namensplatte) → Platte flexibel mit Ellipse |
| social/widgets/pvp_banner.dart | PvP-Banner | Herausforderung | - | geprüft | Code-Prüfung |
| common/events/notification_button.dart | Ereignis-Sheet (_EventSheet) | Glocke | leer, viele | geprüft | Smoke-Matrix (dlg_events) |
| common/widgets/kit_parts.dart | kitConfirm / kitPrompt / kitChoose | überall | lange Texte | behoben | neu auf kitDialogShell: Breite gedeckelt, Text scrollt, Knöpfe angepinnt, 38 px. Smoke-Matrix |
| common/widgets/kit_page.dart | KitDialog, KitHeader | diverse | - | geprüft | Smoke-Matrix |
| common/widgets/filter_pills.dart | Filter-/Such-Pills + Such-Sheet | Lupe/Filter | aktiv | behoben | Such-Sheet: roher TextField auf 6-%-Tönung (verschwand über dem gedimmten Screen) → KitField auf uiCard |
| core/ui/scroll_cue.dart | ScrollCue ("more") | überall | mehr Inhalt | behoben | Tofu-Pfeile ▾/▸ → PixelIcon; KitHitBox |
| core/theme/game_icon_data.dart (+ tool/icons/icons_extra.js) | Text-Symbole | überall | - | behoben | → ← ↑ ↓ ▸ ▾ ▲ ▼ ✓ ✕ ★ ↻ fehlen in Jersey 15 → als Pixel-Icons in kEmojiToIcon (Quelle im Generator nachgetragen) |
| core/ui/pressable.dart | Pressable (jeder Kit-Knopf) | überall | - | behoben | KitHitBox: Trefferfläche ≥ 44 ohne Layoutänderung |
| core/theme/ui_kit.dart | MenuScaffold | jede Menüseite | niedrig, langer Titel, viele trailing | behoben | Kopfzeile: Titel behält ≥96 px, trailing/center FittedBox, kein Stack-Overlay mehr; niedrige Höhe kompakter; Körper in KitMinHeight |
| onboarding/intro_graduation_dialog.dart | IntroGraduationCard | Tutorial-Ende | - | behoben | 568 + Text 1,3: 59 px Überlauf → Ziele scrollen, GoldButton angepinnt; roher TextStyle → Ui.label |
| onboarding/starter_welcome_dialog.dart | StarterWelcomeCard | Tutorial-Start | - | behoben | Colors.white70 → textFaint. Smoke-Matrix |
| onboarding/intro_card_panel.dart / intro_companion.dart / intro_spotlight.dart | Tutorial-Karte, Kapitel-Banner, Spotlight | Tutorial | je Schritt | geprüft | live 568/667/932 (Kapitel 1); Fluss = ux-presenter |
| onboarding/username_prompt_dialog.dart | UsernamePromptCard | erster Start | leer, vergeben | geprüft | Smoke-Matrix (dlg_username) |
| onboarding/context_hint.dart | Kontext-Hinweis | erste Besuche | - | geprüft | Code-Prüfung, kitDialog-Stil |
| core/theme/kit_inputs.dart | KitSlider, KitField(numeric, padX) | Kit | - | behoben | neu: KitSlider (Gold-Spur, eckiger Pixel-Daumen, 40 px Gestenhöhe, gesperrt grau) mit Widget-Test |
| App-Name "Kingdom of the Wild" | Login-Schild, Ladescreen, Intro-Willkommen, Drehhinweis | App-Start | - | behoben | Login-Schild (44/30 px, einzeilig) lief über → skaliert als Ganzes (FittedBox); Ladescreen 26 px, Intro-Titel und Drehhinweis umbrechen → passen bis 568x320 |

### Rohliste aus dem Grep (alle Fundstellen, Datei:Zeile)

- `lib/core/theme/voxel_kit.dart` — VoxelBar:277
- `lib/core/ui/fx_kit.dart` — showGeneralDialog call:364
- `lib/features/arena/arena_pane.dart` — ArenaPane:40
- `lib/features/auth/auth_screens.dart` — LoginScreen:390, showDialog call:433, _ResetDialog:615, ResetPasswordScreen:722
- `lib/features/avatar/hero_creator_screen.dart` — HeroCreatorScreen:15
- `lib/features/avatar/portrait_picker_screen.dart` — PortraitPickerScreen:21, pushMenu call:211
- `lib/features/common/events/notification_button.dart` — showDialog call:71, pushMenu call:108, _EventSheet:140
- `lib/features/common/widgets/flip_card.dart` — FlipCard:18
- `lib/features/common/widgets/kit_page.dart` — KitHeader:33, KitDialog:262
- `lib/features/common/widgets/kit_parts.dart` — KitSectionHeader:40, showDialog call:108, KitCard:145, showDialog call:200, showDialog call:254, showDialog call:303
- `lib/features/common/widgets/recess_bar.dart` — RecessBar:32
- `lib/features/creatures/battle_prep_screen.dart` — BattlePrepScreen:38, pushMenu call:533, _TeamPickerScreen:590
- `lib/features/creatures/battle_screen.dart` — BattleScreen:126, kitConfirm call:3931, showDialog call:5495, showModalBottomSheet call:5810
- `lib/features/creatures/bestiary_screen.dart` — BestiaryScreen:36, pushMenu call:206
- `lib/features/creatures/breeding_screen.dart` — BreedingPane:46, pushMenu call:1117
- `lib/features/creatures/capture_bar_screen.dart` — CaptureBarScreen:36
- `lib/features/creatures/capture_encounter_screen.dart` — CaptureEncounterScreen:45
- `lib/features/creatures/collection_screen.dart` — CollectionScreen:63, pushMenu call:177, pushMenu call:267, pushMenu call:277, pushMenu call:287, pushMenu call:295, pushMenu call:817
- `lib/features/creatures/combat_school_screen.dart` — CombatSchoolScreen:32, pushMenu call:259, _MovePickerScreen:271
- `lib/features/creatures/creature_detail_screen.dart` — CreatureDetailScreen:38, kitPrompt call:351, kitConfirm call:364, showDialog call:1951
- `lib/features/creatures/egg_detail_screen.dart` — EggDetailScreen:39, kitConfirm call:79
- `lib/features/creatures/egg_picker_screen.dart` — EggPickerScreen:29
- `lib/features/creatures/expedition_launch_sheet.dart` — ExpeditionLaunchPanel:50, pushMenu call:840
- `lib/features/creatures/expeditions_screen.dart` — ExpeditionsScreen:55, kitConfirm call:919
- `lib/features/creatures/hatchery_screen.dart` — HatcheryScreen:57, HatcheryPane:183, confirmDialog call:368, pushMenu call:389, pushMenu call:406
- `lib/features/creatures/healing_hut_screen.dart` — HealingHutScreen:38
- `lib/features/creatures/lair_screen.dart` — LairScreen:27, pushMenu call:369
- `lib/features/creatures/monster_picker_screen.dart` — MonsterPickerScreen:18
- `lib/features/creatures/overworld_screen.dart` — OverworldScreen:49, showDialog call:646
- `lib/features/creatures/pvp_lobby_screen.dart` — PvpLobbyScreen:54
- `lib/features/creatures/starter_preview_screen.dart` — StarterPreviewScreen:32
- `lib/features/creatures/survival_screen.dart` — SurvivalScreen:37
- `lib/features/creatures/teams_screen.dart` — TeamsScreen:35, kitConfirm call:396, pushMenu call:408, _TeamEditorSheet:476
- `lib/features/creatures/widgets/battle_fx.dart` — BattleHpBar:49, BattleFxOverlay:276
- `lib/features/creatures/widgets/creature_card.dart` — CreatureCard:21
- `lib/features/creatures/widgets/creature_family.dart` — CreatureCrewCard:284
- `lib/features/creatures/widgets/egg_card.dart` — EggCard:35
- `lib/features/creatures/widgets/egg_details.dart` — _ParentCard:131
- `lib/features/creatures/widgets/egg_trading_card.dart` — EggTradingCard:28, _QualityBar:252
- `lib/features/creatures/widgets/enemy_card.dart` — EnemyCard:32
- `lib/features/creatures/widgets/overworld_focus.dart` — showDialog call:157
- `lib/features/creatures/widgets/picker_detail_panel.dart` — PickerDetailPanel:19
- `lib/features/creatures/widgets/slot_kit.dart` — SlotCard:25, FreeSlotCard:142
- `lib/features/creatures/widgets/stars_overview.dart` — showDialog call:24
- `lib/features/creatures/widgets/trading_card.dart` — TradingCard:27
- `lib/features/creatures/widgets/type_chart_screen.dart` — pushMenu call:28, TypeChartScreen:65, _InfoCard:364
- `lib/features/creatures/widgets/versus_kit.dart` — PowerVersusBar:119
- `lib/features/guild/guild_screen.dart` — GuildScreen:81, pushMenu call:1227, confirmDialog call:1262, confirmDialog call:1848, confirmDialog call:1861
- `lib/features/onboarding/context_hint.dart` — showDialog call:63
- `lib/features/onboarding/intro_card_panel.dart` — IntroCardPanel:35, confirmDialog call:287
- `lib/features/onboarding/intro_companion.dart` — IntroChapterBanner:467
- `lib/features/onboarding/intro_graduation_dialog.dart` — IntroGraduationCard:27
- `lib/features/onboarding/intro_spotlight.dart` — IntroSpotlightOverlay:47, IntroBlockOverlay:493
- `lib/features/onboarding/starter_welcome_dialog.dart` — showDialog call:23, StarterWelcomeCard:39
- `lib/features/onboarding/username_prompt_dialog.dart` — showDialog call:26, UsernamePromptCard:42
- `lib/features/settlement/assign_workers_screen.dart` — pushMenu call:48, AssignWorkersScreen:58
- `lib/features/settlement/bag_screen.dart` — pushMenu call:61, BagScreen:86, pushMenu call:658
- `lib/features/settlement/caravan_picker_screen.dart` — CaravanPickerScreen:30
- `lib/features/settlement/crafting_screen.dart` — CraftingScreen:44, pushMenu call:658, showDialog call:701, pushMenu call:849
- `lib/features/settlement/energy_screen.dart` — EnergyScreen:24, _PoolCard:116, _StepsCard:392
- `lib/features/settlement/management_screen.dart` — ManagementScreen:13
- `lib/features/settlement/market_screen.dart` — MarketScreen:58, showDialog call:882, pushMenu call:1229, showDialog call:1505, confirmDialog call:1520, _AmountDialog:1537, _NameDialog:1706
- `lib/features/settlement/profile_screen.dart` — ProfileScreen:42, pushMenu call:207, confirmDialog call:443, showDialog call:587, confirmDialog call:677, showDialog call:694
- `lib/features/settlement/resource_detail_screen.dart` — ResourceDetailScreen:29, pushMenu call:188, _ResourceStorageScreen:617
- `lib/features/settlement/resources_screen.dart` — ResourcesScreen:27
- `lib/features/settlement/settlement_screen.dart` — SettlementScreen:94, pushMenu call:623, pushMenu call:630, pushMenu call:632, pushMenu call:642, pushMenu call:710, showDialog call:1002, showDialog call:1732, pushMenu call:2594, pushMenu call:2724, pushMenu call:2858, pushMenu call:2864, pushMenu call:2873, pushMenu call:2879, pushMenu call:2891, pushMenu call:2900, pushMenu call:2906
- `lib/features/settlement/sheets/building_detail_dialog.dart` — showDialog call:125, pushMenu call:768, pushMenu call:773, pushMenu call:780, pushMenu call:824, pushMenu call:836, pushMenu call:845
- `lib/features/settlement/sheets/building_info_popup.dart` — showDialog call:24
- `lib/features/settlement/sheets/building_preview_dialog.dart` — showDialog call:95
- `lib/features/settlement/sheets/building_upgrade_sheet.dart` — showDialog call:28, _BuildingUpgradeSheet:55
- `lib/features/settlement/widgets/building_carousel.dart` — _TrayCard:758, _CarouselCard:903
- `lib/features/settlement/widgets/day_night.dart` — DayNightOverlay:43
- `lib/features/settlement/widgets/kit_sheet.dart` — KitSheet:18
- `lib/features/settlement/widgets/quick_pad.dart` — QuickDock:115
- `lib/features/settlement/widgets/settlement_map.dart` — showDialog call:1324, confirmDialog call:3269, _LifeOverlay:3792, _SleepOverlay:3850
- `lib/features/settlement/work_screen.dart` — WorkScreen:50, confirmDialog call:415
- `lib/features/social/chat_pane.dart` — ChatPane:28
- `lib/features/social/friends_pane.dart` — FriendsPane:19
- `lib/features/social/pvp_pane.dart` — PvpPane:26
- `lib/features/social/ranking_pane.dart` — RankingPane:14, FriendActivityCard:131
- `lib/features/social/social_actions.dart` — pushMenu call:27, confirmDialog call:109, confirmDialog call:132, kitConfirm call:166
- `lib/features/social/social_screen.dart` — SocialScreen:31, pushMenu call:164
- `lib/features/social/visit_city_screen.dart` — VisitCityScreen:24
- `lib/features/social/widgets/pvp_banner.dart` — pushMenu call:28, pushMenu call:55, _Banner:155

## 2. Mechanische Greps

### Rohfarben (`Color(0x`, `Colors.*` ausserhalb der Theme-Dateien) — 392 Treffer

Bewertung: der Grossteil sind Elementfarben, Kunst-/Painter-Farben (Karte, Monster, FX) und Schatten — zulässig. Behoben: `Colors.white70` (crafting, fight_cinema, starter_welcome), `Colors.white 55 %` (Market-Dialoge). Rest offen als Aufräum-Kandidaten ohne sichtbaren Befund.

<details><summary>Trefferliste</summary>

```
lib/core/ui/fx_kit.dart:28: const Color kFxGold = Color(0xFFFFD36B);
lib/core/ui/fx_kit.dart:29: const Color kFxShell = Color(0xFFF1E0B8);
lib/core/ui/fx_kit.dart:362: Color barrier = const Color(0xCC000000),
lib/core/ui/fx_kit.dart:407: Shadow(color: const Color(0xFF3C2410), offset: Offset(0, size * .06)),
lib/core/ui/fx_kit.dart:408: Shadow(color: const Color(0xFF3C2410), offset: Offset(size * .04, size * .04)),
lib/core/ui/fx_kit.dart:409: Shadow(color: const Color(0xFF3C2410), offset: Offset(-size * .04, size * .04)),
lib/core/ui/motion.dart:317: 'wood': Color(0xFFD8A060),
lib/core/ui/motion.dart:318: 'stone': Color(0xFFCCC3B9),
lib/core/ui/motion.dart:319: 'fish': Color(0xFF7FC8E8),
lib/core/ui/motion.dart:320: 'gold': Color(0xFFFFD96A),
lib/core/ui/motion.dart:342: _colors[e.key] ?? const Color(0xFFCDBCA8),
lib/core/ui/motion.dart:466: canvas.drawRect(r.shift(const Offset(1, 1)), Paint()..color = const Color(0x66000000));
lib/core/ui/motion.dart:467: canvas.drawRect(r.inflate(1), Paint()..color = const Color(0xFF3C2410));
lib/core/ui/phone_frame.dart:70: color: const Color(0xFF07080A),
lib/core/ui/phone_frame.dart:112: color: Color(0xFF0B252A),
lib/core/ui/phone_frame.dart:119: PixelIcon(Icons.screen_rotation, size: 56, color: Color(0xFFEBB752)),
lib/core/ui/phone_frame.dart:125: color: Color(0xFFF5F0EB),
lib/core/ui/phone_frame.dart:137: color: Color(0xFFCDBCA8),
lib/core/ui/snack.dart:207: color: Color(0x550B252A),
lib/features/auth/auth_screens.dart:125: Shadow(color: Color(0x99000000), offset: Offset(0, 2)),
lib/features/auth/auth_screens.dart:219: color: const Color(0xFF3B2118),
lib/features/avatar/hero_creator_screen.dart:75: color: const Color(0x44000000),
lib/features/avatar/hero_look.dart:33: ('Blue', Color(0xFF3F5FB0)),
lib/features/avatar/hero_look.dart:34: ('Red', Color(0xFFB03A3A)),
lib/features/avatar/hero_look.dart:35: ('Green', Color(0xFF4A8F4F)),
lib/features/avatar/hero_look.dart:36: ('Purple', Color(0xFF7B4FA8)),
lib/features/avatar/hero_look.dart:37: ('Orange', Color(0xFFD9822B)),
lib/features/avatar/hero_look.dart:38: ('Teal', Color(0xFF2F9A9A)),
lib/features/avatar/hero_look.dart:39: ('Gold', Color(0xFFD8B840)),
lib/features/avatar/hero_look.dart:40: ('Brown', Color(0xFF7A5535)),
lib/features/avatar/hero_look.dart:41: ('Grey', Color(0xFF6E7480)),
lib/features/avatar/hero_look.dart:42: ('Night', Color(0xFF32323C)),
lib/features/avatar/hero_look.dart:45: ('Black', Color(0xFF2B2520)),
lib/features/avatar/hero_look.dart:46: ('Brown', Color(0xFF6B4423)),
lib/features/avatar/hero_look.dart:47: ('Blonde', Color(0xFFD9B25F)),
lib/features/avatar/hero_look.dart:48: ('Red', Color(0xFFB5502A)),
lib/features/avatar/hero_look.dart:49: ('Grey', Color(0xFFA9A9A9)),
lib/features/avatar/hero_look.dart:50: ('White', Color(0xFFECECEC)),
lib/features/avatar/hero_look.dart:51: ('Auburn', Color(0xFF8A3B1E)),
lib/features/avatar/hero_look.dart:52: ('Chestnut', Color(0xFF8B5A2B)),
lib/features/avatar/hero_look.dart:55: ('Light', Color(0xFFF6D3B3)),
lib/features/avatar/hero_look.dart:56: ('Fair', Color(0xFFE8B78D)),
lib/features/avatar/hero_look.dart:57: ('Tan', Color(0xFFC98B5F)),
lib/features/avatar/hero_look.dart:58: ('Brown', Color(0xFFA1693F)),
lib/features/avatar/hero_look.dart:59: ('Dark', Color(0xFF6E4427)),
lib/features/avatar/hero_look.dart:60: ('Pale', Color(0xFFFBDAC2)),
lib/features/avatar/hero_look.dart:61: ('Olive', Color(0xFFB98F62)),
lib/features/avatar/hero_look.dart:62: ('Deep', Color(0xFF4A2E1B)),
lib/features/avatar/hero_look.dart:65: ('Ice', Color(0xFF6FD8FF)),
lib/features/avatar/hero_look.dart:66: ('Gold', Color(0xFFFFD45A)),
lib/features/avatar/hero_look.dart:67: ('Ruby', Color(0xFFFF5A5A)),
lib/features/avatar/hero_look.dart:68: ('Leaf', Color(0xFF7DFF7D)),
lib/features/avatar/hero_look.dart:69: ('Violet', Color(0xFFC07DFF)),
lib/features/avatar/hero_look.dart:70: ('Amber', Color(0xFFFF9A3A)),
lib/features/avatar/hero_look.dart:71: ('Pearl', Color(0xFFFFFFFF)),
lib/features/avatar/hero_look.dart:72: ('Rose', Color(0xFFFF8AD8)),
lib/features/avatar/hero_look.dart:333: lights.add((at: c, color: item == 6 ? const Color(0xFFFFC24A) : l.color('accent')));
lib/features/avatar/hero_look.dart:338: if (c != null) lights.add((at: c, color: const Color(0xFFFFB347)));
lib/features/creatures/battle_screen.dart:1591: const Color(0xFFE0455F),
lib/features/creatures/battle_screen.dart:1608: _addSpriteFx(t, BattleFxKind.buff, color: const Color(0xFFFFE08A));
lib/features/creatures/battle_screen.dart:2443: const Color(0x00FF2A2A),
lib/features/creatures/battle_screen.dart:2815: colors: [Color(0x00000000), Color(0x8C000000)],
lib/features/creatures/battle_screen.dart:3374: _addSpriteFx(actor, BattleFxKind.buff, color: const Color(0xFFFFE08A));
lib/features/creatures/battle_screen.dart:4148: color: const Color(0x99000000),
lib/features/creatures/battle_screen.dart:4646: BoxShadow(color: Color(0x73000000), offset: Offset(2, 2)),
lib/features/creatures/battle_screen.dart:4697: Shadow(color: Color(0xCC000000), offset: Offset(1, 1)),
lib/features/creatures/battle_screen.dart:4770: Shadow(color: Color(0xCC000000), offset: Offset(0, 1)),
lib/features/creatures/battle_screen.dart:4805: color: const Color(0x80000000),
lib/features/creatures/battle_screen.dart:4808: edge: canSwitchTo ? UiPalette.goldInk : const Color(0x55FFFFFF),
lib/features/creatures/battle_screen.dart:5396: shadows: [BoxShadow(color: Color(0x73000000), offset: Offset(2, 2))],
lib/features/creatures/battle_screen.dart:5707: ? const Color(0xFF1A1300)
lib/features/creatures/battle_screen.dart:7113: ..color = const Color(0xFF1A1208)
lib/features/creatures/breeding_screen.dart:931: : (trails ? const Color(0xFFFF7A66) : UiPalette.text);
lib/features/creatures/breeding_screen.dart:1040: : const Color(0xFFFF7A66)),
lib/features/creatures/capture_bar_screen.dart:298: Shadow(color: Color(0xFF2A1A14), offset: Offset(0, 2)),
lib/features/creatures/capture_bar_screen.dart:451: style: Ui.title(size: 40).copyWith(color: const Color(0xFFF6E7C4)),
lib/features/creatures/capture_bar_screen.dart:598: ..color = on ? const Color(0xFFE8FFD0) : c.withValues(alpha: 0.9),
lib/features/creatures/creature_detail_screen.dart:211: side: const BorderSide(color: Color(0x59FFFFFF)),
lib/features/creatures/creature_detail_screen.dart:279: static const _inkDim = Color(0xCCFFFFFF); // white @ 80 %
lib/features/creatures/creature_detail_screen.dart:281: static const _track = Color(0x33FFFFFF); // white @ 20 %
lib/features/creatures/creature_detail_screen.dart:289: static const _dlgDim = Color(0xCCFFFFFF); // white @ 80 %
lib/features/creatures/creature_detail_screen.dart:563: Shadow(color: Color(0xCC000000), offset: Offset(0, 1)),
lib/features/creatures/creature_detail_screen.dart:626: colors: [Colors.white, Colors.white, Color(0x00FFFFFF)],
lib/features/creatures/creature_detail_screen.dart:730: const shadow = [Shadow(color: Color(0xAA000000), offset: Offset(0, 1))];
lib/features/creatures/creature_detail_screen.dart:949: side: const BorderSide(color: Color(0x24FFFFFF)),
lib/features/creatures/creature_detail_screen.dart:998: : const Color(0xFF7CE0A8);
lib/features/creatures/creature_detail_screen.dart:1194: static const Color _releaseTint = Color(0xFFFFB4A2);
lib/features/creatures/creature_detail_screen.dart:1204: color: const Color(0xFF6B2E26),
lib/features/creatures/creature_detail_screen.dart:1232: color: const Color(0x29FFFFFF),
lib/features/creatures/creature_detail_screen.dart:1235: side: const BorderSide(color: Color(0x40FFFFFF)),
lib/features/creatures/creature_detail_screen.dart:1328: const better = Color(0xFF7CE0A8);
lib/features/creatures/creature_detail_screen.dart:1725: Color(0xCC000000),
lib/features/creatures/creature_detail_screen.dart:1789: color: const Color(0x14FFFFFF),
lib/features/creatures/creature_detail_screen.dart:1792: side: const BorderSide(color: Color(0x66FFFFFF), width: 1.4),
lib/features/creatures/creature_detail_screen.dart:1798: const PixelIcon(Icons.add, size: 34, color: Color(0xB3FFFFFF)),
lib/features/creatures/creature_detail_screen.dart:1824: ? const Color(0xFF7A6A9C)
lib/features/creatures/creature_detail_screen.dart:1844: side: const BorderSide(color: Color(0x33FFFFFF)),
lib/features/creatures/creature_detail_screen.dart:1847: BoxShadow(color: Color(0x47000000), offset: Offset(0, 3)),
lib/features/creatures/creature_detail_screen.dart:1875: color: const Color(0x59000000),
lib/features/creatures/creature_detail_screen.dart:1888: PixelIcon(icon, size: 16, color: const Color(0xCCFFFFFF)),
lib/features/creatures/creature_detail_screen.dart:1894: style: const TextStyle(color: Color(0xE6FFFFFF), fontSize: 12),
lib/features/creatures/creature_detail_screen.dart:1905: color: Color(0xEBFFFFFF),
lib/features/creatures/creature_detail_screen.dart:1956: const Color(0xFF000000),
lib/features/creatures/creature_detail_screen.dart:2101: ? const Color(0xFF7A6A9C)
lib/features/creatures/models/creature_enums.dart:45: fire('Fire', '🔥', Color(0xFFE25822)),
lib/features/creatures/models/creature_enums.dart:46: ice('Ice', '🧊', Color(0xFF8ED8F0)),
lib/features/creatures/models/creature_enums.dart:47: plant('Plant', '🌱', Color(0xFF3BAE78)),
lib/features/creatures/models/creature_enums.dart:48: lightning('Lightning', '⚡', Color(0xFF6C63FF)),
lib/features/creatures/models/creature_enums.dart:49: water('Water', '💧', Color(0xFF018ABE)),
lib/features/creatures/models/creature_enums.dart:50: stone('Stone', '🪨', Color(0xFF9B8365)),
lib/features/creatures/models/creature_enums.dart:51: light('Light', '☀', Color(0xFFE9B44C)),
lib/features/creatures/models/creature_enums.dart:52: shadow('Shadow', '🌑', Color(0xFF6B5B95)),
lib/features/creatures/models/creature_enums.dart:58: neutral('Neutral', '⭐', Color(0xFF8B95A5));
lib/features/creatures/models/creature_enums.dart:120: common('Common', Color(0xFF9E9E9E)),
lib/features/creatures/models/creature_enums.dart:121: uncommon('Uncommon', Color(0xFF4CAF50)),
lib/features/creatures/models/creature_enums.dart:122: rare('Rare', Color(0xFF2196F3)),
lib/features/creatures/models/creature_enums.dart:123: epic('Epic', Color(0xFF9C27B0)),
lib/features/creatures/models/creature_enums.dart:124: legendary('Legendary', Color(0xFFFFB300));
lib/features/creatures/models/creature_enums.dart:136: male('♂', Color(0xFF018ABE)),
lib/features/creatures/models/creature_enums.dart:137: female('♀', Color(0xFFE91E63));
lib/features/creatures/models/expedition.dart:272: ExpeditionType.gather => const Color(0xFF3BAE78),
lib/features/creatures/models/expedition.dart:273: ExpeditionType.capture => const Color(0xFF018ABE),
lib/features/creatures/models/expedition.dart:274: ExpeditionType.battle => const Color(0xFFE25822),
lib/features/creatures/models/expedition.dart:275: ExpeditionType.trade => const Color(0xFFD4A017),
lib/features/creatures/overworld_screen.dart:249: ? const Color(0xFF3A2620)
lib/features/creatures/overworld_screen.dart:251: ? const Color(0xFFF6EFE0)
lib/features/creatures/overworld_screen.dart:254: ? const Color(0xFFF5F0EB)
lib/features/creatures/overworld_screen.dart:267: shadow: done ? const Color(0xFF22140F) : UiPalette.lockedShadow,
lib/features/creatures/widgets/battle_fx.dart:197: ghostColor: _heal ? const Color(0xFFB9F2A8) : const Color(0xFFFFD2C4),
lib/features/creatures/widgets/battle_fx.dart:386: const Color(0xFF6BE06B),
lib/features/creatures/widgets/battle_fx.dart:393: const Color(0xFF8CF08C),
lib/features/creatures/widgets/battle_fx.dart:403: const [Color(0xFFB9FFB0), Colors.white],
lib/features/creatures/widgets/battle_fx.dart:432: const Color(0xFF3A0F52),
lib/features/creatures/widgets/battle_fx.dart:435: _chevrons(canvas, feet.dx, u, const Color(0xFFC25BE8), t, up: false);
lib/features/creatures/widgets/battle_fx.dart:474: const Color(0xFFFFE08A),
lib/features/creatures/widgets/battle_fx.dart:481: const Color(0xFFFFE08A),
lib/features/creatures/widgets/battle_fx.dart:491: const Color(0xFFFFD36B),
lib/features/creatures/widgets/battle_fx.dart:517: const Color(0xFFB8B8C8),
lib/features/creatures/widgets/battle_fx.dart:530: const [Colors.white, Color(0xFFFFE9A8)],
lib/features/creatures/widgets/battle_fx.dart:552: const [Colors.white, Color(0xFFBFE8FF)],
lib/features/creatures/widgets/battle_fx.dart:778: ..color = const Color(0xFFD9D4E0).withValues(alpha: 0.55 * (1 - k)),
lib/features/creatures/widgets/battle_fx.dart:844: const Color(0xFFFFD25A),
lib/features/creatures/widgets/battle_fx.dart:845: const Color(0xFFE25822),
lib/features/creatures/widgets/battle_fx.dart:862: ..color = const Color(0xFF8AE05A).withValues(alpha: 1 - p),
lib/features/creatures/widgets/battle_fx.dart:895: const Color(0xFF9FE4FF).withValues(alpha: 0.28),
lib/features/creatures/widgets/battle_fx.dart:896: const Color(0xFF9FE4FF).withValues(alpha: 0),
lib/features/creatures/widgets/battle_fx.dart:920: ..color = const Color(0xFFFFE45A);
lib/features/creatures/widgets/battle_fx.dart:958: Paint()..color = const Color(0xFF6CC8FF).withValues(alpha: 1 - p),
lib/features/creatures/widgets/battle_fx.dart:970: ..color = const Color(0xFFFFF3B0).withValues(alpha: tw);
lib/features/creatures/widgets/battle_fx.dart:988: final paint = Paint()..color = const Color(0xFFFFE45A);
lib/features/creatures/widgets/battle_fx.dart:1005: const Color(0xFF8C8C96).withValues(alpha: 0.3),
lib/features/creatures/widgets/battle_fx.dart:1006: const Color(0xFF8C8C96).withValues(alpha: 0),
lib/features/creatures/widgets/battle_fx.dart:1021: Paint()..color = const Color(0xFF9A9AA6).withValues(alpha: 1 - p),
lib/features/creatures/widgets/battle_scene.dart:46: [Color(0xFF3E6B45), Color(0xFF23331F)], // I   verdant
lib/features/creatures/widgets/battle_scene.dart:47: [Color(0xFF4E5A63), Color(0xFF23282B)], // II  stone
lib/features/creatures/widgets/battle_scene.dart:48: [Color(0xFF6B4433), Color(0xFF2B1B16)], // III ember
lib/features/creatures/widgets/battle_scene.dart:49: [Color(0xFF3F5570), Color(0xFF1B2430)], // IV  tide
lib/features/creatures/widgets/battle_scene.dart:50: [Color(0xFF5C4A6B), Color(0xFF241D2B)], // V   dusk
lib/features/creatures/widgets/battle_scene.dart:51: [Color(0xFF6B6242), Color(0xFF2B271B)], // VI  sand
lib/features/creatures/widgets/battle_scene.dart:52: [Color(0xFF3A6B66), Color(0xFF162B29)], // VII glass
lib/features/creatures/widgets/battle_scene.dart:53: [Color(0xFF4A4F6B), Color(0xFF1D1F2B)], // VIII crystal
lib/features/creatures/widgets/battle_scene.dart:300: static const _lawn = Color(0xFF5E9A48);
lib/features/creatures/widgets/battle_scene.dart:309: const [Color(0x22FFF4B0), Color(0x00FFF4B0)],
lib/features/creatures/widgets/battle_scene.dart:474: this.hpColor = const Color(0xFF6FBF73),
lib/features/creatures/widgets/catch_success_fx.dart:176: const Positioned.fill(child: ColoredBox(color: Color(0xA6000000))),
lib/features/creatures/widgets/catch_success_fx.dart:273: color: const Color(0xF0F1E6CF),
lib/features/creatures/widgets/catch_success_fx.dart:275: color: const Color(0xFFC24E33),
lib/features/creatures/widgets/catch_success_fx.dart:285: color: const Color(0xFFC24E33),
lib/features/creatures/widgets/catch_success_fx.dart:307: color: const Color(0xFF241810),
lib/features/creatures/widgets/creature_family.dart:390: BoxShadow(color: Color(0x73000000), offset: Offset(2, 2)),
lib/features/creatures/widgets/creature_family.dart:398: decoration: const BoxDecoration(color: Color(0xFF05161A)),
lib/features/creatures/widgets/creature_family.dart:459: color: const Color(0xFFFFD45A),
lib/features/creatures/widgets/creature_family.dart:478: colors: [Color(0x00040E14), Color(0xF2040E14)],
lib/features/creatures/widgets/creature_head_tile.dart:61: color: Color(0x73000000),
lib/features/creatures/widgets/creature_head_tile.dart:71: decoration: const BoxDecoration(color: Color(0xFF05161A)),
lib/features/creatures/widgets/creature_head_tile.dart:114: Color(0x00040E14),
lib/features/creatures/widgets/creature_head_tile.dart:115: Color(0xE6040E14),
lib/features/creatures/widgets/creature_head_tile.dart:165: Shadow(color: Color(0xFF061219), offset: Offset(1, 0)),
lib/features/creatures/widgets/creature_head_tile.dart:166: Shadow(color: Color(0xFF061219), offset: Offset(-1, 0)),
lib/features/creatures/widgets/creature_head_tile.dart:167: Shadow(color: Color(0xFF061219), offset: Offset(0, 1)),
lib/features/creatures/widgets/creature_head_tile.dart:168: Shadow(color: Color(0xFF061219), offset: Offset(0, -1)),
lib/features/creatures/widgets/egg_card.dart:223: Color(0x8C0B252A),
lib/features/creatures/widgets/egg_trading_card.dart:47: Shadow(color: Color(0xFF061219), offset: Offset(1, 0)),
lib/features/creatures/widgets/egg_trading_card.dart:48: Shadow(color: Color(0xFF061219), offset: Offset(-1, 0)),
lib/features/creatures/widgets/egg_trading_card.dart:49: Shadow(color: Color(0xFF061219), offset: Offset(0, 1)),
lib/features/creatures/widgets/egg_trading_card.dart:50: Shadow(color: Color(0xFF061219), offset: Offset(0, -1)),
lib/features/creatures/widgets/egg_trading_card.dart:51: Shadow(color: Color(0xAA000000), blurRadius: 3),
lib/features/creatures/widgets/egg_trading_card.dart:96: color: Color(0x73000000),
lib/features/creatures/widgets/egg_trading_card.dart:106: decoration: const BoxDecoration(color: Color(0xFF05161A)),
lib/features/creatures/widgets/egg_trading_card.dart:120: child: ColoredBox(color: Color(0x73000000)),
lib/features/creatures/widgets/egg_trading_card.dart:155: colors: [Color(0x00040E14), Color(0xF2040E14)],
lib/features/creatures/widgets/egg_trading_card.dart:216: color: const Color(0xFFFFD45A),
lib/features/creatures/widgets/egg_trading_card.dart:267: decoration: const BoxDecoration(color: Color(0xFF0B1A20)),
lib/features/creatures/widgets/enemy_card.dart:88: Shadow(color: Color(0xFF061219), offset: Offset(1, 0)),
lib/features/creatures/widgets/enemy_card.dart:89: Shadow(color: Color(0xFF061219), offset: Offset(-1, 0)),
lib/features/creatures/widgets/enemy_card.dart:90: Shadow(color: Color(0xFF061219), offset: Offset(0, 1)),
lib/features/creatures/widgets/enemy_card.dart:91: Shadow(color: Color(0xFF061219), offset: Offset(0, -1)),
lib/features/creatures/widgets/enemy_card.dart:92: Shadow(color: Color(0xAA000000), blurRadius: 3),
lib/features/creatures/widgets/enemy_card.dart:120: const BoxShadow(color: Color(0x73000000), offset: Offset(3, 3)),
lib/features/creatures/widgets/enemy_card.dart:128: decoration: const BoxDecoration(color: Color(0xFF05161A)),
lib/features/creatures/widgets/enemy_card.dart:158: colors: [Color(0x00040E14), Color(0xF2040E14)],
lib/features/creatures/widgets/enemy_card.dart:209: color: const Color(0xFFFFD45A),
lib/features/creatures/widgets/enemy_card.dart:251: border: Border.all(color: const Color(0xFF061219), width: 1.5),
lib/features/creatures/widgets/enemy_card.dart:253: BoxShadow(color: Color(0x99000000), offset: Offset(0, 2)),
lib/features/creatures/widgets/enemy_card.dart:259: color: const Color(0xFF061219),
lib/features/creatures/widgets/enemy_card.dart:328: BoxShadow(color: Color(0x73000000), offset: Offset(3, 3)),
lib/features/creatures/widgets/evolution_fx.dart:71: const fb = Color(0xFF58A8F0);
lib/features/creatures/widgets/evolution_fx.dart:144: const shades = [Color(0xFF8CC6F8), Color(0xFF58A8F0), Color(0xFF3B7CC0)];
lib/features/creatures/widgets/fight_cinema.dart:28: const _ink = Color(0xFF3C2410);
lib/features/creatures/widgets/fight_cinema.dart:29: const _cream = Color(0xFFF3E6C4);
lib/features/creatures/widgets/fight_cinema.dart:30: const _roof = Color(0xFFB8402A);
lib/features/creatures/widgets/fight_cinema.dart:360: final color = widget.win ? UiPalette.gold : const Color(0xFF9AA3B5);
lib/features/creatures/widgets/fight_cinema.dart:498: style: _big(h * .45, const Color(0xFFFFF3D6)),
lib/features/creatures/widgets/fight_cinema.dart:567: final color = good ? UiPalette.better : const Color(0xFFD63B25);
lib/features/creatures/widgets/fire_overlay.dart:100: const [Color(0xFFFFFFFF), Color(0x73FFFFFF), Color(0x00FFFFFF)],
lib/features/creatures/widgets/gene_bar_toggle.dart:8: const Color _onLit = Color(0xFF2B1A0E);
lib/features/creatures/widgets/gene_bar_toggle.dart:18: color: const Color(0x33000000),
lib/features/creatures/widgets/ice_overlay.dart:154: ..color = const Color(0xFFF2F8FF).withValues(alpha: .86 * vis),
lib/features/creatures/widgets/ice_overlay.dart:195: const Color(0xFF55D8FF).withValues(alpha: (.17 * a).clamp(0.0, .3)),
lib/features/creatures/widgets/ice_overlay.dart:196: const Color(0xFF55D8FF).withValues(alpha: 0),
lib/features/creatures/widgets/ice_overlay.dart:226: const Color(0xFF3F88D6),
lib/features/creatures/widgets/ice_overlay.dart:227: const Color(0xFF58B4F0),
lib/features/creatures/widgets/ice_overlay.dart:231: const Color(0xFFBFF0FF),
lib/features/creatures/widgets/ice_overlay.dart:232: const Color(0xFFFFFFFF),
lib/features/creatures/widgets/ice_overlay.dart:241: const Color(0xFF7FD6FF),
lib/features/creatures/widgets/ice_overlay.dart:242: const Color(0xFFB8F0FF),
lib/features/creatures/widgets/ice_overlay.dart:269: Paint()..color = const Color(0xFF1B4F9A).withValues(alpha: .26 * vis),
lib/features/creatures/widgets/ice_overlay.dart:293: ..color = const Color(0xFFE8FAFF).withValues(alpha: .55 * vis),
lib/features/creatures/widgets/lamp_overlay.dart:158: const Color(0xFFFFF0B0).withValues(alpha: a),
lib/features/creatures/widgets/lamp_overlay.dart:159: const Color(0xFFFFB030).withValues(alpha: a * .72),
lib/features/creatures/widgets/lamp_overlay.dart:177: p.color = const Color(0xFFFFD27A).withValues(alpha: a.clamp(0.0, 1.0));
lib/features/creatures/widgets/level_up_fx.dart:62: const _timberTop = Color(0xFF7A4B38);
lib/features/creatures/widgets/level_up_fx.dart:63: const _timberBottom = Color(0xFF3E261D);
lib/features/creatures/widgets/level_up_fx.dart:64: const _outline = Color(0xFF2A1A14);
lib/features/creatures/widgets/level_up_fx.dart:65: const _cream = Color(0xFFF6E7C4);
lib/features/creatures/widgets/picker_stage.dart:93: final c = d > 0 ? UiPalette.better : const Color(0xFFFF7A66);
lib/features/creatures/widgets/picker_stage.dart:144: color: const Color(0xFF0E2A36).withValues(alpha: 0.5),
lib/features/creatures/widgets/rarity_frame.dart:13: const Color(0xFF9BE59A),
lib/features/creatures/widgets/rarity_frame.dart:14: const Color(0xFF3F9B52),
lib/features/creatures/widgets/rarity_frame.dart:15: const Color(0xFF1F5A2F),
lib/features/creatures/widgets/rarity_frame.dart:18: const Color(0xFF86C6FF),
lib/features/creatures/widgets/rarity_frame.dart:19: const Color(0xFF2D7FD1),
lib/features/creatures/widgets/rarity_frame.dart:20: const Color(0xFF16467C),
lib/features/creatures/widgets/rarity_frame.dart:23: const Color(0xFFDBA3F5),
lib/features/creatures/widgets/rarity_frame.dart:24: const Color(0xFF8A3FB0),
lib/features/creatures/widgets/rarity_frame.dart:25: const Color(0xFF4A1D63),
lib/features/creatures/widgets/rarity_frame.dart:28: const Color(0xFFFFF0A8),
lib/features/creatures/widgets/rarity_frame.dart:29: const Color(0xFFD9A13D),
lib/features/creatures/widgets/rarity_frame.dart:30: const Color(0xFF7A5415),
lib/features/creatures/widgets/rarity_frame.dart:33: const Color(0xFFD3DBDE),
lib/features/creatures/widgets/rarity_frame.dart:34: const Color(0xFF8E9AA0),
lib/features/creatures/widgets/rarity_frame.dart:35: const Color(0xFF4F5A5F),
lib/features/creatures/widgets/trading_card.dart:92: Shadow(color: Color(0xFF061219), offset: Offset(1, 0)),
lib/features/creatures/widgets/trading_card.dart:93: Shadow(color: Color(0xFF061219), offset: Offset(-1, 0)),
lib/features/creatures/widgets/trading_card.dart:94: Shadow(color: Color(0xFF061219), offset: Offset(0, 1)),
lib/features/creatures/widgets/trading_card.dart:95: Shadow(color: Color(0xFF061219), offset: Offset(0, -1)),
lib/features/creatures/widgets/trading_card.dart:96: Shadow(color: Color(0xAA000000), blurRadius: 3),
lib/features/creatures/widgets/trading_card.dart:136: color: Color(0x73000000),
lib/features/creatures/widgets/trading_card.dart:146: decoration: const BoxDecoration(color: Color(0xFF05161A)),
lib/features/creatures/widgets/trading_card.dart:187: colors: [Color(0x00040E14), Color(0xF2040E14)],
lib/features/creatures/widgets/trading_card.dart:282: color: const Color(0xFFFFD45A),
lib/features/creatures/widgets/trading_card.dart:309: color: const Color(0xFF2FD37A),
lib/features/creatures/widgets/trading_card.dart:312: color: Color(0xCC000000),
lib/features/creatures/widgets/trading_card.dart:399: color: Color(0xD60B252A),
lib/features/creatures/widgets/trading_card.dart:428: const dark = Color(0xFF10181D);
lib/features/creatures/widgets/trading_card.dart:435: gradient: Voxel.shaded(const Color(0xFF3A4650)),
lib/features/creatures/widgets/trading_card.dart:437: BoxShadow(color: Color(0x73000000), offset: Offset(3, 3)),
lib/features/creatures/widgets/trading_card.dart:460: Color(0xE6000000),
lib/features/creatures/widgets/trading_card.dart:478: color: const Color(0xFF0A1014),
lib/features/creatures/widgets/trading_card.dart:561: Color(0x00FFFFFF),
lib/features/creatures/widgets/trading_card.dart:562: Color(0x66FF78C8),
lib/features/creatures/widgets/trading_card.dart:563: Color(0x80FFE678),
lib/features/creatures/widgets/trading_card.dart:564: Color(0x666EE6FF),
lib/features/creatures/widgets/trading_card.dart:565: Color(0x00FFFFFF),
lib/features/creatures/widgets/type_chart_screen.dart:142: const Color _kGreen = Color(0xFF1F8A4C);
lib/features/creatures/widgets/type_chart_screen.dart:143: const Color _kRed = Color(0xFFC0432B);
lib/features/creatures/widgets/type_chart_screen.dart:147: if (v > 1) return (const Color(0xFF8CCB63), const Color(0xFF16320C));
lib/features/creatures/widgets/type_chart_screen.dart:149: if (v < 1) return (const Color(0xFFEBA55A), const Color(0xFF3A1F04));
lib/features/creatures/widgets/type_chart_screen.dart:401: const Color(0xFFEBA55A),
lib/features/guild/guild_crest.dart:18: Color(0xFFC62F2F), // red
lib/features/guild/guild_crest.dart:19: Color(0xFFE8782A), // orange
lib/features/guild/guild_crest.dart:20: Color(0xFFE9B930), // gold
lib/features/guild/guild_crest.dart:21: Color(0xFF4E9B3F), // green
lib/features/guild/guild_crest.dart:22: Color(0xFF2FA39A), // teal
lib/features/guild/guild_crest.dart:23: Color(0xFF2E78C7), // blue
lib/features/guild/guild_crest.dart:24: Color(0xFF243B73), // navy
lib/features/guild/guild_crest.dart:25: Color(0xFF7A4BB0), // purple
lib/features/guild/guild_crest.dart:26: Color(0xFFD9618F), // pink
lib/features/guild/guild_crest.dart:27: Color(0xFFF3EAD3), // cream
lib/features/guild/guild_crest.dart:28: Color(0xFF8A8F98), // grey
lib/features/guild/guild_crest.dart:29: Color(0xFF2B2420), // black
lib/features/guild/guild_crest.dart:171: const Color _ink = Color(0xFF2B2016);
lib/features/onboarding/context_hint.dart:65: barrierColor: const Color(0x66000000),
lib/features/onboarding/intro_companion.dart:210: const Color(0xFFBFF0FF).withValues(
lib/features/onboarding/intro_companion.dart:213: const Color(0x004FD0FF),
lib/features/onboarding/intro_companion.dart:264: static const _ice = Color(0xFFBFF0FF);
lib/features/onboarding/intro_companion.dart:316: paint.color = (i % 3 == 0 ? const Color(0xFFFFE08A) : _ice).withValues(
lib/features/onboarding/intro_companion.dart:451: style: const TextStyle(color: Color(0x00000000)),
lib/features/onboarding/intro_spotlight.dart:188: const transparent = Color(0x00000000);
lib/features/onboarding/intro_spotlight.dart:348: Shadow(color: Color(0xCC000000), blurRadius: 6),
lib/features/onboarding/intro_spotlight.dart:498: const Positioned.fill(child: _Scrim(color: Color(0x00000000)));
lib/features/settlement/data/building_definitions.dart:1897: if (g != null && g.kind == GoodsKind.element) return const Color(0xFF5C6BC0);
lib/features/settlement/data/building_definitions.dart:1898: return const Color(0xFFB5651D);
lib/features/settlement/data/building_definitions.dart:1983: color: Color(0xFF7C5CBF),
lib/features/settlement/data/building_definitions.dart:2008: color: Color(0xFF8E5BB5),
lib/features/settlement/data/building_definitions.dart:2020: color: Color(0xFF6B6455),
lib/features/settlement/data/building_definitions.dart:2031: color: const Color(0xFF8D6E4A),
lib/features/settlement/data/building_definitions.dart:2119: color: const Color(0xFF5C6BC0),
lib/features/settlement/data/building_definitions.dart:2161: color: const Color(0xFF795548),
lib/features/settlement/data/building_definitions.dart:2189: color: const Color(0xFF8D6E4A),
lib/features/settlement/data/building_definitions.dart:2211: color: const Color(0xFF546E7A),
lib/features/settlement/data/building_definitions.dart:2231: color: const Color(0xFF4FAE6B),
lib/features/settlement/data/building_definitions.dart:2252: color: const Color(0xFFE91E63),
lib/features/settlement/data/building_definitions.dart:2274: color: const Color(0xFFF06292),
lib/features/settlement/data/building_definitions.dart:2296: color: const Color(0xFF7E9E5B),
lib/features/settlement/data/building_definitions.dart:2323: color: const Color(0xFF9A7B4F),
lib/features/settlement/data/building_definitions.dart:2341: color: const Color(0xFFC9A227),
lib/features/settlement/data/building_definitions.dart:2367: color: const Color(0xFFC9A227),
lib/features/settlement/data/building_definitions.dart:2386: color: const Color(0xFF5C6BC0),
lib/features/settlement/data/building_definitions.dart:2406: color: const Color(0xFFD84315),
lib/features/settlement/energy_screen.dart:211: const Color _cyanInk = Color(0xFF6ED3EE);
lib/features/settlement/energy_screen.dart:379: colors: const [Color(0xFFFFE45C), Color(0xFFF2B705)],
lib/features/settlement/profile_screen.dart:197: BoxShadow(color: Color(0xFF18383E), offset: Offset(0, 4)),
lib/features/settlement/profile_screen.dart:304: style: Ui.dim(size: 10).copyWith(color: plate, shadows: const [Shadow(color: Color(0xAA0B252A), blurRadius: 2)
lib/features/settlement/settlement_screen.dart:1104: shadows: const [Shadow(color: Color(0xFF000000), blurRadius: 6)],
lib/features/settlement/settlement_screen.dart:2771: color: const Color(0xCC2B1B10),
lib/features/settlement/settlement_screen.dart:2772: border: Border.all(color: const Color(0xFFE8C77A), width: 1),
lib/features/settlement/settlement_screen.dart:2777: color: Color(0xFFF6E7C1),
lib/features/settlement/widgets/building_carousel.dart:668: light: active ? const Color(0x66FFFFFF) : Voxel.rim,
lib/features/settlement/widgets/building_carousel.dart:728: static const _edge = [Shadow(color: Color(0xCC000000), offset: Offset(0, 1))];
lib/features/settlement/widgets/building_icon.dart:287: const Color kShadowTint = Color(0xFF06170F);
lib/features/settlement/widgets/building_life.dart:528: ..color = const Color(0xCC2A1A0C),
lib/features/settlement/widgets/build_pop_fx.dart:25: colors: const [Color(0x99E8D6B0), Color(0x77CDBA8E)],
lib/features/settlement/widgets/cloud_shadows.dart:88: const Color(0x00141E3C),
lib/features/settlement/widgets/day_night.dart:21: const Color kNightColor = Color(0xFF4A5C9C);
lib/features/settlement/widgets/settlement_map.dart:2470: const Color(0xFFFF3B30).withValues(alpha: 0.5 * bad),
lib/features/settlement/widgets/settlement_map.dart:2520: const Color(0xFF69F0AE),
lib/features/settlement/widgets/settlement_map.dart:2521: const Color(0xFFFF5252),
lib/features/settlement/widgets/settlement_map.dart:2811: ? const Color(0xFF46261D)
lib/features/settlement/widgets/settlement_map.dart:2812: : const Color(0xFF855040),
lib/features/settlement/widgets/settlement_map.dart:3503: : (queued ? const Color(0xFFFF8C00) : UiPalette.hairline);
lib/features/settlement/widgets/settlement_map.dart:3511: ? [const Color(0xCC3C2E16), const Color(0xCC241A0A)]
lib/features/settlement/widgets/settlement_map.dart:3512: : [const Color(0xCC261E0E), const Color(0xCC181208)],
lib/features/settlement/widgets/settlement_map.dart:3598: ..color = fill ? const Color(0x66FFFFFF) : const Color(0x55FFFFFF)
lib/features/settlement/widgets/settlement_map.dart:3612: canvas.drawPath(wash, Paint()..color = const Color(0x2469F0AE));
lib/features/settlement/widgets/settlement_map.dart:3632: final fill = Paint()..color = const Color(0x4DFF5A14);
lib/features/settlement/widgets/settlement_map.dart:3637: ..color = const Color(0xFFFF4D00);
lib/features/settlement/widgets/settlement_map.dart:3675: Paint()..color = const Color(0xFFFFE08A).withValues(alpha: 0.3 * fade),
lib/features/settlement/widgets/settlement_map.dart:3682: ..color = const Color(0xFFFFE08A).withValues(alpha: fade),
lib/features/settlement/widgets/settlement_map.dart:3983: const gold = Color(0xFFEBB752);
lib/features/settlement/widgets/settlement_map.dart:4124: Color(0xFFFF6A5A),
lib/features/settlement/widgets/sheet_paper.dart:44: const Color kPageShadow = Color(0xFF000000);
lib/features/settlement/widgets/terrain_layer.dart:1504: if (n == 0) return const Color(0x00000000);
lib/features/settlement/widgets/terrain_layer.dart:1647: static const Color _waterDeep = Color(0xFF2A6188);
lib/features/settlement/widgets/terrain_layer.dart:1648: static const Color _waterMid = Color(0xFF3E85B0);
lib/features/settlement/widgets/terrain_layer.dart:1649: static const Color _waterShallow = Color(0xFF6FBBC4);
lib/features/settlement/widgets/terrain_layer.dart:2693: ..color = const Color(0x8CFFFFFF),
lib/features/settlement/widgets/terrain_layer.dart:2714: ..color = const Color(0x66FFFFFF),
lib/features/settlement/widgets/terrain_layer.dart:2849: Color(0xFF58773A), // shaded green (muted 2026-11-16)
lib/features/settlement/widgets/terrain_layer.dart:2850: Color(0xFF73914A), // sunlit green
lib/features/settlement/widgets/terrain_layer.dart:2851: Color(0xFF86A055), // pale yellow-green
lib/features/settlement/widgets/terrain_layer.dart:2852: Color(0xFF7E7A4C), // dry olive
lib/features/settlement/widgets/terrain_layer.dart:2853: Color(0xFF6A5A3C), // damp brown
lib/features/settlement/widgets/terrain_layer.dart:3499: final shadow = Paint()..color = const Color(0x2E000000);
lib/features/settlement/widgets/voxel_hud.dart:25: colors: [Color(0xFF855040), Color(0xFF6A3D30), Color(0xFF46261D)],
lib/features/settlement/widgets/voxel_hud.dart:35: colors: [Color(0xFFDC7A3E), Color(0xFFC9622E), Color(0xFF8E3B1C)],
lib/features/settlement/widgets/voxel_hud.dart:38: static const Color tileRim = Color(0x99F0A468);
lib/features/settlement/widgets/voxel_hud.dart:40: static const Color plate = Color(0xFF6A3D30);
lib/features/settlement/widgets/voxel_hud.dart:41: static const Color plateDeep = Color(0xFF532E23);
lib/features/settlement/widgets/voxel_hud.dart:44: static const Color ink = Color(0xFFF5F0EB);
lib/features/settlement/widgets/voxel_hud.dart:45: static const Color inkSoft = Color(0xFFCDC2B6);
lib/features/settlement/widgets/voxel_hud.dart:46: static const Color warn = Color(0xFFFF8A5C);
lib/features/settlement/widgets/voxel_hud.dart:47: static const Color good = Color(0xFF4AE08F);
lib/features/settlement/widgets/voxel_hud.dart:63: 'wood' => const Color(0xFFD8A060),
lib/features/settlement/widgets/voxel_hud.dart:64: 'stone' => const Color(0xFFCCC3B9),
lib/features/settlement/widgets/voxel_hud.dart:65: 'fish' => const Color(0xFF7FC8E8),
lib/features/settlement/widgets/voxel_hud.dart:66: 'gold' => const Color(0xFFFFD96A),
lib/features/settlement/widgets/voxel_hud.dart:67: 'housing' => const Color(0xFFC9A0E8),
lib/features/settlement/widgets/voxel_hud.dart:68: _ => const Color(0xFFCDBCA8),
lib/features/settlement/widgets/voxel_hud.dart:143: const bar = Color(0xFFFFD96A); // always gold (user 2026-11-17)
lib/features/social/visit_city_screen.dart:142: BoxShadow(color: Color(0x6B000000), offset: Offset(0, 3)),
lib/features/social/visit_city_screen.dart:171: color: const Color(0xD10B252A),
lib/features/social/widgets/pvp_banner.dart:179: color: Color(0x66000000),
lib/features/social/widgets/social_kit.dart:17: Color(0xFFE25822),
lib/features/social/widgets/social_kit.dart:18: Color(0xFF018ABE),
lib/features/social/widgets/social_kit.dart:19: Color(0xFF3BAE78),
lib/features/social/widgets/social_kit.dart:20: Color(0xFF8E5BB5),
lib/features/social/widgets/social_kit.dart:21: Color(0xFFD99A22),
lib/features/social/widgets/social_kit.dart:22: Color(0xFF6B5B95),
lib/features/social/widgets/social_kit.dart:23: Color(0xFFC2417A),
lib/features/social/widgets/social_kit.dart:24: Color(0xFF4F8A8B),
lib/features/social/widgets/social_kit.dart:135: Shadow(color: Color(0x59000000), offset: Offset(0, 1)),
```
</details>

### Rohe Typografie (`TextStyle(` ausserhalb Theme/Kit) — 325 Treffer

Bewertung: viele `TextStyle(` sind `const TextStyle(fontSize: 13)` für Emoji-Glyphen oder Painter-Text. Behoben in den angefassten Dateien (Market-Dialoge, Graduation, ScrollCue).

<details><summary>Trefferliste</summary>

```
lib/core/theme/kit_inputs.dart:179: ? Text(emoji!, style: TextStyle(fontSize: stacked ? 22 : 24))
lib/core/theme/kit_inputs.dart:195: style: TextStyle(
lib/core/theme/kit_inputs.dart:211: style: TextStyle(
lib/core/theme/kit_inputs.dart:318: style: TextStyle(
lib/core/ui/fx_kit.dart:401: TextStyle fxTitle(double size, Color color) => TextStyle(
lib/core/ui/phone_frame.dart:124: style: TextStyle(
lib/core/ui/phone_frame.dart:136: style: TextStyle(
lib/core/ui/scroll_cue.dart:130: style: const TextStyle(
lib/core/ui/snack.dart:218: style: TextStyle(
lib/features/auth/auth_screens.dart:118: style: const TextStyle(
lib/features/auth/auth_screens.dart:143: style: TextStyle(
lib/features/auth/auth_screens.dart:204: style: const TextStyle(
lib/features/auth/auth_screens.dart:258: style: const TextStyle(
lib/features/auth/auth_screens.dart:312: style: TextStyle(
lib/features/auth/auth_screens.dart:379: style: TextStyle(
lib/features/auth/auth_screens.dart:590: style: TextStyle(
lib/features/auth/auth_screens.dart:651: style: TextStyle(
lib/features/auth/auth_screens.dart:660: style: TextStyle(fontSize: 11, color: UiPalette.textSoft),
lib/features/auth/auth_screens.dart:684: style: TextStyle(
lib/features/auth/auth_screens.dart:702: style: TextStyle(
lib/features/auth/auth_screens.dart:786: style: TextStyle(
lib/features/avatar/hero_creator_screen.dart:116: style: const TextStyle(
lib/features/avatar/hero_creator_screen.dart:177: style: TextStyle(
lib/features/avatar/portrait_picker_screen.dart:180: style: const TextStyle(
lib/features/avatar/portrait_picker_screen.dart:239: style: TextStyle(
lib/features/avatar/portrait_picker_screen.dart:286: style: TextStyle(
lib/features/common/events/notification_button.dart:199: Text(e.kind.emoji, style: const TextStyle(fontSize: 18)),
lib/features/creatures/battle_prep_screen.dart:299: style: const TextStyle(
lib/features/creatures/battle_prep_screen.dart:516: style: TextStyle(
lib/features/creatures/battle_screen.dart:2671: style: TextStyle(fontSize: 15, color: UiPalette.text),
lib/features/creatures/battle_screen.dart:2790: style: const TextStyle(height: 1.15),
lib/features/creatures/battle_screen.dart:2964: style: TextStyle(
lib/features/creatures/battle_screen.dart:3011: style: TextStyle(
lib/features/creatures/battle_screen.dart:3028: style: TextStyle(
lib/features/creatures/battle_screen.dart:3078: style: const TextStyle(fontSize: 20),
lib/features/creatures/battle_screen.dart:3083: style: TextStyle(
lib/features/creatures/battle_screen.dart:3121: style: const TextStyle(fontSize: 20),
lib/features/creatures/battle_screen.dart:3126: style: TextStyle(
lib/features/creatures/battle_screen.dart:3156: style: TextStyle(
lib/features/creatures/battle_screen.dart:3186: style: TextStyle(fontSize: 12, color: UiPalette.textSoft),
lib/features/creatures/battle_screen.dart:3237: style: TextStyle(
lib/features/creatures/battle_screen.dart:3269: style: const TextStyle(
lib/features/creatures/battle_screen.dart:3490: style: TextStyle(
lib/features/creatures/battle_screen.dart:3513: style: const TextStyle(
lib/features/creatures/battle_screen.dart:3525: style: TextStyle(
lib/features/creatures/battle_screen.dart:3553: style: TextStyle(fontSize: 12, color: UiPalette.textSoft),
lib/features/creatures/battle_screen.dart:3563: style: const TextStyle(fontSize: 20),
lib/features/creatures/battle_screen.dart:3570: style: TextStyle(
lib/features/creatures/battle_screen.dart:3660: final soft = TextStyle(
lib/features/creatures/battle_screen.dart:3725: style: const TextStyle(
lib/features/creatures/battle_screen.dart:3744: style: const TextStyle(
lib/features/creatures/battle_screen.dart:3802: style: TextStyle(
lib/features/creatures/battle_screen.dart:4573: Text(e.emoji, style: const TextStyle(fontSize: 10)),
lib/features/creatures/battle_screen.dart:4575: Text(e.emoji, style: const TextStyle(fontSize: 10)),
lib/features/creatures/battle_screen.dart:4577: Text(c.mainStatus!.emoji, style: const TextStyle(fontSize: 10)),
lib/features/creatures/battle_screen.dart:4583: style: const TextStyle(fontSize: 10),
lib/features/creatures/battle_screen.dart:4692: style: const TextStyle(
lib/features/creatures/battle_screen.dart:4707: style: const TextStyle(fontSize: 11, height: 1.1),
lib/features/creatures/battle_screen.dart:4717: style: const TextStyle(
lib/features/creatures/battle_screen.dart:5866: style: TextStyle(
lib/features/creatures/battle_screen.dart:5952: style: TextStyle(
lib/features/creatures/battle_screen.dart:6138: style: const TextStyle(
lib/features/creatures/battle_screen.dart:6148: style: TextStyle(fontSize: 13, color: UiPalette.textSoft),
lib/features/creatures/battle_screen.dart:6343: style: TextStyle(
lib/features/creatures/battle_screen.dart:6410: style: const TextStyle(
lib/features/creatures/battle_screen.dart:6431: const Text('⬆️', style: TextStyle(fontSize: 15)),
lib/features/creatures/battle_screen.dart:6435: style: TextStyle(
lib/features/creatures/battle_screen.dart:6477: style: TextStyle(
lib/features/creatures/battle_screen.dart:6520: style: const TextStyle(
lib/features/creatures/battle_screen.dart:6546: : Center(child: Text(r.emoji, style: const TextStyle(fontSize: 52))),
lib/features/creatures/battle_screen.dart:6553: _unlockRow(Text(r.emoji, style: const TextStyle(fontSize: 16)), r.text);
lib/features/creatures/battle_screen.dart:6616: style: const TextStyle(
lib/features/creatures/battle_screen.dart:6626: style: TextStyle(
lib/features/creatures/battle_screen.dart:6633: style: TextStyle(
lib/features/creatures/battle_screen.dart:6640: style: const TextStyle(
lib/features/creatures/battle_screen.dart:6676: style: const TextStyle(
lib/features/creatures/bestiary_screen.dart:228: style: const TextStyle(fontSize: 13),
lib/features/creatures/breeding_screen.dart:395: style: const TextStyle(
lib/features/creatures/breeding_screen.dart:645: style: const TextStyle(decoration: TextDecoration.lineThrough),
lib/features/creatures/breeding_screen.dart:657: style: TextStyle(
lib/features/creatures/capture_encounter_screen.dart:324: style: TextStyle(
lib/features/creatures/collection_screen.dart:551: style: const TextStyle(
lib/features/creatures/collection_screen.dart:628: style: TextStyle(
lib/features/creatures/collection_screen.dart:640: style: const TextStyle(
lib/features/creatures/collection_screen.dart:793: style: TextStyle(
lib/features/creatures/collection_screen.dart:822: style: TextStyle(color: UiPalette.textFaint, fontSize: 12),
lib/features/creatures/combat_school_screen.dart:304: style: const TextStyle(
lib/features/creatures/combat_school_screen.dart:323: style: TextStyle(
lib/features/creatures/combat_school_screen.dart:349: style: const TextStyle(
lib/features/creatures/combat_school_screen.dart:376: style: TextStyle(
lib/features/creatures/combat_school_screen.dart:420: Text(a.element.emoji, style: const TextStyle(fontSize: 18)),
lib/features/creatures/combat_school_screen.dart:431: style: const TextStyle(
lib/features/creatures/combat_school_screen.dart:454: style: const TextStyle(
lib/features/creatures/creature_detail_screen.dart:220: style: const TextStyle(
lib/features/creatures/creature_detail_screen.dart:229: style: const TextStyle(color: _inkDim, fontSize: 12),
lib/features/creatures/creature_detail_screen.dart:558: style: TextStyle(
lib/features/creatures/creature_detail_screen.dart:572: style: TextStyle(
lib/features/creatures/creature_detail_screen.dart:688: style: TextStyle(
lib/features/creatures/creature_detail_screen.dart:745: style: const TextStyle(
lib/features/creatures/creature_detail_screen.dart:850: style: TextStyle(
lib/features/creatures/creature_detail_screen.dart:970: style: TextStyle(
lib/features/creatures/creature_detail_screen.dart:1027: style: const TextStyle(color: _ink, fontSize: 12),
lib/features/creatures/creature_detail_screen.dart:1130: Text(k, style: const TextStyle(color: _inkDim, fontSize: 12)),
lib/features/creatures/creature_detail_screen.dart:1134: style: const TextStyle(
lib/features/creatures/creature_detail_screen.dart:1160: style: TextStyle(
lib/features/creatures/creature_detail_screen.dart:1171: style: const TextStyle(color: _ink, fontSize: 12, height: 1.3),
lib/features/creatures/creature_detail_screen.dart:1215: style: TextStyle(
lib/features/creatures/creature_detail_screen.dart:1245: style: const TextStyle(
lib/features/creatures/creature_detail_screen.dart:1255: style: const TextStyle(
lib/features/creatures/creature_detail_screen.dart:1313: const bigStyle = TextStyle(
lib/features/creatures/creature_detail_screen.dart:1318: const smallStyle = TextStyle(
lib/features/creatures/creature_detail_screen.dart:1335: style: const TextStyle(
lib/features/creatures/creature_detail_screen.dart:1394: style: const TextStyle(color: _ink, fontSize: 12),
lib/features/creatures/creature_detail_screen.dart:1436: style: TextStyle(color: _ink, fontSize: 12),
lib/features/creatures/creature_detail_screen.dart:1592: style: TextStyle(
lib/features/creatures/creature_detail_screen.dart:1801: style: const TextStyle(color: _inkDim, fontSize: 11),
lib/features/creatures/creature_detail_screen.dart:1855: Text(a.element.emoji, style: const TextStyle(fontSize: 15)),
lib/features/creatures/creature_detail_screen.dart:1862: style: const TextStyle(
lib/features/creatures/creature_detail_screen.dart:1880: style: const TextStyle(
lib/features/creatures/creature_detail_screen.dart:1894: style: const TextStyle(color: Color(0xE6FFFFFF), fontSize: 12),
lib/features/creatures/creature_detail_screen.dart:1904: style: const TextStyle(
lib/features/creatures/creature_detail_screen.dart:2123: Text(a.element.emoji, style: const TextStyle(fontSize: 15)),
lib/features/creatures/creature_detail_screen.dart:2201: style: TextStyle(
lib/features/creatures/creature_detail_screen.dart:2226: style: const TextStyle(
lib/features/creatures/creature_detail_screen.dart:2235: style: const TextStyle(
lib/features/creatures/creature_detail_screen.dart:2270: style: TextStyle(
lib/features/creatures/creature_detail_screen.dart:2287: const Text('🩹', style: TextStyle(fontSize: 18)),
lib/features/creatures/creature_detail_screen.dart:2292: style: const TextStyle(color: _inkDim, fontSize: 12),
lib/features/creatures/creature_detail_screen.dart:2310: style: TextStyle(
lib/features/creatures/creature_detail_screen.dart:2384: style: const TextStyle(
lib/features/creatures/creature_detail_screen.dart:2410: style: TextStyle(color: _inkDim, fontSize: 12),
lib/features/creatures/creature_detail_screen.dart:2460: style: const TextStyle(
lib/features/creatures/creature_detail_screen.dart:2470: style: const TextStyle(color: _inkDim, fontSize: 11),
lib/features/creatures/creature_detail_screen.dart:2477: style: const TextStyle(color: _inkDim, fontSize: 11),
lib/features/creatures/expeditions_screen.dart:262: style: TextStyle(color: UiPalette.textSoft, fontSize: 12),
lib/features/creatures/expeditions_screen.dart:324: style: TextStyle(
lib/features/creatures/expeditions_screen.dart:373: style: const TextStyle(
lib/features/creatures/expeditions_screen.dart:388: style: TextStyle(
lib/features/creatures/expeditions_screen.dart:501: style: TextStyle(color: UiPalette.textSoft, fontSize: 12),
lib/features/creatures/expeditions_screen.dart:616: style: TextStyle(
lib/features/creatures/expeditions_screen.dart:656: Text(t.emoji, style: const TextStyle(fontSize: 20)),
lib/features/creatures/expeditions_screen.dart:667: style: TextStyle(
lib/features/creatures/expeditions_screen.dart:677: style: TextStyle(
lib/features/creatures/expeditions_screen.dart:760: style: TextStyle(
lib/features/creatures/expeditions_screen.dart:798: Text(locked ? '🔒' : '🪤', style: const TextStyle(fontSize: 16)),
lib/features/creatures/expeditions_screen.dart:805: style: TextStyle(
lib/features/creatures/expeditions_screen.dart:818: style: TextStyle(
lib/features/creatures/expedition_launch_sheet.dart:241: Text(widget.target.emoji, style: const TextStyle(fontSize: 18)),
lib/features/creatures/healing_hut_screen.dart:521: style: TextStyle(fontSize: 13, color: UiPalette.accent),
lib/features/creatures/healing_hut_screen.dart:581: style: TextStyle(fontSize: 12, color: UiPalette.goldInk),
lib/features/creatures/healing_hut_screen.dart:659: style: TextStyle(
lib/features/creatures/lair_screen.dart:106: style: TextStyle(color: UiPalette.text),
lib/features/creatures/lair_screen.dart:130: style: const TextStyle(color: UiPalette.text),
lib/features/creatures/lair_screen.dart:143: style: TextStyle(color: UiPalette.text.withValues(alpha: 0.8)),
lib/features/creatures/lair_screen.dart:172: style: const TextStyle(
lib/features/creatures/lair_screen.dart:182: style: const TextStyle(color: UiPalette.text),
lib/features/creatures/lair_screen.dart:198: style: const TextStyle(color: UiPalette.text),
lib/features/creatures/lair_screen.dart:204: style: TextStyle(
lib/features/creatures/lair_screen.dart:215: style: const TextStyle(color: UiPalette.text),
lib/features/creatures/lair_screen.dart:237: style: TextStyle(
lib/features/creatures/lair_screen.dart:278: child: Text('↻ Refresh', style: TextStyle(color: UiPalette.text)),
lib/features/creatures/lair_screen.dart:287: style: TextStyle(color: UiPalette.text),
lib/features/creatures/lair_screen.dart:312: style: const TextStyle(
lib/features/creatures/lair_screen.dart:320: style: const TextStyle(color: UiPalette.text),
lib/features/creatures/lair_screen.dart:325: style: TextStyle(
lib/features/creatures/lair_screen.dart:345: style: TextStyle(
lib/features/creatures/overworld_screen.dart:285: style: TextStyle(
lib/features/creatures/overworld_screen.dart:378: style: TextStyle(
lib/features/creatures/overworld_screen.dart:411: style: TextStyle(
lib/features/creatures/overworld_screen.dart:459: style: const TextStyle(
lib/features/creatures/pvp_lobby_screen.dart:351: style: const TextStyle(
lib/features/creatures/pvp_lobby_screen.dart:385: style: TextStyle(
lib/features/creatures/survival_screen.dart:198: style: const TextStyle(
lib/features/creatures/survival_screen.dart:230: style: const TextStyle(
lib/features/creatures/survival_screen.dart:269: style: TextStyle(
lib/features/creatures/survival_screen.dart:305: style: const TextStyle(
lib/features/creatures/survival_screen.dart:326: style: TextStyle(
lib/features/creatures/survival_screen.dart:358: style: const TextStyle(
lib/features/creatures/survival_screen.dart:367: style: const TextStyle(
lib/features/creatures/survival_screen.dart:377: style: TextStyle(
lib/features/creatures/teams_screen.dart:453: style: TextStyle(
lib/features/creatures/widgets/battle_fx.dart:346: style: const TextStyle(fontSize: 18),
lib/features/creatures/widgets/catch_success_fx.dart:282: style: TextStyle(
lib/features/creatures/widgets/catch_success_fx.dart:313: style: TextStyle(
lib/features/creatures/widgets/creature_backdrop.dart:121: : Text(glyph, style: TextStyle(fontSize: fontSize)),
lib/features/creatures/widgets/creature_head_tile.dart:138: style: TextStyle(fontSize: size * 0.26),
lib/features/creatures/widgets/egg_details.dart:257: style: TextStyle(fontSize: 12, color: UiPalette.text),
lib/features/creatures/widgets/egg_trading_card.dart:201: style: TextStyle(fontSize: 22 * s),
lib/features/creatures/widgets/enemy_card.dart:192: child: Text(element.emoji, style: TextStyle(fontSize: 22 * s)),
lib/features/creatures/widgets/enemy_card.dart:304: child: Text(t.emoji, style: const TextStyle(fontSize: 13)),
lib/features/creatures/widgets/enemy_card.dart:365: style: const TextStyle(fontSize: 17),
lib/features/creatures/widgets/overworld_focus.dart:98: style: TextStyle(
lib/features/creatures/widgets/overworld_focus.dart:137: style: const TextStyle(
lib/features/creatures/widgets/overworld_focus.dart:169: style: TextStyle(
lib/features/creatures/widgets/overworld_focus.dart:191: style: TextStyle(
lib/features/creatures/widgets/overworld_focus.dart:216: style: TextStyle(fontSize: 14, color: UiPalette.textSoft),
lib/features/creatures/widgets/overworld_focus.dart:235: style: const TextStyle(
lib/features/creatures/widgets/overworld_focus.dart:331: : Text(r.emoji, style: const TextStyle(fontSize: 20)),
lib/features/creatures/widgets/overworld_focus.dart:338: style: const TextStyle(
lib/features/creatures/widgets/slot_kit.dart:88: style: const TextStyle(
lib/features/creatures/widgets/slot_kit.dart:118: style: TextStyle(
lib/features/creatures/widgets/slot_kit.dart:174: style: const TextStyle(
lib/features/creatures/widgets/slot_kit.dart:209: style: TextStyle(
lib/features/creatures/widgets/slot_kit.dart:248: style: const TextStyle(
lib/features/creatures/widgets/slot_kit.dart:318: style: const TextStyle(
lib/features/creatures/widgets/slot_kit.dart:347: style: TextStyle(
lib/features/creatures/widgets/slot_kit.dart:503: style: const TextStyle(
lib/features/creatures/widgets/slot_kit.dart:513: style: const TextStyle(
lib/features/creatures/widgets/slot_kit.dart:532: style: const TextStyle(
lib/features/creatures/widgets/trading_card.dart:261: style: TextStyle(fontSize: 22 * s),
lib/features/creatures/widgets/type_chart_screen.dart:168: return Text(e.emoji, style: TextStyle(fontSize: size, height: 1));
lib/features/creatures/widgets/type_chart_screen.dart:438: style: TextStyle(
lib/features/creatures/widgets/versus_kit.dart:86: style: TextStyle(
lib/features/creatures/widgets/versus_kit.dart:152: const labelStyle = TextStyle(
lib/features/creatures/widgets/versus_kit.dart:178: style: TextStyle(
lib/features/creatures/widgets/versus_kit.dart:282: style: const TextStyle(
lib/features/creatures/widgets/versus_kit.dart:292: style: const TextStyle(
lib/features/guild/guild_crest.dart:542: style: TextStyle(
lib/features/guild/guild_help.dart:257: style: TextStyle(
lib/features/onboarding/context_hint.dart:93: style: TextStyle(
lib/features/onboarding/intro_card_panel.dart:211: style: TextStyle(
lib/features/onboarding/intro_companion.dart:451: style: const TextStyle(color: Color(0x00000000)),
lib/features/onboarding/intro_companion.dart:562: style: TextStyle(
lib/features/onboarding/intro_graduation_dialog.dart:57: style: TextStyle(
lib/features/onboarding/starter_welcome_dialog.dart:106: style: TextStyle(
lib/features/onboarding/username_prompt_dialog.dart:107: style: TextStyle(
lib/features/settlement/assign_workers_screen.dart:360: style: TextStyle(
lib/features/settlement/bag_screen.dart:567: child: Text(def?.emoji ?? '❔', style: const TextStyle(fontSize: 38)),
lib/features/settlement/bag_screen.dart:689: style: const TextStyle(fontSize: 44, height: 1),
lib/features/settlement/crafting_screen.dart:243: style: const TextStyle(
lib/features/settlement/crafting_screen.dart:267: style: const TextStyle(
lib/features/settlement/crafting_screen.dart:322: style: const TextStyle(
lib/features/settlement/crafting_screen.dart:334: style: TextStyle(
lib/features/settlement/crafting_screen.dart:346: style: const TextStyle(
lib/features/settlement/crafting_screen.dart:365: Text(def.emoji, style: TextStyle(fontSize: size)),
lib/features/settlement/crafting_screen.dart:378: style: const TextStyle(
lib/features/settlement/crafting_screen.dart:426: style: const TextStyle(fontSize: 32),
lib/features/settlement/crafting_screen.dart:438: style: const TextStyle(
lib/features/settlement/crafting_screen.dart:462: style: TextStyle(
lib/features/settlement/crafting_screen.dart:537: style: const TextStyle(
lib/features/settlement/crafting_screen.dart:556: Text(resourceEmoji(id), style: const TextStyle(fontSize: 22)),
lib/features/settlement/crafting_screen.dart:563: style: TextStyle(
lib/features/settlement/crafting_screen.dart:571: style: TextStyle(
lib/features/settlement/crafting_screen.dart:598: style: TextStyle(fontSize: 11, color: _inkSoft),
lib/features/settlement/crafting_screen.dart:602: style: TextStyle(
lib/features/settlement/crafting_screen.dart:638: style: const TextStyle(
lib/features/settlement/crafting_screen.dart:792: style: const TextStyle(
lib/features/settlement/crafting_screen.dart:837: style: const TextStyle(
lib/features/settlement/crafting_screen.dart:889: style: const TextStyle(
lib/features/settlement/crafting_screen.dart:936: Text(def.emoji, style: const TextStyle(fontSize: 17)),
lib/features/settlement/crafting_screen.dart:943: style: const TextStyle(
lib/features/settlement/crafting_screen.dart:956: style: TextStyle(
lib/features/settlement/crafting_screen.dart:1002: child: Text(def.emoji, style: const TextStyle(fontSize: 14)),
lib/features/settlement/energy_screen.dart:499: child: Text(emoji, style: const TextStyle(fontSize: 13)),
lib/features/settlement/market_screen.dart:377: style: const TextStyle(
lib/features/settlement/market_screen.dart:398: style: TextStyle(
lib/features/settlement/market_screen.dart:464: style: TextStyle(
lib/features/settlement/market_screen.dart:538: style: TextStyle(
lib/features/settlement/market_screen.dart:708: Text(_emoji(resource), style: const TextStyle(fontSize: 22)),
lib/features/settlement/market_screen.dart:719: style: const TextStyle(
lib/features/settlement/market_screen.dart:729: style: TextStyle(
lib/features/settlement/market_screen.dart:805: style: TextStyle(
lib/features/settlement/market_screen.dart:814: style: TextStyle(
lib/features/settlement/market_screen.dart:947: Text(def.emoji, style: const TextStyle(fontSize: 24)),
lib/features/settlement/market_screen.dart:963: style: const TextStyle(
lib/features/settlement/market_screen.dart:983: style: const TextStyle(
lib/features/settlement/market_screen.dart:994: style: TextStyle(
lib/features/settlement/market_screen.dart:1058: style: TextStyle(
lib/features/settlement/market_screen.dart:1067: style: const TextStyle(
lib/features/settlement/market_screen.dart:1203: style: const TextStyle(
lib/features/settlement/market_screen.dart:1214: style: TextStyle(
lib/features/settlement/market_screen.dart:1257: style: TextStyle(
lib/features/settlement/market_screen.dart:1266: style: TextStyle(
lib/features/settlement/market_screen.dart:1314: style: const TextStyle(
lib/features/settlement/market_screen.dart:1323: style: TextStyle(
lib/features/settlement/market_screen.dart:1387: style: TextStyle(
lib/features/settlement/market_screen.dart:1421: style: const TextStyle(
lib/features/settlement/market_screen.dart:1608: style: const TextStyle(
lib/features/settlement/market_screen.dart:1641: style: TextStyle(
lib/features/settlement/market_screen.dart:1758: style: const TextStyle(
lib/features/settlement/profile_screen.dart:732: style: const TextStyle(
lib/features/settlement/resources_screen.dart:233: Text(resourceEmoji(id), style: const TextStyle(fontSize: 14)),
lib/features/settlement/resources_screen.dart:308: child: Text(resourceEmoji(id), style: const TextStyle(fontSize: 38)),
lib/features/settlement/resource_detail_screen.dart:251: Text(widget.emoji, style: const TextStyle(fontSize: 54)),
lib/features/settlement/resource_detail_screen.dart:462: style: TextStyle(
lib/features/settlement/settlement_screen.dart:887: child: Text(resourceEmoji(e.key), style: const TextStyle(fontSize: 38)),
lib/features/settlement/settlement_screen.dart:953: style: const TextStyle(fontSize: 15),
lib/features/settlement/settlement_screen.dart:1129: child: Text(_ctrl.error!, style: const TextStyle(color: UiPalette.warn)),
lib/features/settlement/settlement_screen.dart:1867: style: TextStyle(
lib/features/settlement/settlement_screen.dart:1894: const Text('🔥', style: TextStyle(fontSize: 18)),
lib/features/settlement/settlement_screen.dart:1984: const Text('🎁', style: TextStyle(fontSize: 20)),
lib/features/settlement/settlement_screen.dart:2033: const Text('🎯', style: TextStyle(fontSize: 20)),
lib/features/settlement/settlement_screen.dart:2122: Text(t.kind.emoji, style: const TextStyle(fontSize: 20)),
lib/features/settlement/settlement_screen.dart:2525: style: const TextStyle(fontSize: _kHeaderIconSize),
lib/features/settlement/settlement_screen.dart:2776: style: TextStyle(
lib/features/settlement/sheets/building_detail_dialog.dart:1094: Text(leading, style: const TextStyle(fontSize: 13)),
lib/features/settlement/sheets/building_detail_dialog.dart:1136: style: const TextStyle(fontSize: 12),
lib/features/settlement/sheets/building_detail_dialog.dart:1906: Text(emoji, style: const TextStyle(fontSize: 13)),
lib/features/settlement/sheets/building_preview_dialog.dart:289: style: const TextStyle(
lib/features/settlement/sheets/building_preview_dialog.dart:338: style: const TextStyle(
lib/features/settlement/sheets/building_preview_dialog.dart:358: style: TextStyle(
lib/features/settlement/sheets/building_preview_dialog.dart:375: style: TextStyle(
lib/features/settlement/sheets/building_preview_dialog.dart:489: style: const TextStyle(
lib/features/settlement/sheets/building_preview_dialog.dart:598: style: const TextStyle(fontSize: 18),
lib/features/settlement/sheets/building_upgrade_sheet.dart:192: style: const TextStyle(fontSize: 12),
lib/features/settlement/widgets/building_carousel.dart:742: style: TextStyle(
lib/features/settlement/widgets/building_carousel.dart:833: style: const TextStyle(
lib/features/settlement/widgets/building_carousel.dart:844: style: TextStyle(
lib/features/settlement/widgets/building_carousel.dart:1010: style: TextStyle(
lib/features/settlement/widgets/building_carousel.dart:1021: style: const TextStyle(
lib/features/settlement/widgets/building_carousel.dart:1095: style: TextStyle(
lib/features/settlement/widgets/building_carousel.dart:1139: style: TextStyle(
lib/features/settlement/widgets/building_carousel.dart:1159: style: const TextStyle(fontSize: 12),
lib/features/settlement/widgets/building_carousel.dart:1164: style: TextStyle(
lib/features/settlement/widgets/building_icon.dart:245: style: TextStyle(
lib/features/settlement/widgets/building_life.dart:521: ? TextStyle(
lib/features/settlement/widgets/building_life.dart:530: : const TextStyle(
lib/features/settlement/widgets/settlement_map.dart:2721: style: TextStyle(
lib/features/settlement/widgets/settlement_map.dart:2735: Text(resourceEmoji(key), style: const TextStyle(fontSize: 12)),
lib/features/settlement/widgets/settlement_map.dart:2739: style: TextStyle(
lib/features/settlement/widgets/settlement_map.dart:2894: style: TextStyle(
lib/features/settlement/widgets/settlement_map.dart:3543: child: Text('⏳', style: TextStyle(fontSize: 12)),
lib/features/settlement/work_screen.dart:333: ? const TextStyle(
lib/features/social/widgets/social_kit.dart:130: style: TextStyle(
lib/features/social/widgets/social_kit.dart:183: style: TextStyle(
```
</details>

### Schriftgrössen < 11 im Code (Hinweis: `VoxelTextScaler` hebt alles auf mind. 13 px an) — 46 Treffer

Kein sichtbarer Befund: `VoxelTextScaler` hebt jede Schrift auf mindestens 13 px.

<details><summary>Trefferliste</summary>

```
lib/features/avatar/portrait_picker_screen.dart:241: fontSize: 10.5,
lib/features/avatar/portrait_picker_screen.dart:288: fontSize: 10.5,
lib/features/creatures/battle_prep_screen.dart:300: fontSize: 10,
lib/features/creatures/battle_screen.dart:3012: fontSize: 10,
lib/features/creatures/battle_screen.dart:3029: fontSize: 10,
lib/features/creatures/battle_screen.dart:4573: Text(e.emoji, style: const TextStyle(fontSize: 10)),
lib/features/creatures/battle_screen.dart:4575: Text(e.emoji, style: const TextStyle(fontSize: 10)),
lib/features/creatures/battle_screen.dart:4577: Text(c.mainStatus!.emoji, style: const TextStyle(fontSize: 10)),
lib/features/creatures/battle_screen.dart:4583: style: const TextStyle(fontSize: 10),
lib/features/creatures/battle_screen.dart:6411: fontSize: 10,
lib/features/creatures/battle_screen.dart:6677: fontSize: 10,
lib/features/creatures/combat_school_screen.dart:324: fontSize: 10,
lib/features/creatures/combat_school_screen.dart:377: fontSize: 10,
lib/features/creatures/expeditions_screen.dart:389: fontSize: 10,
lib/features/creatures/expeditions_screen.dart:678: fontSize: 10,
lib/features/creatures/expeditions_screen.dart:761: fontSize: 10,
lib/features/creatures/expeditions_screen.dart:819: fontSize: 10,
lib/features/creatures/expeditions_screen.dart:883: ? TileButton(label, height: 24, fontSize: 10, onTap: onTap)
lib/features/creatures/expeditions_screen.dart:887: fontSize: 10,
lib/features/creatures/healing_hut_screen.dart:660: fontSize: 10,
lib/features/creatures/survival_screen.dart:231: fontSize: 10,
lib/features/creatures/widgets/slot_kit.dart:348: fontSize: 10,
lib/features/creatures/widgets/slot_kit.dart:504: fontSize: 10,
lib/features/creatures/widgets/versus_kit.dart:153: fontSize: 10,
lib/features/creatures/widgets/versus_kit.dart:283: fontSize: 10,
lib/features/guild/guild_crest.dart:543: fontSize: 10,
lib/features/onboarding/context_hint.dart:94: fontSize: 10,
lib/features/onboarding/intro_card_panel.dart:212: fontSize: 10,
lib/features/onboarding/intro_companion.dart:563: fontSize: 10,
lib/features/onboarding/intro_graduation_dialog.dart:58: fontSize: 10,
lib/features/onboarding/starter_welcome_dialog.dart:107: fontSize: 10,
lib/features/onboarding/username_prompt_dialog.dart:108: fontSize: 10,
lib/features/settlement/assign_workers_screen.dart:361: fontSize: 10,
lib/features/settlement/crafting_screen.dart:244: fontSize: 10,
lib/features/settlement/crafting_screen.dart:268: fontSize: 10,
lib/features/settlement/crafting_screen.dart:538: fontSize: 10,
lib/features/settlement/crafting_screen.dart:890: fontSize: 10,
lib/features/settlement/market_screen.dart:378: fontSize: 10,
lib/features/settlement/market_screen.dart:730: fontSize: 10,
lib/features/settlement/market_screen.dart:815: fontSize: 10,
lib/features/settlement/market_screen.dart:995: fontSize: 10,
lib/features/settlement/settlement_screen.dart:2778: fontSize: 10,
lib/features/settlement/sheets/building_preview_dialog.dart:490: fontSize: 10,
lib/features/settlement/widgets/building_carousel.dart:845: fontSize: 10,
lib/features/settlement/widgets/building_carousel.dart:1022: fontSize: 10,
lib/features/social/widgets/social_kit.dart:184: fontSize: 10,
```
</details>

### Rohe Material-Widgets, wo ein Kit-Baustein existiert — 7 Treffer

Rest: nur noch das Login-Feld (bewusst eigene Optik, Nutzerentscheid). Market-Dialoge, Such-Sheet, Bag-Stepper → KitField; Slider in Market/Profil → KitSlider.

<details><summary>Trefferliste</summary>

```
lib/features/auth/auth_screens.dart:250: Widget _buildField(BuildContext context) => TextField(
lib/features/common/widgets/filter_pills.dart:178: child: TextField(
lib/features/settlement/bag_screen.dart:1042: child: TextField(
lib/features/settlement/market_screen.dart:863: child: Slider(
lib/features/settlement/market_screen.dart:1595: TextField(
lib/features/settlement/market_screen.dart:1751: TextField(
lib/features/settlement/profile_screen.dart:494: child: Slider(
```
</details>

### Feste Masse >= 100 px (Kandidaten für Bruch auf kleinen Screens) — 90 Treffer

Alle Treffer in Screens mit Smoke-Abdeckung sind durch die Matrix gelaufen; brechende (Social 320, Type-Chart 392, Crafting-Liste, Energy-Karte, Hospital 330, Element-Leiste 46, Login 720) sind behoben.

<details><summary>Trefferliste</summary>

```
lib/features/arena/arena_pane.dart:390: width: 120,
lib/features/avatar/hero_creator_screen.dart:46: SizedBox(width: 252, child: _stage()),
lib/features/avatar/portrait_picker_screen.dart:113: SizedBox(width: 200, child: _stage()),
lib/features/common/widgets/kit_parts.dart:206: width: 320,
lib/features/common/widgets/kit_parts.dart:260: width: 320,
lib/features/common/widgets/kit_parts.dart:309: width: 340,
lib/features/creatures/battle_prep_screen.dart:196: width: 360,
lib/features/creatures/battle_screen.dart:2785: width: 340,
lib/features/creatures/battle_screen.dart:5932: width: 860,
lib/features/creatures/battle_screen.dart:5933: height: 340,
lib/features/creatures/battle_screen.dart:5939: width: 260,
lib/features/creatures/battle_screen.dart:6020: width: 560,
lib/features/creatures/battle_screen.dart:6038: width: 272,
lib/features/creatures/battle_screen.dart:6541: width: 170,
lib/features/creatures/breeding_screen.dart:295: SizedBox(width: 200, child: middle),
lib/features/creatures/breeding_screen.dart:376: SizedBox(width: 210, child: _breedButton(a, b)),
lib/features/creatures/capture_encounter_screen.dart:427: width: 380,
lib/features/creatures/collection_screen.dart:718: width: 220,
lib/features/creatures/combat_school_screen.dart:295: width: 270,
lib/features/creatures/creature_detail_screen.dart:203: width: 220,
lib/features/creatures/creature_detail_screen.dart:1645: width: 240,
lib/features/creatures/creature_detail_screen.dart:1980: height: 236,
lib/features/creatures/egg_detail_screen.dart:123: width: 264,
lib/features/creatures/expeditions_screen.dart:351: width: 300,
lib/features/creatures/hatchery_screen.dart:477: SizedBox(width: 320, child: _bagList(eggs, chosen)),
lib/features/creatures/hatchery_screen.dart:569: width: 130,
lib/features/creatures/hatchery_screen.dart:862: width: 150,
lib/features/creatures/hatchery_screen.dart:873: width: 150,
lib/features/creatures/healing_hut_screen.dart:410: width: 190,
lib/features/creatures/overworld_screen.dart:659: width: 110,
lib/features/creatures/survival_screen.dart:220: width: 282,
lib/features/creatures/survival_screen.dart:292: width: 250,
lib/features/creatures/survival_screen.dart:341: width: 380,
lib/features/creatures/teams_screen.dart:195: width: 140,
lib/features/creatures/widgets/egg_card.dart:305: width: 100,
lib/features/creatures/widgets/egg_card.dart:306: height: 100,
lib/features/creatures/widgets/enemy_card.dart:342: width: 150,
lib/features/creatures/widgets/enemy_card.dart:343: height: 236,
lib/features/creatures/widgets/overworld_focus.dart:82: SizedBox(width: 300, child: _info(locked, done)),
lib/features/creatures/widgets/overworld_focus.dart:109: width: 320,
lib/features/creatures/widgets/type_chart_screen.dart:116: width: 392,
lib/features/guild/guild_screen.dart:349: width: 268,
lib/features/guild/guild_screen.dart:439: width: 300,
lib/features/guild/guild_screen.dart:618: width: 120,
lib/features/guild/guild_screen.dart:651: width: 168,
lib/features/guild/guild_screen.dart:796: height: 100,
lib/features/guild/guild_screen.dart:890: width: 200,
lib/features/guild/guild_screen.dart:1072: width: 238,
lib/features/guild/guild_screen.dart:1734: SizedBox(width: 232, child: _memberDetail(sel)),
lib/features/guild/guild_screen.dart:1989: width: 168,
lib/features/guild/guild_screen.dart:2319: width: 190,
lib/features/onboarding/starter_welcome_dialog.dart:93: width: 108,
lib/features/onboarding/starter_welcome_dialog.dart:94: height: 180,
lib/features/settlement/crafting_screen.dart:190: SizedBox(width: 318, child: _list(group, recipes, def)),
lib/features/settlement/crafting_screen.dart:709: width: 340,
lib/features/settlement/crafting_screen.dart:876: child: SizedBox(width: 196, child: _benchTile(active[i], i)),
lib/features/settlement/crafting_screen.dart:880: width: 170,
lib/features/settlement/energy_screen.dart:73: SizedBox(width: 300, child: _StepsCard(energy: energy)),
lib/features/settlement/market_screen.dart:785: width: 112,
lib/features/settlement/market_screen.dart:1188: width: 138,
lib/features/settlement/market_screen.dart:1301: width: 200,
lib/features/settlement/market_screen.dart:1370: width: 350,
lib/features/settlement/market_screen.dart:1581: width: 320,
lib/features/settlement/market_screen.dart:1737: width: 320,
lib/features/settlement/profile_screen.dart:165: SizedBox(width: 262, child: _playerCard()),
lib/features/settlement/profile_screen.dart:477: width: 118,
lib/features/settlement/profile_screen.dart:594: width: 320,
lib/features/settlement/profile_screen.dart:701: width: 360,
lib/features/settlement/resource_detail_screen.dart:118: width: 210,
lib/features/settlement/resource_detail_screen.dart:165: width: 240,
lib/features/settlement/resource_detail_screen.dart:706: width: 240,
lib/features/settlement/resource_detail_screen.dart:785: width: 112,
lib/features/settlement/settlement_screen.dart:885: width: 112,
lib/features/settlement/settlement_screen.dart:1036: SizedBox(width: 440, child: gathered),
lib/features/settlement/settlement_screen.dart:1094: width: 900,
lib/features/settlement/settlement_screen.dart:1100: const SizedBox(height: 200),
lib/features/settlement/settlement_screen.dart:1109: width: 180,
lib/features/settlement/settlement_screen.dart:1800: width: 270,
lib/features/settlement/settlement_screen.dart:3149: SizedBox(width: 140, height: 200, child: TradingCard(c)),
lib/features/settlement/sheets/building_detail_dialog.dart:901: width: 128,
lib/features/settlement/sheets/building_detail_dialog.dart:933: width: 160,
lib/features/settlement/sheets/building_detail_dialog.dart:2558: width: 178,
lib/features/settlement/sheets/building_info_popup.dart:31: width: 280,
lib/features/settlement/sheets/building_preview_dialog.dart:308: width: 150,
lib/features/settlement/sheets/building_upgrade_sheet.dart:381: width: 440,
lib/features/settlement/widgets/settlement_map.dart:1333: width: 280,
lib/features/settlement/work_screen.dart:316: _tileGrid([for (final h in sorted) _houseTile(h)], height: 138),
lib/features/settlement/work_screen.dart:479: _tileGrid([for (final s in shown) _siteTile(s)], height: 168),
lib/features/social/ranking_pane.dart:47: height: 166,
lib/features/social/social_screen.dart:119: SizedBox(width: 320, child: _left()),
```
</details>

### Deutsche Spielertexte (Sprachmischung) — 169 Treffer

Nur in Dev-Werkzeugen (`core/tuning/dials.dart`, `game_tuning.dart`) — Spielertexte sind durchgehend Englisch.

<details><summary>Trefferliste</summary>

```
lib/core/tuning/dials.dart:148: 'Slots ohne Gebäude'
lib/core/tuning/dials.dart:150: 'Wie viele Expeditionen ohne jedes Gebäude laufen können.'
lib/core/tuning/dials.dart:154: 'Ohne Scout Post keine Expedition — der Scout Post ist die ganze '
lib/core/tuning/dials.dart:161: 'Slots ohne Gebäude'
lib/core/tuning/dials.dart:163: 'Wie viele Handelskarawanen ohne Karawanserei unterwegs sein können.'
lib/core/tuning/dials.dart:175: 'Slots ohne Gebäude'
lib/core/tuning/dials.dart:177: 'Wie viele Gebäude gleichzeitig gebaut werden können.'
lib/core/tuning/dials.dart:187: 'Slots ohne Gebäude'
lib/core/tuning/dials.dart:190: 'Wie viele Bauten vorgemerkt werden können, bevor ein Gebäude '
lib/core/tuning/dials.dart:202: 'Gebäude-Level'
lib/core/tuning/dials.dart:205: 'Gilt für JEDEN Effekt, der keinen eigenen Wachstumswert hat. '
lib/core/tuning/dials.dart:206: 'Der grösste Hebel der ganzen Wirtschaft.'
lib/core/tuning/dials.dart:220: 'Gebäude-Level'
lib/core/tuning/dials.dart:223: 'Um welchen Faktor die Bau-/Upgradekosten je Level wachsen — für jedes '
lib/core/tuning/dials.dart:224: 'Gebäude ohne eigenen Kostenfaktor.'
lib/core/tuning/dials.dart:238: 'Gebäude-Level'
lib/core/tuning/dials.dart:241: 'Um welchen Faktor die Bauzeit je Level wächst — für jedes Gebäude '
lib/core/tuning/dials.dart:262: 'Gebäude-Level'
lib/core/tuning/dials.dart:265: 'Ab Level 11 wächst jeder prozentuale Level-Effekt (Grundproduktion, '
lib/core/tuning/dials.dart:266: 'Lager, Arbeiter-Bonus, Hausgold, Arbeits-EP) nur noch mit diesem '
lib/core/tuning/dials.dart:267: 'Anteil seines Exponenten. Level 1–10 bleiben unverändert.'
lib/core/tuning/dials.dart:273: 'L11 · pro Ära ×${_n(math.pow(1.3, 10 * v).toDouble())}'
lib/core/tuning/dials.dart:281: 'Gebäude-Level'
lib/core/tuning/dials.dart:282: 'Bauzeit × pro Ära-Band'
lib/core/tuning/dials.dart:284: 'Jedes Ära-Band (Level 11–20, 21–30 …) beginnt wieder kurz und wächst '
lib/core/tuning/dials.dart:290: '6-min-Gebäude: L20 ${_n(6 * v * math.pow(1.8, 8) / 60)} h · '
lib/core/tuning/dials.dart:300: 'Leeres Gebäude wie Monster mit … Punkten'
lib/core/tuning/dials.dart:302: 'Ein Produktionsgebäude arbeitet auch leer: jeder Grundplatz (Level 1) '
lib/core/tuning/dials.dart:303: 'leistet so viel wie ein Monster mit diesem Wert — läuft unabhängig '
lib/core/tuning/dials.dart:304: 'von Energie und Arbeitern. Monster kommen obendrauf.'
lib/core/tuning/dials.dart:308: 'Kleiner Holzfäller leer: ${_n(v * 0.2)} Holz/h auf L1 '
lib/core/tuning/dials.dart:316: 'Wie stark die Grundproduktion je Gebäudelevel wächst (Zinseszins).'
lib/core/tuning/dials.dart:327: 'Baupunkte für halbe Bauzeit'
lib/core/tuning/dials.dart:329: 'Baupunkte kürzen die im Gebäude hinterlegte Bauzeit. Ohne Deckel, '
lib/core/tuning/dials.dart:343: 'Paaren & Brüten'
lib/core/tuning/dials.dart:344: 'Power für halbe Dauer'
lib/core/tuning/dials.dart:346: 'Wie stark die Arbeiter in Zuchthütte und Brutstätte die Dauer '
lib/core/tuning/dials.dart:347: 'kürzen. Dieselbe Kurve wie bei der Bauzeit.'
lib/core/tuning/dials.dart:362: 'Schritte für 100%'
lib/core/tuning/dials.dart:364: 'Wie viele Schritte die Energie von 0 auf 100% füllen. Die '
lib/core/tuning/dials.dart:365: 'Schritte darüber zählen weniger (siehe Bonus pro 1000 '
lib/core/tuning/dials.dart:377: 'Wie viel die Siedlung noch leistet, wenn die Energie auf 0 '
lib/core/tuning/dials.dart:381: 'Bei leerer Energie läuft alles mit ${_n(v * 100)} %.'
lib/core/tuning/dials.dart:389: 'Über die 100%-Schwelle hinaus: wie viel zusätzliche Energie je '
lib/core/tuning/dials.dart:400: 'Die maximale Extra-Energie über 100% hinaus. Weitere Schritte '
lib/core/tuning/dials.dart:422: 'Wie lange 100% Energie reichen, wenn nicht gelaufen wird. Die '
lib/core/tuning/dials.dart:423: 'Energie sinkt gleichmässig — die Maximalenergie hält '
lib/core/tuning/dials.dart:424: 'entsprechend länger.'
lib/core/tuning/dials.dart:437: 'Maximale Verkürzung'
lib/core/tuning/dials.dart:438: 'Deckel über Gebäude-Effekt UND Heilerposten zusammen.'
lib/core/tuning/dials.dart:449: 'Maximale Spannen-Kürzung'
lib/core/tuning/dials.dart:450: 'Deckel über Handelszentrum-Level UND Händlerposten zusammen.'
lib/core/tuning/dials.dart:460: 'Zurückkaufen kostet so viel mal das, was der Verkauf eingebracht '
lib/core/tuning/dials.dart:461: 'hat. Unter 1 wäre eine Gelddruckmaschine.'
lib/core/tuning/dials.dart:464: 'Für 100 verkauft → ${_n(100 * v)} zum Zurückkaufen.'
lib/core/tuning/dials.dart:470: 'Tauschgebühr'
lib/core/tuning/dials.dart:481: 'Ohne Lagergebäude je Ressource'
lib/core/tuning/dials.dart:484: 'Lagergebäude dazukommt. Darüber stoppt die Produktion.'
lib/core/tuning/dials.dart:501: 'Tag und Nacht'
lib/core/tuning/dials.dart:510: 'Die Karte folgt der Uhrzeit des Geräts.'
lib/core/tuning/dials.dart:518: 'Tag und Nacht'
lib/core/tuning/dials.dart:531: 'Kämpfe bis zum Boss (nur Fallback-Pfad)'
lib/core/tuning/dials.dart:533: 'Wie viele normale Kämpfe eine generierte Region hat, bevor der '
lib/core/tuning/dials.dart:534: 'Boss kommt. Gilt nur für den Fallback-Pfad — eine im Pfad-Editor '
lib/core/tuning/dials.dart:540: 'Eine Fallback-Region ist ${_n(v + 1)} Kämpfe lang (inkl. Boss).'
lib/core/tuning/dials.dart:548: 'Wie viele Level ein Boss über dem normalen Gegner dieser Stelle '
lib/core/tuning/dials.dart:556: 'Gruppengrösse'
lib/core/tuning/dials.dart:557: 'Grösste Gruppe'
lib/core/tuning/dials.dart:572: 'Jede so vielte Etage im Survival-Modus ist ein Boss (stärkere '
lib/core/tuning/dials.dart:586: 'Etagen, die schon ein früherer Lauf geschafft hat, zahlen nur 1 '
lib/core/tuning/dials.dart:600: 'Gruppengrösse'
lib/core/tuning/dials.dart:610: 'Gruppengrösse'
lib/core/tuning/dials.dart:620: 'Gruppengrösse'
lib/core/tuning/dials.dart:630: 'Gruppengrösse'
lib/core/tuning/dials.dart:640: 'Gruppengrösse'
lib/core/tuning/dials.dart:653: 'Hinweg + Rückweg zu einem Gebiet. Wird durch Scout-Post-Arbeiter '
lib/core/tuning/dials.dart:654: 'gekürzt.'
lib/core/tuning/dials.dart:663: 'Längste Expedition'
lib/core/tuning/dials.dart:664: 'Harter Deckel, damit keine Expedition unbegrenzt lang wird.'
lib/core/tuning/dials.dart:770: 'Der Angriff, den jedes Monster immer hat. Explizit gesetzt (nicht '
lib/core/tuning/dials.dart:815: 'Der günstigste Preis einer stärkenden Fähigkeit. Ein starker Buff '
lib/core/tuning/dials.dart:830: 'Wieviel Power ein Aktionspunkt kauft. Der Umrechnungskurs für JEDE '
lib/core/tuning/dials.dart:831: 'Fähigkeit: Kosten = (Power der Fähigkeit) ÷ diesem Wert. Kleiner = '
lib/core/tuning/dials.dart:845: 'Fähigkeit kostet mindestens'
lib/core/tuning/dials.dart:847: 'Der Boden für jede Fähigkeit ausser Buffs — auch eine schwache soll '
lib/core/tuning/dials.dart:859: 'Power pro Prioritätsstufe'
lib/core/tuning/dials.dart:862: 'Fähigkeit gerechnet und über «Power pro AP» in AP umgesetzt.'
lib/core/tuning/dials.dart:880: 'Ausgleich dafür, den zweiten Zug zu haben.'
lib/core/tuning/dials.dart:917: 'Je tiefer, desto stärker zahlt Tempo auf die Kritchance ein.'
lib/core/tuning/dials.dart:929: 'Wie stark Tempo die Zahl der Züge bestimmt: Züge ∝ Tempo^Exponent. '
lib/core/tuning/dials.dart:930: '1 = doppeltes Tempo, doppelt so viele Züge; kleiner = Tempo zählt '
lib/core/tuning/dials.dart:935: 'Doppeltes Tempo = ×${_n(math.pow(2, v).toDouble())} Züge · '
lib/core/tuning/dials.dart:945: 'wächst mit ATK², schwache Angreifer prallen doppelt ab). 1 = M ist ein '
lib/core/tuning/dials.dart:946: 'Durchschnittswert für das Level des Angreifers (jeder Stat zählt etwa '
lib/core/tuning/dials.dart:947: 'gleich viel). Beim Standard-Budget ändert sich kein Treffer.'
lib/core/tuning/dials.dart:951: 'ATK zählt ×${_n(1 + (1 - v) * 0.5)} · DEF ×0.5 · HP ×1 (bei Gleichstand)'
lib/core/tuning/dials.dart:958: 'Höchste erreichbare Kritchance.'
lib/core/tuning/dials.dart:975: 'Schaden pro Treffer höchstens'
lib/core/tuning/dials.dart:990: 'Typ-Effekt-Stärke'
lib/core/tuning/dials.dart:992: '1 + (m − 1) · Stärke. 1 = Tabelle wie gezeichnet (×1,5 / ×0,5), '
lib/core/tuning/dials.dart:1025: 'Sekunden Trainingszeit pro Powerpunkt der Fähigkeit (Damage + '
lib/core/tuning/dials.dart:1031: 'Jede Fähigkeit wäre sofort gelernt.'
lib/core/tuning/dials.dart:1032: 'Eine Fähigkeit mit 40 Power dauert ${_n(40 * v / 60)} Minuten.'
lib/core/tuning/dials.dart:1057: 'Wie viele Standardabweichungen ein Gen höchstens abweichen darf.'
lib/core/tuning/dials.dart:1062: '→ höchstens ±${_n(GameTuning.i.raw(Dials.baseSigmaPct) * v * 100)} %.'
lib/core/tuning/dials.dart:1070: 'Chance, dass ein Gen vom stärkeren statt vom schwächeren Elternteil '
lib/core/tuning/dials.dart:1079: 'Legendäre'
lib/core/tuning/dials.dart:1080: 'Annäherung ans Maximum (q pro Level)'
lib/core/tuning/dials.dart:1082: 'Jedes Level schliesst diesen Anteil der verbleibenden Lücke zum '
lib/core/tuning/dials.dart:1083: 'Maximum NICHT: Wert = Max × (1 − q^Level). Näher an 1 = langsamer.'
lib/core/tuning/dials.dart:1090: 'Legendäre'
lib/core/tuning/dials.dart:1091: 'Grenzwert der Stats (in Level-Äquivalenten)'
lib/core/tuning/dials.dart:1093: 'Ein Legendäres nähert sich den Stats, die ein normales Monster auf '
lib/core/tuning/dials.dart:1094: 'diesem Level hätte.'
lib/core/tuning/dials.dart:1101: 'Legendäre'
lib/core/tuning/dials.dart:1109: 'Legendäre'
lib/core/tuning/dials.dart:1110: 'Wartezeit wächst pro Level (×)'
lib/core/tuning/dials.dart:1118: 'Legendäre'
lib/core/tuning/dials.dart:1127: 'Legendäre'
lib/core/tuning/dials.dart:1129: 'Zusätzliches Gold, das an die Trainer geht.'
lib/core/tuning/dials.dart:1136: 'Legendäre'
lib/core/tuning/dials.dart:1138: 'Faktor pro Level auf Luxusgut und Gold.'
lib/core/tuning/dials.dart:1145: 'Legendäre'
lib/core/tuning/dials.dart:1146: 'Trainer-Stärke (Beschleunigung pro Trainer)'
lib/core/tuning/dials.dart:1155: 'Legendäre'
lib/core/tuning/dials.dart:1164: 'Legendäre'
lib/core/tuning/dials.dart:1166: 'Dem nähert sich die Ruhezeit mit steigendem Level.'
lib/core/tuning/dials.dart:1173: 'Legendäre'
lib/core/tuning/dials.dart:1175: 'Wer zuerst einsteigt, trägt das grösste Risiko.'
lib/core/tuning/dials.dart:1182: 'Legendäre'
lib/core/tuning/dials.dart:1191: 'Legendäre'
lib/core/tuning/dials.dart:1193: 'Anteil an der Belohnung, wenn so viele Trainer mitkämpfen (siehe 1. Trainer).'
lib/core/tuning/dials.dart:1200: 'Legendäre'
lib/core/tuning/dials.dart:1202: 'Anteil an der Belohnung, wenn so viele Trainer mitkämpfen (siehe 1. Trainer).'
lib/core/tuning/dials.dart:1209: 'Legendäre'
lib/core/tuning/dials.dart:1211: 'Anteil an der Belohnung, wenn so viele Trainer mitkämpfen (siehe 1. Trainer).'
lib/core/tuning/dials.dart:1219: 'Frühstarter ↔ Spätzünder Ausschlag'
lib/core/tuning/dials.dart:1221: 'Wie stark der Frühstarter/Spätzünder-Regler eine Art\'
lib/core/tuning/dials.dart:1222: 'Stat(s) zwischen Startwert und Wachstum verschiebt (user 2026-09-07: '
lib/core/tuning/dials.dart:1223: '"gerne fände ich es schön, wenn es slow starter gibt, welche dafür '
lib/core/tuning/dials.dart:1228: 'Regler wirkungslos — jede Art rollt wie ohne Frühstarter/'
lib/core/tuning/dials.dart:1229: 'Spätzünder.'
lib/core/tuning/dials.dart:1230: '${_n(v * 100)} % vom Gewichts-Überschuss des Signature-Stats '
lib/core/tuning/dials.dart:1231: 'wandert bei vollem Ausschlag zwischen Start und Wachstum hin '
lib/core/tuning/dials.dart:1232: 'und her.'
lib/core/tuning/dials.dart:1240: 'Eigener Wert für die Fangbegegnung — sie soll leichter sein als ein '
lib/core/tuning/dials.dart:1255: 'Runde 3 läuft auf ${_n(v * v * v * 100)} % der Startdauer.'
lib/core/tuning/dials.dart:1262: 'Wo im Balken das grüne Fenster sitzt.'
lib/core/tuning/dials.dart:1270: 'Fangrate für halbes Bonusfenster'
lib/core/tuning/dials.dart:1281: 'Grösstes Bonusfenster'
lib/core/tuning/dials.dart:1296: 'Verteidigung, die "Panzerung" dem Nutzer gibt, wenn die Fähigkeit '
lib/core/tuning/dials.dart:1307: 'Angriff, den "Kampfrausch" dem Nutzer gibt, wenn die Fähigkeit '
lib/core/tuning/dials.dart:1318: 'Tempo, das "Hast" dem Nutzer gibt, wenn die Fähigkeit selbst '
lib/core/tuning/dials.dart:1329: 'Trefferchance, die das Ziel verliert, wenn die Fähigkeit selbst '
lib/core/tuning/dials.dart:1340: 'Tempo, das das Ziel verliert, wenn die Fähigkeit selbst keinen '
lib/core/tuning/dials.dart:1349: 'Schwächen (Weakened) nimmt'
lib/core/tuning/dials.dart:1351: 'Angriff, den das Ziel verliert, wenn die Fähigkeit selbst keinen '
lib/core/tuning/dials.dart:1362: 'Verteidigung, die das Ziel verliert, wenn die Fähigkeit selbst '
lib/core/tuning/dials.dart:1371: 'Eigen-Buff hält'
lib/core/tuning/dials.dart:1374: 'Hast) hält, wenn die Fähigkeit selbst keine eigene Dauer vorgibt.'
lib/core/tuning/dials.dart:1383: 'Debuff hält'
lib/core/tuning/dials.dart:1385: 'Wie viele eigene Runden des Ziels ein Sekundär-Debuff (Blenden/'
lib/core/tuning/dials.dart:1386: 'Verlangsamen/Schwächen/Blossstellen) hält, wenn die Fähigkeit '
lib/core/tuning/dials.dart:1387: 'selbst keine eigene Dauer vorgibt.'
lib/core/tuning/dials.dart:1399: 'verliert, wenn die Fähigkeit selbst keinen eigenen Wert vorgibt — '
lib/core/tuning/dials.dart:1413: 'Runde wird die Chance grösser"). 0,12 → 0,06 (combat-designer '
lib/core/tuning/dials.dart:1415: 'kaum zwei Züge, Riders bewegten die Siegchance < 3 Pp.'
lib/core/tuning/dials.dart:1436: 'Die Heilchance wächst nie über diesen Wert hinaus, egal wie '
lib/core/tuning/game_tuning.dart:219: 'Speichern fehlgeschlagen: $e'
```
</details>

## 3. Smoke-Test-Befunde (vorher → nachher)

Vorher (Lauf 1, ohne Textskala): energy, work, housing, bag, crafting, market, profile (schon 932x430), profile_settings, social, guild (ab 844x390), hatchery (ab 740x360), creature_detail, type_chart; danach dlg_building_castle 568x320 und visit_city 568x320.

Nachher: alle 61 Fälle × 6 harte Viewports ohne Layout-Fehler. Weiche Stufe Text ×1,3 (im Spiel nicht erreichbar, VoxelTextScaler): Rest-Befunde in creature_detail (568), dlg_building_castle/heal/work, dlg_building_preview — dokumentiert in problems.txt, kein Testabbruch.
