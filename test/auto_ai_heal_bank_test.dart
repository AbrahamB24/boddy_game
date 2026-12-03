import 'dart:math' as math;

import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/creatures/models/ability_def.dart';
import 'package:boddygame/features/creatures/models/combatant.dart';
import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/creatures/services/combat_engine.dart';

// Balance-Lauf Systeme 2026-11-30, live QA: Tidelord Lv 5 (Attack 2 AP, Splash
// 4 AP, Regeneration 4 AP) on AUTO against a faster Shadowmouse lost 32–37 %
// of fights without landing one hit. Below 45 % HP the AI banked for Splash,
// spent the banked AP on Regeneration, banked again — heal, bank, heal, K.O.
Combatant _mk(
  String id, {
  bool player = true,
  int speed = 10,
  int hp = 100,
  List<AbilityDef> abilities = const [],
}) => Combatant(
  id: id,
  name: id,
  element: CreatureElement.water,
  rarity: CreatureRarity.common,
  isPlayerSide: player,
  level: 5,
  stage: 0,
  stats: {
    CreatureStat.hp: hp,
    CreatureStat.attack: 60,
    CreatureStat.defense: 30,
    CreatureStat.speed: speed,
    CreatureStat.catchRate: 5,
  },
  abilities: abilities,
);

final _attack = AbilityDef(
  id: 'attack',
  name: 'Attack',
  element: CreatureElement.neutral,
  kind: AbilityKind.damage,
  target: AbilityTarget.enemy,
  power: 40,
  apCost: 2,
);
final _splash = AbilityDef(
  id: 'splash',
  name: 'Splash',
  element: CreatureElement.water,
  kind: AbilityKind.damage,
  target: AbilityTarget.enemy,
  power: 100,
  apCost: 4,
);
final _regen = AbilityDef(
  id: 'regen',
  name: 'Regeneration',
  element: CreatureElement.water,
  kind: AbilityKind.heal,
  target: AbilityTarget.self,
  healPct: 0.3,
  apCost: 4,
);

void main() {
  test('in heal range with a heal in the kit, the AI hits instead of banking',
      () {
    final me = _mk('me', abilities: [_attack, _splash, _regen]);
    final foe = _mk('foe', player: false, speed: 30, hp: 5000);
    final engine = CombatEngine(players: [me], enemies: [foe], rng: math.Random(1));
    // Bring it to the player's turn with 2 AP and 30 % HP.
    while (!engine.isPlayerTurn) {
      engine.performAutoAction();
    }
    me.hp = 30;
    me.ap = 2;
    final foeHp = foe.hp;
    engine.performAutoAction();
    expect(engine.lastAction, isNot(contains('builds AP')));
    expect(foe.hp, lessThan(foeHp), reason: 'the affordable Attack lands');
  });

  test('a hit that finishes the target beats the emergency heal', () {
    final me = _mk('me', abilities: [_attack, _splash, _regen]);
    final foe = _mk('foe', player: false, speed: 30, hp: 5000);
    final engine = CombatEngine(players: [me], enemies: [foe], rng: math.Random(1));
    while (!engine.isPlayerTurn) {
      engine.performAutoAction();
    }
    me.hp = 20; // deep in heal range
    me.ap = 4; // Regeneration AND Splash affordable
    foe.hp = 3; // anything finishes it
    engine.performAutoAction();
    expect(foe.alive, isFalse);
    expect(engine.outcome, CombatOutcome.victory);
  });

  test('healthy and out of reach: banking for the big move still happens', () {
    final me = _mk('me', abilities: [_attack, _splash, _regen]);
    final foe = _mk('foe', player: false, speed: 30, hp: 5000);
    final engine = CombatEngine(players: [me], enemies: [foe], rng: math.Random(1));
    while (!engine.isPlayerTurn) {
      engine.performAutoAction();
    }
    me.hp = me.maxHp;
    me.ap = 2;
    engine.performAutoAction();
    expect(engine.lastAction, contains('builds AP'));
  });
}
