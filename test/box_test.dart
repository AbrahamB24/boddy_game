import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/creatures/models/creature_instance.dart';
import 'package:boddygame/features/creatures/services/creatures_controller.dart';

// The Box (user 2026-12-24): the monsters over the housing capacity. Derived,
// never stored — the ones in use (team, posted, on a trip) stay out.
CreatureInstance mon(String id, double power, {String? postedTo}) {
  final c = CreatureInstance(
    id: id,
    userId: 'u',
    speciesId: id,
    gender: CreatureGender.male,
    statBase: {CreatureStat.hp: power},
    statSlope: const {},
  );
  c.level = 1;
  if (postedTo != null) {
    c.assignedBuildingId = postedTo;
    c.assignedStat = CreatureStat.production;
  }
  return c;
}

void main() {
  test('nothing is boxed while everyone fits', () {
    final all = [mon('a', 10), mon('b', 20)];
    expect(
      boxedIdsFor(housed: all, capacity: 2, teamIds: {}, busy: (_) => false),
      isEmpty,
    );
  });

  test('the weakest idle monsters go into the box, the strongest stay', () {
    final all = [mon('a', 10), mon('b', 50), mon('c', 30), mon('d', 20)];
    final box = boxedIdsFor(
      housed: all,
      capacity: 2,
      teamIds: {},
      busy: (_) => false,
    );
    expect(box, {'a', 'd'});
  });

  test('team members and posted workers are never boxed before idle ones', () {
    final all = [
      mon('team', 1),
      mon('worker', 2, postedTo: 'b1'),
      mon('trip', 3),
      mon('strong', 99),
    ];
    final box = boxedIdsFor(
      housed: all,
      capacity: 3,
      teamIds: {'team'},
      busy: (c) => c.id == 'trip',
    );
    expect(box, {'strong'}, reason: 'in-use monsters outrank raw power');
  });

  test('a release pays gold by level and rarity, never zero', () {
    final c = CreaturesController();
    final low = mon('x', 10)..level = 1;
    final high = mon('y', 10)..level = 40;
    expect(c.releaseGold(low), greaterThanOrEqualTo(1));
    expect(c.releaseGold(high), greaterThan(c.releaseGold(low)));
  });
}
