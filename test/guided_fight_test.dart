import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/creatures/guided_fight.dart';
import 'package:boddygame/features/creatures/models/ability_def.dart';
import 'package:boddygame/features/creatures/models/combatant.dart';
import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/creatures/services/combat_engine.dart';

const _attack = AbilityDef(
  id: 'attack',
  name: 'Attack',
  element: CreatureElement.neutral,
  kind: AbilityKind.damage,
  target: AbilityTarget.enemy,
  power: 40,
  apCost: 2,
);
const _flame = AbilityDef(
  id: 'surge',
  name: 'Flame Burst',
  element: CreatureElement.fire,
  kind: AbilityKind.damage,
  target: AbilityTarget.enemy,
  power: 60,
  apCost: 3,
);
const _guard = AbilityDef(
  id: 'guard',
  name: 'Guard Up',
  element: CreatureElement.neutral,
  kind: AbilityKind.buff,
  target: AbilityTarget.self,
  apCost: 2,
);

Combatant _c(
  String id, {
  bool player = true,
  CreatureElement element = CreatureElement.fire,
  List<AbilityDef> abilities = const [],
  int hp = 100,
}) => Combatant(
  id: id,
  name: id,
  element: element,
  rarity: CreatureRarity.common,
  isPlayerSide: player,
  level: 5,
  stage: 0,
  stats: {
    CreatureStat.hp: hp,
    CreatureStat.attack: 50,
    CreatureStat.defense: 30,
    CreatureStat.speed: 10,
    CreatureStat.catchRate: 5,
  },
  // Growable: applyGuidedKit clears + refills the list in place.
  abilities: [...abilities],
);

void main() {
  test('every beat of the script is playable and names a real control', () {
    final me = _c('me', abilities: [_attack, _flame, _guard]);
    final foe = _c('foe', player: false, element: CreatureElement.plant);
    final coach = GuidedFightCoach();
    final anchors = <String>[];
    for (final beat in kGuidedScript) {
      if (beat.mine) {
        me.ap = 4;
        final step = coach.step(actor: me, foe: foe, itemsTabOpen: false);
        expect(step, isNotNull);
        anchors.add(step!.anchor);
      }
      coach.resync(playersTurn: beat.mine);
      expect(coach.beat, same(beat));
      switch (beat.kind) {
        case GuidedKind.ability:
          if (beat.mine) {
            coach.playerUsed(
              me.abilities.firstWhere((a) => a.id == beat.abilityId),
            );
          } else {
            coach.cursor++;
          }
        case GuidedKind.item:
          coach.playerUsedItem();
        case GuidedKind.endTurn:
          coach.playerEndedTurn();
      }
    }
    expect(coach.beat, isNull);
    expect(anchors, contains('battle-items-btn'));
    expect(anchors, contains('battle-endturn-btn'));
  });

  // balance-tester 2026-12-25: a slow starter let the foe open, the script lit
  // Guard (2 AP) with 1 AP left and End Turn dimmed — a soft lock.
  test('an unaffordable beat asks for End Turn, then comes back', () {
    final me = _c('me', abilities: [_attack, _flame, _guard]);
    final foe = _c('foe', player: false, element: CreatureElement.plant);
    final coach = GuidedFightCoach();
    coach.playerUsed(_attack); // beat 1 done
    coach.resync(playersTurn: true); // still my turn: skips the foe beat
    expect(coach.beat!.abilityId, 'guard');
    me.ap = 1;
    final step = coach.step(actor: me, foe: foe, itemsTabOpen: false)!;
    expect(step.anchor, 'battle-endturn-btn');
    coach.playerEndedTurn(); // not an End Turn beat: the Guard beat stays
    expect(coach.beat!.abilityId, 'guard');
    me.ap = 3;
    expect(
      coach.step(actor: me, foe: foe, itemsTabOpen: false)!.anchor,
      'battle-coach-tile',
    );
  });

  test('a slow starter still opens and the turns alternate after the kit', () {
    final me = _c('me', element: CreatureElement.water);
    final foe = _c('foe', player: false, element: CreatureElement.plant);
    me.stats[CreatureStat.speed] = 4; // real speeds: the foe is far faster
    foe.stats[CreatureStat.speed] = 30;
    final engine = CombatEngine(
      players: [me],
      enemies: [foe],
      deterministicCombat: true,
    );
    expect(engine.currentActor, same(foe), reason: 'the bug: foe opens');
    applyGuidedKit(me, player: true, against: foe.element);
    applyGuidedKit(foe, player: false, against: me.element);
    engine.rescheduleOpening();
    final order = <String>[];
    for (var i = 0; i < 6; i++) {
      order.add(engine.currentActor.id);
      engine.forceEndTurn(); // endTurn() is player-only by design
    }
    expect(order, ['me', 'foe', 'me', 'foe', 'me', 'foe']);
  });

  test('a wrong press does not move the script', () {
    final coach = GuidedFightCoach();
    coach.playerUsed(_flame); // the script asks for Attack first
    coach.playerEndedTurn();
    coach.playerUsedItem();
    expect(coach.cursor, 0);
    coach.playerUsed(_attack);
    expect(coach.cursor, 1);
  });

  test('the hint repeats nothing: the three Attacks read differently', () {
    final me = _c('me', abilities: [_attack])..ap = 2;
    final foe = _c('foe', player: false);
    final coach = GuidedFightCoach();
    final seen = <String>{};
    seen.add(coach.step(actor: me, foe: foe, itemsTabOpen: false)!.hint);
    coach.playerUsed(_attack);
    coach.cursor = 9;
    seen.add(coach.step(actor: me, foe: foe, itemsTabOpen: false)!.hint);
    foe.hp = 10;
    coach.cursor = 11;
    seen.add(coach.step(actor: me, foe: foe, itemsTabOpen: false)!.hint);
    expect(seen.length, 3);
  });

  group('explanations', () {
    final mine = _c('me');
    final foe = _c('foe', player: false, element: CreatureElement.plant);
    CombatEvent hit({
      required Combatant by,
      required Combatant on,
      double mult = 1.0,
      bool crit = false,
      bool miss = false,
    }) => CombatEvent(
      actor: by,
      target: on,
      amount: miss ? 0 : 12,
      typeMult: mult,
      crit: crit,
      miss: miss,
      element: CreatureElement.fire,
    );

    test('each kind is said once, with the real names', () {
      final coach = GuidedFightCoach();
      final first = coach.explain([hit(by: mine, on: foe, mult: 1.5)], {mine});
      expect(first!.key, 'super');
      expect(first.text, contains('Fire'));
      expect(first.text, contains('Plant'));
      expect(first.text, contains('×1.5'));
      expect(
        coach.explain([hit(by: mine, on: foe, mult: 1.5)], {mine}),
        isNull,
      );
    });

    test('resisted and enemy hits read differently', () {
      final coach = GuidedFightCoach();
      final r = coach.explain([hit(by: mine, on: foe, mult: 0.5)], {mine})!;
      expect(r.key, 'resisted');
      final e = coach.explain([hit(by: foe, on: mine, mult: 1.5)], {mine})!;
      expect(e.key, 'super');
      expect(e.text, isNot(equals(r.text)));
    });

    test('miss has no ring, crit wins over type text', () {
      final coach = GuidedFightCoach();
      final m = coach.explain([hit(by: mine, on: foe, miss: true)], {mine})!;
      expect(m.key, 'miss');
      expect(m.ring, isFalse);
      final c = coach.explain(
        [hit(by: mine, on: foe, mult: 1.5, crit: true)],
        {mine},
      )!;
      expect(c.key, 'crit');
    });

    test('a plain hit says nothing', () {
      final coach = GuidedFightCoach();
      expect(coach.explain([hit(by: mine, on: foe)], {mine}), isNull);
    });
  });
}
