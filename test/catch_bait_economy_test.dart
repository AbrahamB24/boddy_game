import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/creatures/models/path_node.dart' show kNodeItemRewards;
import 'package:boddygame/features/settlement/data/item_definitions.dart';
import 'package:boddygame/features/settlement/services/crafting.dart';
import 'package:boddygame/features/settlement/services/trade_center.dart';

// Balance-systems 2026-12-09 (docs/balancing.md §4f): every catch throw burns
// one bait, a Fish-Bait round lands ~45 %, so the 5-8 catches/day anchor needs
// ~11-18 Fish Baits a day. The Region-I bait must stay cheap enough that a
// single crafting-15 bench and an L1 Fish Shop can carry that, and crafting it
// must never be a gold source.
void main() {
  test('Era-I path seed hands out 5 Fish Baits (3/7/11/13/16)', () {
    var n = 0;
    for (final e in kNodeItemRewards.entries) {
      if (e.key <= 20) n += e.value['catch_lure'] ?? 0;
    }
    expect(n, 5);
  });

  final bait = kFallbackItemDefs['catch_lure']!;

  test('Fish Bait costs at most one fish', () {
    expect(bait.ingredients['fish'] ?? 0, lessThanOrEqualTo(1));
  });

  test('18 baits fit in one day of a crafting-15 bench', () {
    // Workshop: crafting power = stat x 40 per hour.
    final secs = craftSecondsAt(bait, 15 * 40)!;
    expect(secs * 18, lessThanOrEqualTo(24 * 3600));
  });

  test('a crafted bait sells for nothing (no fish -> gold loop)', () {
    expect(itemSellValue(bait), 0);
  });

  test('bait tiers still climb: Fish < Meat in start chance', () {
    expect(bait.magnitude, lessThan(kFallbackItemDefs['bait_meat']!.magnitude));
  });
}
