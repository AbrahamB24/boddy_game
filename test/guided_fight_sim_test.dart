import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/creatures/guided_fight.dart';
import 'package:boddygame/features/creatures/models/combatant.dart';
import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/creatures/services/combat_engine.dart';

Combatant _mon(String id, CreatureElement e, {required bool player}) =>
    Combatant(
      id: id,
      name: id,
      element: e,
      rarity: CreatureRarity.common,
      isPlayerSide: player,
      level: 1,
      stage: 0,
      stats: {CreatureStat.hp: 1},
      abilities: [],
    );

/// The foe that beats [starter] (the triangle water > fire > plant > water).
CreatureElement _foeFor(CreatureElement starter) => switch (starter) {
  CreatureElement.fire => CreatureElement.water,
  CreatureElement.plant => CreatureElement.fire,
  _ => CreatureElement.plant,
};

/// Plays the whole script through the real engine, exactly as the screen does,
/// and returns what happened, move by move.
List<String> playScript(CreatureElement starter, int seed) {
  final me = _mon('me', starter, player: true);
  final foe = _mon('foe', _foeFor(starter), player: false);
  applyGuidedKit(me, player: true, against: foe.element);
  applyGuidedKit(foe, player: false, against: me.element);
  me.cannotBeKoed = false; // the script must not need the safety net
  final engine = CombatEngine(
    players: [me],
    enemies: [foe],
    deterministicCombat: true,
  );
  final coach = GuidedFightCoach();
  final log = <String>[];
  var guard = 0;
  while (engine.outcome == null && guard++ < 60) {
    final beat = coach.beat;
    expect(beat, isNotNull, reason: 'script ran out before the fight ended');
    expect(
      beat!.mine,
      engine.isPlayerTurn,
      reason: 'beat ${coach.cursor} is on the wrong side',
    );
    if (!beat.mine) {
      guidedFoeTurn(engine, coach);
      log.add('foe: ${engine.lastAction} | me ${me.hp}/${me.maxHp}');
      continue;
    }
    final step = coach.step(actor: me, foe: foe, itemsTabOpen: false);
    expect(step, isNotNull);
    switch (beat.kind) {
      case GuidedKind.ability:
        final a = me.abilities.firstWhere((x) => x.id == beat.abilityId);
        expect(
          me.ap >= CombatEngine.abilityApCost(a),
          isTrue,
          reason: 'cannot pay ${a.id} at beat ${coach.cursor}',
        );
        expect(engine.useAbility(me, a, foe), isNull);
        coach.playerUsed(a);
        log.add('me ${a.id}: foe ${foe.hp}/${foe.maxHp} | ap ${me.ap}');
      case GuidedKind.item:
        expect(engine.useItem(me), isNull);
        me.hp = (me.hp + 33).clamp(0, me.maxHp);
        coach.playerUsedItem();
        log.add('me potion: me ${me.hp}/${me.maxHp} | ap ${me.ap}');
      case GuidedKind.endTurn:
        engine.endTurn();
        coach.playerEndedTurn();
        log.add('me end turn | ap ${me.ap}');
    }
  }
  expect(engine.outcome, CombatOutcome.victory);
  expect(coach.beat, isNull, reason: 'the script has beats left over');
  expect(me.hp, greaterThan(1), reason: 'won only thanks to the safety net');
  engine.dispose();
  return log;
}

void main() {
  test('the script is the same fight for every starter', () {
    final first = playScript(CreatureElement.water, 1);
    // ignore: avoid_print
    print(first.join('\n'));
    for (final starter in [
      CreatureElement.fire,
      CreatureElement.plant,
      CreatureElement.water,
    ]) {
      for (final seed in [2, 3]) {
        expect(playScript(starter, seed), first, reason: '${starter.name}');
      }
    }
  });
}
