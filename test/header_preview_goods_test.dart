import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/creatures/models/path_node.dart';
import 'package:boddygame/features/settlement/data/building_definitions.dart';
import 'package:boddygame/features/settlement/data/goods_definitions.dart';

// ── Die neue Ressource, sobald die Raffinerie fällt (2026-07-31) ──
// "die rafinery wird jeweils beim zweitletzten Knotenpunkt freigeschalten. Ab
// diesem Zeitpunkt, soll oben diese Ressource ebenfalls angezeigt werden."
//
// The header strip asks the ROSTER when a material becomes real, rather than
// hardcoding "the next era's element". These pin the lookup that answer rests
// on — including the one that made the old seed silently wrong: a node reward
// naming a building nobody generates unlocks NOTHING, and looks identical to a
// node reward that works.
void main() {
  test('the Clay Refinery is deleted (2026-12-20), era I has none either', () {
    expect(kBuildingDefs.containsKey('refinery_e1'), isFalse);
    expect(elementForRegion(1), isNull);
    expect(kBuildingDefs.containsKey('refinery_e2'), isFalse);
    expect(kBuildingUnlockBattle.containsKey('refinery_e2'), isFalse);
  });

  test('every seeded unlock names a building that exists', () {
    // The class of bug this file was written for, guarded for the whole table.
    for (final id in kBuildingUnlockBattle.keys) {
      expect(kBuildingDefs.containsKey(id), isTrue,
          reason: '$id is unlocked by a node but has no def');
    }
  });

  test('no seeded unlock lands on or past the boss', () {
    for (final entry in kBuildingUnlockBattle.entries) {
      expect(entry.value, lessThanOrEqualTo(18),
          reason: '${entry.key} would land on or past the boss');
    }
  });

  test('a good is traced to the building that makes it', () {
    expect(buildingProduces(kBuildingDefs['refinery_e3']!, 'wood'), isFalse,
        reason: 'wood is what a refinery EATS, not what it makes');
    expect(buildingProduces(kBuildingDefs['small_wood_camp']!, 'wood'), isTrue);
  });

  test('the unlock battle of a material is its producer\'s', () {
    final seeded = {
      for (final e in kBuildingUnlockBattle.entries)
        'node_${e.value}': PathNode(
          id: 'node_${e.value}',
          order: e.value,
          name: 'Battle ${e.value}',
          rewards: PathRewards(buildings: [e.key]),
        ),
    };
    final before = {...kPathNodes};
    addTearDown(() => kPathNodes
      ..clear()
      ..addAll(before));
    kPathNodes
      ..clear()
      ..addAll(seeded);

    // With the Clay Refinery gone nothing gates Timber Frame on the path.
    expect(producerUnlockBattle('frame'), isNull);
    // Only ELEMENTS ever preview (see _previewedGoods), but the lookup itself
    // answers for anything a node gates — wood's bigger works is won at 9.
    // (Wood's large camp is gone since 2026-12-14; the small camp is free from the start.)
    expect(producerUnlockBattle('wood'), isNull);
    // Nothing makes it, so no battle can hand it to you.
    expect(producerUnlockBattle('not_a_good'), isNull);
  });
}
