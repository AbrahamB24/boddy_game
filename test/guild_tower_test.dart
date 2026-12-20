import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/creatures/models/species_def.dart';
import 'package:boddygame/features/guild/guild_tower.dart';

SpeciesDef _species(String id, {CreatureRarity r = CreatureRarity.common}) =>
    SpeciesDef(
      id: id,
      name: id,
      element: CreatureElement.fire,
      rarity: r,
      stats: const {},
      stages: const [
        SpeciesStage(name: 's'),
        SpeciesStage(name: 's'),
        SpeciesStage(name: 's'),
      ],
    );

void main() {
  setUp(() {
    kSpeciesDefs
      ..clear()
      ..addAll({
        'mouse': _species('mouse'),
        'wolf': _species('wolf'),
        'phoenix': _species('phoenix', r: CreatureRarity.legendary),
      });
  });
  tearDown(() => kSpeciesDefs.clear());

  test('every 10th floor is a boss', () {
    expect(isTowerBossFloor(1), isFalse);
    expect(isTowerBossFloor(9), isFalse);
    expect(isTowerBossFloor(10), isTrue);
    expect(isTowerBossFloor(20), isTrue);
    expect(isTowerBossFloor(0), isFalse);
  });

  test('the level climbs one per two floors from the base level', () {
    expect(towerEnemyLevel(1), kTowerBaseLevel);
    expect(towerEnemyLevel(2), kTowerBaseLevel);
    expect(towerEnemyLevel(3), kTowerBaseLevel + 1);
    expect(towerEnemyLevel(21), kTowerBaseLevel + 10);
    // a boss floor stands above its neighbours
    expect(towerEnemyLevel(10), greaterThan(towerEnemyLevel(9)));
  });

  test('a floor is the same every time and never fields a legendary', () {
    final a = buildTowerFloor(7, partyCap: 3);
    final b = buildTowerFloor(7, partyCap: 3);
    expect([for (final c in a) c.speciesId], [for (final c in b) c.speciesId]);
    for (var f = 1; f <= 60; f++) {
      for (final c in buildTowerFloor(f, partyCap: 6)) {
        expect(c.speciesId, isNot('phoenix'));
      }
    }
  });

  test('the player always outnumbers the foes; a boss comes alone', () {
    expect(buildTowerFloor(30, partyCap: 1).length, 1);
    expect(buildTowerFloor(30, partyCap: 2).length, 1);
    for (var f = 1; f <= 60; f++) {
      final foes = buildTowerFloor(f, partyCap: 3);
      expect(foes.length, lessThan(3));
      if (isTowerBossFloor(f)) expect(foes.length, 1);
    }
  });
}
