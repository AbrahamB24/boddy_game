import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/core/tuning/game_tuning.dart';
import 'package:boddygame/features/creatures/models/combatant.dart';
import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/creatures/services/combat_engine.dart';

// The two formula dials added in balance-systems run 2 (2026-11-29b,
// docs/balancing.md §4d). Both ship NEUTRAL — these tests pin that the neutral
// value is exactly the old formula and that the dials do what they say.
Combatant _c(
  String id, {
  bool player = true,
  int attack = 40,
  int defense = 40,
  int speed = 40,
  int level = 10,
}) => Combatant(
  id: id,
  name: id,
  element: CreatureElement.fire,
  rarity: CreatureRarity.common,
  isPlayerSide: player,
  level: level,
  stats: {
    CreatureStat.hp: 200,
    CreatureStat.attack: attack,
    CreatureStat.defense: defense,
    CreatureStat.speed: speed,
  },
  abilities: const [],
);

void main() {
  tearDown(() {
    GameTuning.i.reset(Dials.ctbSpeedExponent);
    GameTuning.i.reset(Dials.defenseRefBlend);
  });

  group('defenseRefBlend', () {
    test('default 0 is the old ATK·ATK/(ATK+DEF)', () {
      expect(GameTuning.i.raw(Dials.defenseRefBlend), 0);
      final a = _c('a', attack: 30);
      final d = _c('d', player: false, defense: 50);
      expect(CombatEngine.mitigatedAttack(a, d), closeTo(30 * 30 / 80, 1e-9));
    });

    test('at the standard budget every blend gives the same hit', () {
      final ref = CombatEngine.referenceStat(10).round();
      final a = _c('a', attack: ref);
      final d = _c('d', player: false, defense: ref);
      final old = CombatEngine.mitigatedAttack(a, d);
      GameTuning.i.set(Dials.defenseRefBlend, 1);
      // Stats are whole numbers, the reference is not — within 2 %.
      expect(CombatEngine.mitigatedAttack(a, d), closeTo(old, old * 0.02));
    });

    test('at 1 damage is linear in ATK (no ATK² double count)', () {
      GameTuning.i.set(Dials.defenseRefBlend, 1);
      final d = _c('d', player: false, defense: 40);
      final weak = CombatEngine.mitigatedAttack(_c('w', attack: 10), d);
      final strong = CombatEngine.mitigatedAttack(_c('s', attack: 20), d);
      expect(strong / weak, closeTo(2, 1e-9));
      GameTuning.i.set(Dials.defenseRefBlend, 0);
      final weak0 = CombatEngine.mitigatedAttack(_c('w', attack: 10), d);
      final strong0 = CombatEngine.mitigatedAttack(_c('s', attack: 20), d);
      expect(strong0 / weak0, greaterThan(3)); // the old quadratic-ish curve
    });
  });

  group('ctbSpeedExponent', () {
    int fastTurns() {
      final fast = _c('f', speed: 160);
      final slow = _c('s', player: false, speed: 40);
      final e = CombatEngine(players: [fast], enemies: [slow]);
      final order = e.forecast(20);
      e.dispose();
      return order.where((c) => c.id == 'f').length;
    }

    test('default 1: four times the speed, four times the turns', () {
      expect(GameTuning.i.raw(Dials.ctbSpeedExponent), 1);
      expect(fastTurns(), 16); // 16 of 20
    });

    test('0.5: four times the speed, twice the turns — order kept', () {
      GameTuning.i.set(Dials.ctbSpeedExponent, 0.5);
      expect(fastTurns(), inInclusiveRange(13, 14)); // ~2/3 of 20
    });
  });
}
