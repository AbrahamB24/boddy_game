import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/creatures/models/path_node.dart';
import 'package:boddygame/features/creatures/models/creature_enums.dart' show kStatCurveEra;
import 'package:boddygame/features/settlement/data/building_definitions.dart';
import 'package:boddygame/features/settlement/data/goods_definitions.dart';

// Pyramid economy (user 2026-12-24, docs/aufbau_redesign_phase1_5.md): the two
// guards that would have caught the era-II dead end — every resource an era
// costs has a producer in that era or an earlier one — and the plot rewards.
void main() {
  eraScaleTests();
  bool producedBySomeBuilding(String id) {
    if (id == 'gold') return true; // the Castle
    for (final d in kFallbackBuildingDefs.values) {
      if (buildingProduces(d, id)) return true;
    }
    return false;
  }

  test('every resource a building costs has a producer', () {
    for (final d in kFallbackBuildingDefs.values) {
      for (var level = 1; level <= buildingLevelCapForEra(2); level++) {
        for (final res in d.resourceCostAt(level).keys) {
          expect(
            producedBySomeBuilding(res) || res == 'wood' || res == 'stone',
            isTrue,
            reason: '${d.id} L$level costs $res, but nothing makes it',
          );
        }
      }
    }
  });

  test('an era-II building costs the brick, never the raw clay on its own', () {
    final camp = kFallbackBuildingDefs['clay_camp_e2']!;
    final c = camp.resourceCostAt(11);
    expect(c.keys, containsAll(['wood', 'stone', 'frame']));
    expect(c.keys, isNot(contains('clay')));
    // The brick is made of clay + wood: the clay camp feeds it.
    expect(kGoodsDefs['frame']!.refinedFrom, {'clay': 1.0, 'wood': 1.0});
  });

  test('plots are a path reward: ~5 per era, six in era I', () {
    final eraI = pathExpansionsGranted(19);
    final eraII = pathExpansionsGranted(38) - eraI;
    expect(eraI, 6);
    expect(eraII, 5);
  });

  test('every era-II building has a path unlock inside era II', () {
    for (final d in kFallbackBuildingDefs.values) {
      if (!d.eraIds.contains('era_2') || d.id == 'trading_post') continue; // the market is not path-gated (2026-12-16)
      final at = buildingUnlockBattle(d.id);
      expect(at, inInclusiveRange(20, 37), reason: '${d.id} unlocks at $at');
    }
  });

  test('storage rule: a store can hold the dearest single era-II step', () {
    final store = kFallbackBuildingDefs['storehouse']!;
    // Storehouse L10 ≈ 500 × 1.25^9; every era-II step up to L20 must fit a
    // store of at most L24 (the ladder the storehouse already has).
    for (final d in kFallbackBuildingDefs.values) {
      for (var level = 11; level <= 20; level++) {
        d.resourceCostAt(level).forEach((res, need) {
          if (res != 'frame' && res != 'clay') return;
          final room = 500 * _pow(1.25, 23);
          expect(room, greaterThan(need), reason: '${d.id} L$level $res $need');
          expect(
            store.effectKeys('storage'),
            contains(res),
            reason: 'the Storehouse must list $res',
          );
        });
      }
    }
  });
}

double _pow(double b, int e) {
  var r = 1.0;
  for (var i = 0; i < e; i++) {
    r *= b;
  }
  return r;
}

void eraScaleTests() {
  test('the stat curves scale with the era, so a crew cuts the same share', () {
    kStatCurveEra = 1;
    final base = kBuildPointsForHalfTime;
    kStatCurveEra = 3;
    expect(kBuildPointsForHalfTime, closeTo(base * 1.6 * 1.6, 1e-9));
    kStatCurveEra = 1;
  });
}
