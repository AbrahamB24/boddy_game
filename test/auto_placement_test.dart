import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/settlement/data/building_definitions.dart';
import 'package:boddygame/features/settlement/data/building_model.dart'
    show entranceRoadCell, entrancesFor;
import 'package:boddygame/features/settlement/models/placed_building.dart';
import 'package:boddygame/features/settlement/settlement_controller.dart';

// ── Building puts it ON THE MAP (user 2026-07-30) ────────────
// "wenn ich beim app ein gebäude baue, soll dies einfach auf die map kommen,
// damit ich es dann verschieben kann. Aktuell muss ich einen punkt auswählen, um
// es direkt zu bauen, ich will es aber schieben können."
//
// So the purchase needs a spot of its own, and the spot has to be one the game
// would have accepted from the player — otherwise "it just appears" becomes "it
// appears somewhere illegal and then refuses to work".
void main() {
  PlacedBuilding placed(String id, String type, int x, int y) => PlacedBuilding(
    id: id,
    settlementId: 's',
    buildingTypeId: type,
    gridX: x,
    gridY: y,
    level: 1,
    constructionSecondsRequired: 0,
    constructionSecondsBuilt: 0,
    isComplete: true,
    placedAt: DateTime.utc(2026),
  );

  late SettlementController ctrl;

  setUp(() {
    ctrl = SettlementController();
    ctrl.buildings = [];
  });

  tearDown(() => ctrl.buildings = []);

  test('an empty settlement has room, and the spot is a LEGAL one', () {
    final spot = ctrl.firstFreeSpotFor('small_house');
    expect(spot, isNotNull);
    // The one rule that matters: the game would have accepted this from a tap.
    expect(ctrl.isPlacementValid('small_house', spot!.$1, spot.$2), isTrue);
  });

  test('the spot lands NEAR THE HALL, not in whichever corner scans first', () {
    // It has to appear where the player is already looking — a building dropped
    // in the far corner of the plot reads as "nothing happened".
    final hallDef = kFallbackBuildingDefs.values.firstWhere((d) => d.isMainBuilding);
    ctrl.buildings = [placed('h', hallDef.id, kInitialPlotX + 8, kInitialPlotY + 8)];
    final spot = ctrl.firstFreeSpotFor('small_house')!;
    final hutDef = kFallbackBuildingDefs['small_house']!;
    final dx = (spot.$1 + hutDef.gridW / 2) - (kInitialPlotX + 8 + hallDef.gridW / 2);
    final dy = (spot.$2 + hutDef.gridH / 2) - (kInitialPlotY + 8 + hallDef.gridH / 2);
    // Adjacent-ish: within about one hall-width of its centre, not the 20+
    // cells the plot is wide. Scaled off the hall's OWN size (not a fixed
    // cell count) so a future footprint change — like the 5x5→10x10 castle
    // rebuild that broke the old fixed bound of 6 — doesn't retrip this.
    final bound = hallDef.gridW.toDouble();
    expect(dx.abs(), lessThan(bound), reason: 'dx=$dx');
    expect(dy.abs(), lessThan(bound), reason: 'dy=$dy');
  });

  test('the door of the auto spot can reach the castle gates by road', () {
    // Master run 2026-12-24: a Scout Post landed at a spot whose door cell was
    // legal ground but walled off from every gate — no road could ever join it,
    // so it granted no expedition slots.
    final hallDef = kFallbackBuildingDefs.values.firstWhere(
      (d) => d.isMainBuilding,
    );
    final hx = kInitialPlotX + 8, hy = kInitialPlotY + 8;
    ctrl.buildings = [placed('h', hallDef.id, hx, hy)];
    for (final type in ['small_wood_camp', 'scout_post', 'fish_shop']) {
      final spot = ctrl.firstFreeSpotFor(type);
      if (spot == null) continue;
      final def = kFallbackBuildingDefs[type]!;
      final doors = entrancesFor(def.artId, def.gridW, def.gridH);
      if (doors == null || doors.isEmpty) continue;
      // Flood from the hall's gates over ground a road could take.
      final seen = <int>{};
      final queue = <(int, int, int)>[];
      final gates = entrancesFor(hallDef.artId, hallDef.gridW, hallDef.gridH)!;
      for (final g in gates) {
        final (x, y) = entranceRoadCell(g, hx, hy);
        if (ctrl.isPlacementValid('road', x, y) && seen.add(y * 1000 + x)) {
          queue.add((x, y, 0));
        }
      }
      var reached = false;
      final doorCells = {
        for (final d in doors)
          () {
            final (x, y) = entranceRoadCell(d, spot.$1, spot.$2);
            return y * 1000 + x;
          }(),
      };
      for (var i = 0; i < queue.length && !reached; i++) {
        final (x, y, d) = queue[i];
        if (doorCells.contains(y * 1000 + x)) reached = true;
        if (d >= 14) continue;
        for (final (dx, dy) in const [(1, 0), (-1, 0), (0, 1), (0, -1)]) {
          final nx = x + dx, ny = y + dy;
          if (nx < 0 || ny < 0) continue;
          if (ctrl.isPlacementValid('road', nx, ny) && seen.add(ny * 1000 + nx)) {
            queue.add((nx, ny, d + 1));
          }
        }
      }
      expect(reached, isTrue, reason: '$type at $spot is cut off from the gates');
    }
  });

  test('it does not overlap what is already standing', () {
    final spot = ctrl.firstFreeSpotFor('small_house')!;
    ctrl.buildings = [placed('a', 'small_house', spot.$1, spot.$2)];
    final next = ctrl.firstFreeSpotFor('small_house')!;
    expect(next, isNot(spot));
    expect(ctrl.isPlacementValid('small_house', next.$1, next.$2), isTrue);
  });

  test('a FULL settlement answers null — which is a real answer', () {
    // Paved over: the screen turns this into "no free space — a Building Plot
    // makes room" instead of placing something on top of something else.
    ctrl.buildings = [
      for (var x = kInitialPlotX; x < kInitialPlotX + kInitialPlotSize; x++)
        for (var y = kInitialPlotY; y < kInitialPlotY + kInitialPlotSize; y++)
          placed('r_${x}_$y', 'road', x, y),
    ];
    expect(ctrl.firstFreeSpotFor('small_house'), isNull);
  });

  test('a BUILD PLOT is not auto-placed — it has no spot inside the region', () {
    // A plot must go on NEW ground (placeBuilding refuses one inside the region)
    // and can never be moved afterwards, so the screen keeps asking the player
    // where it goes. This pins WHY: scanning the buildable region finds nothing
    // for it, so a caller that forgot the special case gets null, not a wrong
    // spot.
    final plot = kFallbackBuildingDefs.values.firstWhere((d) => d.isBuildPlot);
    expect(ctrl.firstFreeSpotFor(plot.id), isNull);
  });

  // Balance run 2026-12-09: the nearest legal cell put the Fish Shop's and the
  // Scout Post's DOOR against the Castle wall — never road-connected, so no
  // fish and no expedition slots for a new player. The auto spot now prefers a
  // door that opens onto a road, then one whose cell can still take a road.
  test('the auto spot never turns its DOOR to a blocked cell', () {
    final hallDef = kFallbackBuildingDefs.values.firstWhere((d) => d.isMainBuilding);
    ctrl.buildings = [placed('h', hallDef.id, kInitialPlotX + 8, kInitialPlotY + 8)];
    for (final type in ['fish_shop', 'scout_post', 'small_wood_camp', 'small_quarry']) {
      final def = kFallbackBuildingDefs[type]!;
      final doors = entrancesFor(def.artId, def.gridW, def.gridH);
      if (doors == null) continue;
      final spot = ctrl.firstFreeSpotFor(type)!;
      final ok = doors.any((e) {
        final (rx, ry) = entranceRoadCell(e, spot.$1, spot.$2);
        return ctrl.isPlacementValid('road', rx, ry);
      });
      expect(ok, isTrue, reason: '$type at $spot: no door cell takes a road');
    }
  });

  test('a door already on a road wins over a nearer roadless spot', () {
    final hallDef = kFallbackBuildingDefs.values.firstWhere((d) => d.isMainBuilding);
    ctrl.buildings = [placed('h', hallDef.id, kInitialPlotX + 8, kInitialPlotY + 8)];
    final def = kFallbackBuildingDefs['fish_shop']!;
    final doors = entrancesFor(def.artId, def.gridW, def.gridH);
    if (doors == null) return;
    final first = ctrl.firstFreeSpotFor('fish_shop')!;
    // Occupy the nearest spot, lay a road in front of the next one's door.
    ctrl.buildings = [...ctrl.buildings, placed('x', 'fish_shop', first.$1, first.$2)];
    final second = ctrl.firstFreeSpotFor('fish_shop')!;
    final (rx, ry) = entranceRoadCell(doors.first, second.$1, second.$2);
    ctrl.buildings = [
      ctrl.buildings.first,
      placed('r', 'road', rx, ry),
    ];
    final pick = ctrl.firstFreeSpotFor('fish_shop')!;
    final onRoad = doors.any((e) => entranceRoadCell(e, pick.$1, pick.$2) == (rx, ry));
    expect(onRoad, isTrue, reason: 'picked $pick, road at ($rx,$ry)');
  });

  test('an unknown type asks for nothing', () {
    expect(ctrl.firstFreeSpotFor('not_a_building'), isNull);
  });
}
