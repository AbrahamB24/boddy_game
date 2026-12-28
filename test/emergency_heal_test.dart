import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/creatures/models/creature_instance.dart';
import 'package:boddygame/features/creatures/models/species_balance.dart';
import 'package:boddygame/features/creatures/models/species_def.dart';
import 'package:boddygame/features/creatures/services/healing_cost.dart';

// Regression for the K.O.-starter softlock (balance runs 2026-11-28/-29): an
// epic starter knocked out with no other monster costs ~44 fish to treat, the
// tutorial gifts 20, and with nobody standing there is no hunt, gather trip or
// fight to earn the rest — the account was stuck for good. The emergency rule:
// while EVERY monster is down and none is in treatment, the next treatment is
// capped at what you hold. Time is never waived, and only the first one is
// discounted.
CreatureInstance _monster({required int hp, String id = 'a'}) {
  final c = CreatureInstance(
    id: id,
    userId: 'u',
    speciesId: 'epic_t1',
    gender: CreatureGender.male,
    level: kHealFullPriceLevel,
    statBase: {for (final s in CreatureStat.values) s: 10.0},
    statSlope: {for (final s in CreatureStat.values) s: 0.0},
  );
  c.statBase[CreatureStat.hp] = 56;
  c.currentHp = hp;
  return c;
}

void main() {
  setUp(() {
    kSpeciesDefs
      ..clear()
      ..['epic_t1'] = SpeciesDef(
        id: 'epic_t1',
        name: 'epic_t1',
        element: CreatureElement.water,
        rarity: CreatureRarity.epic,
        stats: const {},
        stages: const [],
      );
    // The live epic price (game_config.species_balance, 2026-11-29): 0.35/HP.
    kSpeciesBalance = kSpeciesBalance.copyWith({
      CreatureRarity.epic: kSpeciesBalance
          .of(CreatureRarity.epic)
          .copyWith(healGoodsPerHp: 0.35),
    });
  });
  tearDown(() {
    kSpeciesBalance = defaultSpeciesBalance();
    kSpeciesDefs.clear();
  });

  test('the softlock as found: a K.O. epic costs more than the gift', () {
    final starter = _monster(hp: 0);
    final normal = healCost([starter], {'fish': 20});
    expect(normal['fish'], greaterThan(20)); // 56 × 0.35 × 2 → 40
    expect(canAfford(normal, {'fish': 20}), isFalse);
  });

  test('stranded: the bill is capped at the stock, so it can start', () {
    final starter = _monster(hp: 0);
    expect(isStrandedRoster([starter]), isTrue);
    final bill = healCost([starter], {'fish': 20}, stranded: true);
    expect(bill, {'fish': 20});
    expect(canAfford(bill, {'fish': 20}), isTrue);
  });

  test('stranded with an empty store: free, but the time stays', () {
    final starter = _monster(hp: 0);
    expect(healCost([starter], const {}, stranded: true), isEmpty);
    expect(healDuration(starter), greaterThan(Duration.zero));
  });

  test('an affordable bill is never discounted', () {
    final starter = _monster(hp: 0);
    final normal = healCost([starter], {'fish': 100});
    expect(healCost([starter], {'fish': 100}, stranded: true), normal);
  });

  test('one monster still standing means no emergency', () {
    final ko = _monster(hp: 0, id: 'a');
    final hurt = _monster(hp: 1, id: 'b');
    expect(isStrandedRoster([ko, hurt]), isFalse);
  });

  test('only the first treatment: once one is in the hut it is over', () {
    final a = _monster(hp: 0, id: 'a');
    final b = _monster(hp: 0, id: 'b');
    expect(isStrandedRoster([a, b]), isTrue);
    a.healingUntil = DateTime.now().add(const Duration(hours: 1));
    expect(isStrandedRoster([a, b]), isFalse);
  });

  test('an empty roster is not stranded (nothing to heal)', () {
    expect(isStrandedRoster(const []), isFalse);
  });
}
