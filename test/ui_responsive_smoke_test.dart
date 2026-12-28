import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:supabase_flutter/supabase_flutter.dart';

import 'package:boddygame/core/theme/app_theme.dart';
import 'package:boddygame/core/theme/voxel_kit.dart' show VoxelTextScaler;
import 'package:boddygame/features/settlement/energy_screen.dart';
import 'package:boddygame/features/settlement/work_screen.dart';
import 'package:boddygame/features/creatures/teams_screen.dart';
import 'package:boddygame/features/auth/auth_screens.dart';
import 'package:boddygame/features/avatar/hero_creator_screen.dart';
import 'package:boddygame/features/avatar/portrait_picker_screen.dart';
import 'package:boddygame/features/creatures/bestiary_screen.dart';
import 'package:boddygame/features/creatures/collection_screen.dart';
import 'package:boddygame/features/creatures/combat_school_screen.dart';
import 'package:boddygame/features/creatures/creature_detail_screen.dart';
import 'package:boddygame/features/creatures/egg_picker_screen.dart';
import 'package:boddygame/features/creatures/expeditions_screen.dart';
import 'package:boddygame/features/creatures/hatchery_screen.dart';
import 'package:boddygame/features/creatures/healing_hut_screen.dart';
import 'package:boddygame/features/creatures/lair_screen.dart';
import 'package:boddygame/features/creatures/monster_picker_screen.dart';
import 'package:boddygame/features/creatures/overworld_screen.dart';
import 'package:boddygame/features/creatures/services/creatures_controller.dart';
import 'package:boddygame/features/creatures/survival_screen.dart';
import 'package:boddygame/features/creatures/widgets/type_chart_screen.dart';
import 'package:boddygame/features/guild/guild_screen.dart';
import 'package:boddygame/features/settlement/assign_workers_screen.dart';
import 'package:boddygame/features/settlement/bag_screen.dart';
import 'package:boddygame/features/settlement/caravan_picker_screen.dart';
import 'package:boddygame/features/settlement/crafting_screen.dart';
import 'package:boddygame/features/settlement/data/building_definitions.dart';
import 'package:boddygame/features/settlement/management_screen.dart';
import 'package:boddygame/features/settlement/market_screen.dart';
import 'package:boddygame/features/settlement/profile_screen.dart';
import 'package:boddygame/features/settlement/resource_detail_screen.dart';
import 'package:boddygame/features/settlement/resources_screen.dart';
import 'package:boddygame/features/settlement/settlement_controller.dart';
import 'package:boddygame/features/social/social_screen.dart';

import 'package:boddygame/core/theme/ui_kit.dart';
import 'package:boddygame/features/common/widgets/kit_page.dart';
import 'package:boddygame/features/common/widgets/kit_parts.dart';
import 'package:boddygame/features/creatures/widgets/stars_overview.dart';
import 'package:boddygame/features/onboarding/intro_graduation_dialog.dart';
import 'package:boddygame/features/onboarding/starter_welcome_dialog.dart';
import 'package:boddygame/features/settlement/sheets/building_detail_dialog.dart';
import 'package:boddygame/features/settlement/sheets/building_preview_dialog.dart';
import 'package:boddygame/features/settlement/sheets/building_upgrade_sheet.dart';

import 'package:boddygame/features/creatures/battle_prep_screen.dart';
import 'package:boddygame/features/creatures/battle_screen.dart';
import 'package:boddygame/features/creatures/models/combatant.dart';
import 'package:boddygame/features/creatures/services/battle_rewards.dart';
import 'package:boddygame/features/creatures/models/species_def.dart';
import 'package:boddygame/features/creatures/starter_preview_screen.dart';
import 'package:boddygame/features/social/visit_city_screen.dart';

import 'package:boddygame/features/common/events/notification_button.dart';
import 'package:boddygame/features/onboarding/username_prompt_dialog.dart';

import 'dart:math' as math;
import 'package:boddygame/features/creatures/capture_bar_screen.dart';
import 'package:boddygame/features/creatures/capture_encounter_screen.dart';
import 'package:boddygame/features/creatures/egg_detail_screen.dart';
import 'package:boddygame/features/creatures/pvp_lobby_screen.dart';
import 'package:boddygame/features/settlement/widgets/building_carousel.dart';

import 'package:boddygame/features/dev/fx_lab_screen.dart';
import 'package:boddygame/features/onboarding/intro_card_panel.dart';

import 'ui_smoke_fixture.dart';
import 'ui_smoke_seeds.dart';

/// Opens a dialog on the first frame over an empty menu ground.
class _DialogHost extends StatefulWidget {
  final void Function(BuildContext) open;
  const _DialogHost({required this.open});
  @override
  State<_DialogHost> createState() => _DialogHostState();
}

class _DialogHostState extends State<_DialogHost> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) widget.open(context);
    });
  }

  @override
  Widget build(BuildContext context) => const Scaffold(body: MenuGround());
}

/// THE RESPONSIVE SMOKE TEST (UI pass 2026-12-24).
///
/// Pumps every main screen that can be built without a live Supabase in the
/// whole viewport matrix of docs/design_system.md (landscape phones from the
/// 932x430 reference down to 568x320, plus a notch inset and a 1.3x larger
/// text) and fails on any layout exception — an overflow stripe, an unbounded
/// constraint, a hit-test-less button half outside its parent.
///
/// `SMOKE_OUT=<dir>` also writes a PNG of every case, for looking at.
class Viewport {
  final String name;
  final Size size;
  final double text;
  final double notch;
  const Viewport(this.name, this.size, {this.text = 1, this.notch = 0});
}

const kViewports = [
  Viewport('932x430', Size(932, 430)),
  Viewport('844x390', Size(844, 390)),
  Viewport('740x360', Size(740, 360)),
  Viewport('667x375', Size(667, 375)),
  Viewport('568x320', Size(568, 320)),
  Viewport('844x390_notch', Size(844, 390), notch: 44),
  Viewport('667x375_text13', Size(667, 375), text: 1.3),
  Viewport('568x320_text13', Size(568, 320), text: 1.3),
];

Future<List<String>> pumpMatrix(
  WidgetTester t,
  String name,
  Widget Function() page, {
  List<Viewport> viewports = kViewports,
}) async {
  final problems = <String>[];
  for (final v in viewports) {
    t.view.physicalSize = v.size * 2;
    t.view.devicePixelRatio = 2;
    final errors = <String>[];
    final old = FlutterError.onError;
    FlutterError.onError = (d) {
      final s = d.exceptionAsString().split('\n').first;
      // Where: the first lib/ location of the widget that caused it.
      final full = [
        d.toString(),
        for (final n in d.informationCollector?.call() ?? const <DiagnosticsNode>[])
          n.toStringDeep(),
      ].join('\n');
      final at = RegExp(r'lib/[A-Za-z0-9_/]+\.dart:\d+').firstMatch(full)?.group(0);
      errors.add(at == null ? s : '$s  [$at]');
      if (Platform.environment['SMOKE_DEBUG'] != null) debugPrint(full);
      // Hand it on too, so an UNCAUGHT async error (a request with no server
      // behind it) finds the binding in the state it expects; drained below.
      old?.call(d);
    };
    final key = GlobalKey();
    await t.pumpWidget(
      MaterialApp(
        debugShowCheckedModeBanner: false,
        theme: buildParchmentTheme(),
        builder: (context, child) => MediaQuery(
          data: MediaQuery.of(context).copyWith(
            textScaler: VoxelTextScaler(factor: 1.12 * v.text),
            padding: EdgeInsets.symmetric(horizontal: v.notch),
            viewPadding: EdgeInsets.symmetric(horizontal: v.notch),
          ),
          child: RepaintBoundary(key: key, child: child),
        ),
        home: page(),
      ),
    );
    for (var i = 0; i < 6; i++) {
      // Real time for asset decodes, fake time for animations and timers.
      await t.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 40)));
      await t.pump(const Duration(milliseconds: 100));
      t.takeException();
    }
    final out = Platform.environment['SMOKE_OUT'];
    if (out != null) {
      await t.runAsync(() async {
        final b = key.currentContext!.findRenderObject()! as RenderRepaintBoundary;
        final img = await b.toImage(pixelRatio: 1);
        final data = await img.toByteData(format: ui.ImageByteFormat.png);
        File('$out/${name}_${v.name}.png').writeAsBytesSync(data!.buffer.asUint8List());
      });
    }
    // Unmount before the next size so timers and listeners are released.
    await t.pumpWidget(const SizedBox());
    t.takeException();
    FlutterError.onError = old;
    for (final e in errors.toSet()) {
      // No server in this test: a failed request (and a null session read
      // after it) is expected, not a layout finding.
      if (RegExp('Postgrest|Socket|ClientException|AuthException|Realtime').hasMatch(e)) continue;
      // Text x1.3 is a SOFT step: the app's VoxelTextScaler ignores the
      // system font size, so no player reaches it today. Reported, not failed.
      problems.add('${v.text != 1 ? 'soft ' : ''}$name @ ${v.name}: $e');
    }
  }
  // A page that opened a realtime channel (PvP lobby) leaves the client's
  // reconnect timer behind: drop it, or the test fails on a pending timer.
  try {
    final rt = Supabase.instance.client.realtime;
    await t.runAsync(() async => Supabase.instance.client.removeAllChannels());
    rt.disconnect();
  } catch (_) {}
  await t.pump(const Duration(seconds: 2));
  t.view.reset();
  return problems;
}

void main() {
  setUpAll(() async {
    final out = Platform.environment['SMOKE_OUT'];
    if (out != null) Directory(out).createSync(recursive: true);
    SharedPreferences.setMockInitialValues({});
    try {
      await Supabase.initialize(url: 'http://127.0.0.1:9', publishableKey: 'smoke');
    } catch (_) {}
  });
  setUp(seedSmokeFixture);

  final cases = <String, Widget Function()>{
    'energy': () => const EnergyScreen(),
    'work': () => const WorkScreen(),
    'housing': () => const WorkScreen(startOn: WorkTab.housing),
    'teams': () => const TeamsScreen(),
    'resources': () => const ResourcesScreen(),
    'resource_wood': () => const ResourceDetailScreen(resourceId: 'wood', emoji: '🪵', title: 'Wood'),
    'management': () => const ManagementScreen(),
    'bag': () => const BagScreen(),
    'crafting': () => const CraftingScreen(),
    'market': () => const MarketScreen(),
    'healing': () => const HealingHutScreen(),
    'collection': () => const CollectionScreen(),
    'bestiary': () => const BestiaryScreen(),
    'combat_school': () => const CombatSchoolScreen(),
    'expeditions': () => const ExpeditionsScreen(),
    'survival': () => const SurvivalScreen(),
    'overworld': () => const OverworldScreen(),
    'profile': () => const ProfileScreen(),
    'profile_settings': () => const ProfileScreen(startOnSettings: true),
    'social': () => const SocialScreen(),
    'guild': () => const GuildScreen(),
    'lair': () => const LairScreen(),
    'hatchery': () => const HatcheryScreen(),
    'breeding': () => const HatcheryScreen(startOn: NurseryTab.breeding),
    'egg_picker': () => const EggPickerScreen(),
    'caravan_picker': () => const CaravanPickerScreen(),
    'creature_detail': () => const CreatureDetailScreen(creatureId: 'm0'),
    'creature_detail_lvl': () => const CreatureDetailScreen(creatureId: 'm5'),
    'type_chart': () => const TypeChartScreen(),
    'portrait_picker': () => const PortraitPickerScreen(),
    'hero_creator': () => const HeroCreatorScreen(),
    'login': () => const LoginScreen(),
    'picker': () => MonsterPickerScreen(
      title: 'Pick a monster',
      options: CreaturesController().creatures,
    ),
    'assign_workers': () {
      final s = SettlementController();
      final b = s.buildings.firstWhere((b) => b.id == 'work1');
      final role = placedDefOf(b)!.workshops.first;
      return AssignWorkersScreen(ctrl: s, building: b, role: role);
    },
  };

  cases['arena'] = () => SocialScreen(
    controller: SmokeSocialController()..loading = false,
    startPane: 'arena',
    arenaSeed: smokeArenaSeed(),
  );
  cases['arena_empty'] = () => SocialScreen(
    controller: SmokeSocialController()..loading = false,
    startPane: 'arena',
    arenaSeed: smokeArenaSeed(empty: true),
  );
  cases['fx_lab'] = () => const FxLabScreen();
  cases['reset_password'] = () => ResetPasswordScreen(onDone: () {});
  cases['intro_card'] = () => Scaffold(
    body: Stack(children: [
      const Positioned.fill(child: MenuGround()),
      Align(
        alignment: Alignment.centerLeft,
        child: IntroCardPanel(ctrl: SettlementController(), onNavigate: (_) {}),
      ),
    ]),
  );
  seedGuildSingletons();
  for (final tab in ['overview', 'tower', 'members', 'chat', 'help', 'board', 'boss', 'ranking', 'requests', 'manage']) {
    cases['guild_$tab'] = () => GuildScreen(seed: smokeGuildSeed(tab));
  }
  cases['guild_nogang'] = () => GuildScreen(seed: smokeNoGuildSeed());
  cases['guild_found'] = () => const GuildScreen(seed: smokeCreateGuildSeed);

  // The fight and its preparation.
  List<Combatant> foes() => [
    for (var i = 0; i < 3; i++)
      Combatant.fromSpecies(kSpeciesDefs.values.elementAt(i), level: 12 + i, id: 'e$i'),
  ];
  cases['battle_prep'] = () => BattlePrepScreen(
    title: 'Battle 18 · The Long Road of Featherstonehaugh',
    enemies: foes(),
    partySize: 3,
    rewards: const [RewardLine('🪵', '1 234 567 wood for the long road'), RewardLine('👑', 'Region legendary + the next region opens')],
  );
  cases['battle'] = () => BattleScreen(
    warmUp: true,
    team: CreaturesController().creatures.take(3).toList(),
    enemies: foes(),
  );
  cases['egg_detail'] = () => const EggDetailScreen(eggId: 'egg2');
  cases['capture_encounter'] = () => CaptureEncounterScreen(expedition: smokeHunt());
  cases['capture_bar'] = () => CaptureBarScreen(
    wild: Combatant.fromSpecies(kSpeciesDefs['voltglider']!, level: 14, id: 'w'),
    catcher: Combatant.fromSpecies(kSpeciesDefs['blazeling']!, level: 31, id: 'c'),
    rng: math.Random(1),
    deterministicCombat: true,
    itemStart: 0.3,
  );
  cases['pvp_lobby'] = () => PvpLobbyScreen(match: smokeMatch(), opponentName: kLongName, myIdForTest: 'u');
  cases['build_carousel'] = () => Scaffold(
    body: Stack(children: [
      const Positioned.fill(child: MenuGround()),
      Positioned(left: 0, right: 0, bottom: 0, child: BuildingCarousel(
        ctrl: SettlementController(),
        onPlace: (_) {},
        onRoads: () {},
        onLayout: () {},
      )),
    ]),
  );
  cases['starter_preview'] = () =>
      StarterPreviewScreen(species: kSpeciesDefs['blazeling']!);
  cases['visit_city'] = () =>
      const VisitCityScreen(friendUserId: 'f', friendName: kLongName, record: '1240 · 12W 5L');

  // Dialogs and sheets, opened over a plain page on the first frame.
  const longText =
      'This cannot be undone. Everything this monster has learned, every '
      'level and every gene goes with it, and the room it held in the '
      'housing becomes free again for the next one you catch or hatch.';
  final dialogs = <String, void Function(BuildContext)>{
    'dlg_confirm': (c) => kitConfirm(c,
        title: 'Release Sir Reginald Featherstonehaugh III?',
        message: longText, confirmLabel: 'Release', danger: true),
    'dlg_prompt': (c) => kitPrompt(c, title: 'Rename your monster', hint: 'A name'),
    'dlg_choose': (c) => kitChoose<int>(c, title: 'Pick a team',
        options: [for (var i = 0; i < 9; i++) (i, 'Team number ${i + 1}')]),
    'dlg_kit': (c) => showDialog<void>(context: c, builder: (_) => KitDialog(
        title: 'What happened while you were away',
        child: SingleChildScrollView(child: Padding(
          padding: const EdgeInsets.all(16),
          child: Text('$longText $longText $longText'),
        )))),
    'dlg_building_castle': (c) {
      final s = SettlementController();
      showBuildingDetailDialog(c, s, s.buildings.first);
    },
    'dlg_building_heal': (c) {
      final s = SettlementController();
      showBuildingDetailDialog(c, s, s.buildings.firstWhere((b) => b.id == 'heal1'));
    },
    'dlg_building_work': (c) {
      final s = SettlementController();
      showBuildingDetailDialog(c, s, s.buildings.firstWhere((b) => b.id == 'work1'));
    },
    'dlg_building_site': (c) {
      final s = SettlementController();
      showBuildingDetailDialog(c, s, s.buildings.firstWhere((b) => b.id == 'train1'));
    },
    'dlg_upgrade_sheet': (c) => showBuildingUpgradeSheet(c, kBuildingDefs['workshop']!),
    'dlg_building_preview': (c) => showBuildingPreview(c, SettlementController(),
        kBuildingDefs['scout_post']!, onBuild: () {}),
    'dlg_starter_welcome': (c) => showStarterWelcome(c, CreaturesController().creatures[1]),
    'dlg_graduation': (c) => showIntroGraduation(c),
    'dlg_stars': (c) => showStarsOverview(c, stars: const {1: 3, 2: 2, 3: 1}, battlesCleared: 17),
    'dlg_events': (c) => showEventSheet(c),
    'dlg_username': (c) => showDialog<void>(context: c, builder: (d) => Dialog(
        backgroundColor: Colors.transparent,
        child: UsernamePromptCard(save: (_) async {}, onDone: () {}))),
  };
  for (final d in dialogs.entries) {
    cases[d.key] = () => _DialogHost(open: d.value);
  }

  // SMOKE_ONLY=a,b runs just those cases (a quick re-check after a fix).
  final only = Platform.environment['SMOKE_ONLY']?.split(',');
  for (final c in cases.entries) {
    if (only != null && !only.contains(c.key)) continue;
    testWidgets('responsive: ${c.key}', (t) async {
      final problems = await pumpMatrix(t, c.key, c.value);
      final out = Platform.environment['SMOKE_OUT'];
      if (out != null) {
        File('$out/problems.txt').writeAsStringSync(
          '${c.key}: ${problems.isEmpty ? 'OK' : '\n  ${problems.join('\n  ')}'}\n',
          mode: FileMode.append,
        );
      }
      final hard = problems.where((p) => !p.startsWith('soft ')).toList();
      expect(hard, isEmpty, reason: hard.join('\n'));
    });
  }
}
