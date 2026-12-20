import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:boddygame/core/theme/ui_kit.dart' show EmptySeat;

import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/creatures/models/creature_instance.dart';
import 'package:boddygame/features/creatures/services/creatures_controller.dart';
import 'package:boddygame/features/settlement/assign_workers_screen.dart';
import 'package:boddygame/features/settlement/data/building_definitions.dart';
import 'package:boddygame/features/settlement/models/placed_building.dart';
import 'package:boddygame/features/settlement/settlement_controller.dart';

// The work-post page ("Sitze + Liste", user 2026-09-22 — a bottom sheet before),
// first rebuilt on 2026-07-26: "Ich brauche sicher eine Anzeige, welche bereits
// hier arbeiten und einen Plus Button um hinzuzufügen. Die Monster werden dann
// nach ihrem entsprechenden Stat geordnet angezeigt, wobei diese, welche am
// Arbeiten sind an einem anderen Ort speziell markiert werden."
//
// Four things, and each one is a test below: the seats are their own card, the
// roster (everyone else) is ranked by THIS post's stat and always on screen
// beneath it, a monster posted somewhere else says where, and a seat says what
// its monster makes here per hour.

const _camp = 'camp';
const _mill = 'mill';

PlacedBuilding _placed(
  String id,
  String type, {
  int gridX = 0,
  int gridY = 0,
}) => PlacedBuilding(
  id: id,
  settlementId: 's',
  buildingTypeId: type,
  gridX: gridX,
  gridY: gridY,
  level: 1,
  constructionSecondsRequired: 0,
  constructionSecondsBuilt: 0,
  isComplete: true,
  placedAt: DateTime.utc(2026),
);

// A swap actually PERSISTS an assignment (not just pre-seeded test fixture
// state), and assignCreatureToWorkshop refuses that unless the building is
// connected to the Main Hall by road — same layout pattern as
// heal_direct_to_treatment_test.dart. Camp sits right of the road, mill below
// it, both touching the same road cell.
List<PlacedBuilding> _connectedLayout() {
  final hallDef = kBuildingDefs.values.firstWhere((d) => d.isMainBuilding);
  final roadDef = kBuildingDefs.values.firstWhere((d) => d.isRoad);
  const hx = 10, hy = 10;
  // in front of the hall's EAST GATE, four cells down its side (the road
  // network starts at the gates, user 2026-11-03)
  final rx = hx + hallDef.gridW, ry = hy + 4;
  return [
    _placed('hall', hallDef.id, gridX: hx, gridY: hy),
    _placed('road', roadDef.id, gridX: rx, gridY: ry),
    _placed('b_camp', _camp, gridX: rx + 1, gridY: ry),
    _placed('b_mill', _mill, gridX: rx, gridY: ry + 1),
  ];
}

CreatureInstance _mob(
  String id, {
  required int production,
  int level = 5,
  String? postedTo,
}) {
  final c = CreatureInstance(
    id: id,
    userId: 'u',
    speciesId: id,
    gender: CreatureGender.male,
    statBase: {CreatureStat.production: production.toDouble()},
    statSlope: const {},
  );
  c.level = level;
  if (postedTo != null) {
    c.assignedBuildingId = postedTo;
    c.assignedStat = CreatureStat.production;
  }
  return c;
}

const _role = WorkshopRole(
  stat: CreatureStat.production,
  resource: 'wood',
  slots: 3,
);

BuildingDef _def(String id, String name) => BuildingDef(
  id: id,
  name: name,
  color: const Color(0xFF000000),
  gridW: 1,
  gridH: 1,
  workshops: const [_role],
);

Future<void> _pump(WidgetTester tester, {String? swapId}) async {
  tester.view.physicalSize = const Size(932, 430);
  tester.view.devicePixelRatio = 1.0;
  addTearDown(tester.view.reset);
  final camp = SettlementController().buildings.firstWhere(
    (b) => b.id == 'b_camp',
  );
  await tester.pumpWidget(
    MaterialApp(
      home: AssignWorkersScreen(
        ctrl: SettlementController(),
        building: camp,
        role: _role,
        swapTargetId: swapId,
      ),
    ),
  );
  await tester.pumpAndSettle();
}

// A row past the seats card can start below the visible list; scroll it into view
// before tapping it.
Future<void> _tapVisible(WidgetTester tester, Finder finder) async {
  await tester.ensureVisible(finder);
  await tester.pumpAndSettle();
  await tester.tap(finder);
  await tester.pumpAndSettle();
}

void main() {
  setUp(() {
    kBuildingDefs
      ..[_camp] = _def(_camp, 'Lumber Camp')
      ..[_mill] = _def(_mill, 'Saw Mill');
    SettlementController().buildings = _connectedLayout();
    CreaturesController().creatures
      ..clear()
      ..addAll([
        _mob('worker', production: 18, postedTo: 'b_camp'),
        _mob('ace', production: 40),
        _mob('rookie', production: 5),
        _mob('busy', production: 25, postedTo: 'b_mill'),
      ]);
    CreaturesController().expeditionIds.clear();
  });

  tearDown(() {
    CreaturesController().creatures.clear();
    CreaturesController().expeditionIds.clear();
    SettlementController().buildings = [];
    kBuildingDefs
      ..remove(_camp)
      ..remove(_mill);
  });

  // ── Since 2026-12-05 there is no seats column: the roster takes the whole
  // width, the monster already working here is just a card marked "Posted
  // here", and a tap only PREVIEWS — the plate's button posts, swaps or removes.
  Finder tile(String id) => find.text(id);

  group('the roster is the whole page', () {
    testWidgets('every monster is a card, with where it stands', (
      tester,
    ) async {
      await _pump(tester);
      for (final id in ['ace', 'rookie', 'busy', 'worker']) {
        expect(find.text(id), findsOneWidget, reason: id);
      }
      expect(find.text('Posted here'), findsOneWidget);
      expect(find.text('At Saw Mill'), findsOneWidget);
      expect(find.text('Free'), findsNWidgets(2));
      // The seats card and its "n / n" count are gone.
      expect(find.byType(EmptySeat), findsNothing);
      expect(find.text('1 / 3'), findsNothing);
      expect(find.text('TOTAL HERE'), findsNothing);
      expect(tester.takeException(), isNull);
    });

    testWidgets('it is ranked by the stat of THIS post, best first', (
      tester,
    ) async {
      await _pump(tester);
      double x(String id) => tester.getTopLeft(tile(id)).dx;
      expect(x('ace'), lessThan(x('busy')));
      expect(x('busy'), lessThan(x('rookie')));
    });

    testWidgets('a card says what it yields, per hour', (tester) async {
      await _pump(tester);
      expect(find.textContaining('/h'), findsWidgets);
    });

    testWidgets('a hint tells you to tap a card', (tester) async {
      await _pump(tester);
      expect(find.textContaining('Tap a card'), findsOneWidget);
    });
  });

  group('tap previews, the button commits', () {
    testWidgets('a free monster is previewed, then posted', (tester) async {
      await _pump(tester);
      await _tapVisible(tester, tile('ace'));
      // Nothing changed yet.
      final ace = CreaturesController().creatures.firstWhere(
        (c) => c.id == 'ace',
      );
      expect(ace.assignedBuildingId, isNull);
      await _tapVisible(tester, find.text('Post here'));
      expect(ace.assignedBuildingId, 'b_camp');
    });

    testWidgets('the posted monster offers Remove from here', (tester) async {
      await _pump(tester);
      await _tapVisible(tester, tile('worker'));
      await _tapVisible(tester, find.text('Remove from here'));
      final worker = CreaturesController().creatures.firstWhere(
        (c) => c.id == 'worker',
      );
      expect(worker.assignedBuildingId, isNull);
      expect(find.text('Posted here'), findsNothing);
    });

    testWidgets('a swap replaces the monster, not adds to it', (
      tester,
    ) async {
      await _pump(tester, swapId: 'worker');
      await _tapVisible(tester, tile('ace'));
      await _tapVisible(tester, find.text('Change'));
      final byId = {for (final c in CreaturesController().creatures) c.id: c};
      expect(byId['ace']!.assignedBuildingId, 'b_camp');
      expect(byId['worker']!.assignedBuildingId, isNull);
    });
  });

  group('a monster that cannot work says why', () {
    testWidgets('being AWAY outranks the posting', (tester) async {
      CreaturesController().expeditionIds.add('busy');
      await _pump(tester);
      expect(find.text('Away'), findsOneWidget);
      expect(find.text('At Saw Mill'), findsNothing);
    });

    testWidgets('a posted monster that is away is flagged', (tester) async {
      // The failure this catches: the post looks staffed and yields nothing.
      CreaturesController().expeditionIds.add('worker');
      await _pump(tester);
      expect(find.text('Away'), findsOneWidget);
      expect(find.text('Posted here'), findsNothing);
    });
  });
}
