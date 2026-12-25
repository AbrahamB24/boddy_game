import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/core/tuning/game_tuning.dart';
import 'package:boddygame/core/tuning/level_curve.dart';
import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/settlement/data/building_definitions.dart';
import 'package:boddygame/features/settlement/data/building_effects.dart';

// 80 levels, 20 monsters (user 2026-12-22, docs/balancing.md §14): "Alle
// Gebäude können bis maximal Level 80 gehen und maximal 20 Monster haben. Mit
// jedem Äraaufstieg werden die nächsten 10 Level freigeschaltet für Monster
// und Gebäude."
void main() {
  setUp(() => GameTuning.i.debugClear());
  tearDown(() => GameTuning.i.debugClear());

  Iterable<BuildingDef> upgradable() => kFallbackBuildingDefs.values.where(
    (d) =>
        !d.isRoad &&
        !d.isBuildPlot &&
        !d.isMainBuilding &&
        d.id != kGuildHallBuildingId,
  );

  int seatsAt(BuildingDef d, int level) =>
      d.workshops.fold(0, (s, r) => s + effectiveSlots(r, level));

  test('every building: cap = era × 10, 80 in era VIII', () {
    for (final d in upgradable()) {
      for (var era = d.startRegionOrder; era <= 8; era++) {
        expect(maxBuildingLevelFor(d, era), era * 10, reason: '${d.id} era $era');
      }
    }
    expect(kMaxBuildingLevel, 80);
    // The monsters follow the same rule.
    for (var era = 1; era <= 8; era++) {
      expect(creatureLevelCap(era), era * 10);
    }
  });

  test('every building with posts stations exactly 20 at level 80, '
      'monotone, at most +1 per level, 1 at level 1', () {
    for (final d in upgradable().where((d) => d.workshops.isNotEmpty)) {
      expect(seatsAt(d, 80), kMaxSeatsPerBuilding, reason: d.id);
      expect(seatsAt(d, 1), d.workshops.length, reason: d.id);
      for (var l = 2; l <= 80; l++) {
        final step = seatsAt(d, l) - seatsAt(d, l - 1);
        expect(step, inInclusiveRange(0, d.workshops.length),
            reason: '${d.id} L$l');
      }
    }
  });

  test('the three seat curves differ (not one distribution for all)', () {
    final atL10 = {for (final c in SeatCurve.values) c: c.seatsAt(10)};
    expect(atL10, {SeatCurve.early: 6, SeatCurve.even: 3, SeatCurve.late: 2});
    final atL40 = {for (final c in SeatCurve.values) c: c.seatsAt(40)};
    expect(atL40, {SeatCurve.early: 13, SeatCurve.even: 10, SeatCurve.late: 8});
    for (final c in SeatCurve.values) {
      expect(c.seatsAt(1), 1);
      expect(c.seatsAt(80), 20);
    }
  });

  test('era-I settlement end state: seats ≈ the roster a 6-day player has', () {
    // The sim_aera1.js day-7 layout (docs/qa/balance/2026-12-16-aera1).
    const layout = {
      'healing_hut': [7],
      'scout_post': [10],
      'fish_shop': [6],
      'small_wood_camp': [6, 6],
      'builder_camp': [5],
      'small_quarry': [6, 6],
      'gold_vault': [7],
      'storehouse': [6, 6],
      'hatchery': [6],
      'breeding_hut': [6],
    };
    var seats = 0;
    layout.forEach((id, levels) {
      for (final l in levels) {
        seats += seatsAt(kFallbackBuildingDefs[id]!, l);
      }
    });
    // Was 62 (a seat per level). A 6-day active player owns ~35-45 monsters.
    expect(seats, inInclusiveRange(36, 45));
  });

  test('nothing explodes at level 80; era I (L1–10) is unchanged', () {
    for (final d in upgradable()) {
      for (var l = 1; l <= 80; l++) {
        for (final v in d.resourceCostAt(l).values) {
          expect(v.isFinite && v < 1e6, isTrue, reason: '${d.id} L$l cost $v');
        }
        final t = d.constructionSecondsAt(l);
        expect(t, lessThan(15 * 86400), reason: '${d.id} L$l time ${t / 3600} h');
        // Idle base: L80 at most ~30× L10 (×1.3^0.18 a level past 10, ≈ ×1.6
        // an era) — not the 10⁸× the straight ×1.3^(L−1) curve gave.
        final i10 = d.idleProductionAt(10);
        d.idleProductionAt(l).forEach((res, v) {
          expect(v, lessThanOrEqualTo(i10[res]! * 30),
              reason: '${d.id} L$l idle $res $v');
        });
      }
    }
    // Era-I curve exactly as before up to level 10.
    expect(lateLevelExponent(10), 9);
    expect(lateLevelExponent(1), 0);
    final camp = kFallbackBuildingDefs['small_wood_camp']!;
    expect(camp.resourceCostAt(10)['wood'], closeTo(120 * 14.89, 1));
    expect(camp.constructionSecondsAt(10) / 3600, closeTo(11.0, 0.1));
    // Level 11 restarts in era-II materials; level 80 stays a few days.
    expect(camp.resourceCostAt(11).keys, containsAll(['wood', 'stone', 'frame']));
    expect(camp.resourceCostAt(11).keys, isNot(contains('clay')), reason: 'pyramid: the raw is inside the brick');
    // bandTimeStep 1.25 → 1.45 (2026-12-24): the last level of a small camp takes ~6.2 days.
    expect(camp.constructionSecondsAt(80) / 86400, closeTo(6.2, 0.3));
    // Work XP stays far below the Training Grounds (250/h) at level 80.
    expect(const XpConfig().workXpAt(80), lessThan(40));
  });

  test('an era-II building pays more for its second band of era-II levels', () {
    final ws = kFallbackBuildingDefs['workshop']!;
    expect(ws.resourceCostAt(11)['wood']!,
        greaterThan(ws.resourceCostAt(1)['wood']!));
    expect(ws.resourceCostAt(10)['wood']!,
        greaterThan(ws.resourceCostAt(11)['wood']!));
  });

  test('service caps by era end (L10 … L80)', () {
    int at(String id, int Function(BuildingDef, int) f, int l) =>
        f(kFallbackBuildingDefs[id]!, l);
    List<int> ladder(String id, int Function(BuildingDef, int) f) => [
      for (var e = 1; e <= 8; e++) at(id, f, e * 10),
    ];
    expect(ladder('healing_hut', (d, l) => d.healSlotsAt(l)),
        [4, 5, 6, 7, 7, 8, 9, 9]);
    expect(ladder('builder_camp', (d, l) => d.buildSlotsAt(l)),
        [2, 2, 3, 3, 3, 4, 4, 4]);
    expect(ladder('breeding_hut', (d, l) => d.concurrentJobsAt(l)),
        [3, 4, 4, 5, 6, 6, 7, 8]);
    expect(ladder('trading_post', (d, l) => d.tradePercentAt(l).round()),
        [7, 10, 12, 15, 17, 20, 22, 25]);
    // Housing: pens no longer ride the +50 %/level curve to 1 000.
    expect(at('pen_a_e2', (d, l) => d.effectAt('housing', '', 2, level: l).round(), 80), 85);
    expect(at('large_house', (d, l) => d.effectAt('housing', '', 1, level: l).round(), 10), 32);
  });
}
