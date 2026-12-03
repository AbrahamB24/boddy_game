import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/settlement/data/building_effects.dart';
import 'package:boddygame/features/settlement/data/gather_defs.dart';

// Build-economy anchors (docs/balancing.md §2, balance pass 2026-11-28).
//
// At mult 2 a single starter in a level-1 lumber camp out-earned the whole
// Castle 3.6× and out-earned itself on a gather trip, and the full era-I
// settlement was affordable by day 4 of a 5–7-day era.
void main() {
  const lumberAndQuarries = [
    'small_wood_camp',
    'large_wood_camp',
    'small_quarry',
    'large_stone_camp',
  ];

  test('every wood/stone post reads the one shared dial', () {
    for (final id in lumberAndQuarries) {
      final post = kBuildingEffects[id]!.workshops.single;
      expect(post.stat, CreatureStat.production, reason: id);
      expect(post.mult, kWoodStonePostMult, reason: id);
    }
  });

  test('a posted monster earns no more than the same monster on a trip', () {
    // Same stat value in both jobs — 25 is an average era-I worker.
    const stat = 25.0;
    final gatherWood = kFallbackGatherDefs['wood']!.ratePerHour(stat);
    final gatherStone = kFallbackGatherDefs['stone']!.ratePerHour(stat);
    for (final id in lumberAndQuarries) {
      final post = kBuildingEffects[id]!.workshops.single;
      final perHour = post.contribution((_) => stat, 1)[post.resource]!;
      final trip = post.resource == 'wood' ? gatherWood : gatherStone;
      expect(perHour, lessThanOrEqualTo(trip), reason: id);
    }
  });

  test('one starter-grade worker stays below the Castle trickle', () {
    // Production 36 ≈ the Tidelord starter at level 5 (live account,
    // 2026-11-28): 72 wood/h at mult 2, 18 at 0.5 — the Castle makes 20.
    final post = kBuildingEffects['small_wood_camp']!.workshops.single;
    expect(post.contribution((_) => 36, 1)['wood']!, lessThan(20));
  });
}
