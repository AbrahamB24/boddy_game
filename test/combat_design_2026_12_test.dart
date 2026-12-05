// Combat-designer run 2026-12-05: team buffs, cleanse, signature moves, the
// tactical AI and the corrected priority text. One regression test per new
// effect / fix (docs/balancing.md §4e).
import 'dart:math' as math;

import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/creatures/models/ability_def.dart';
import 'package:boddygame/features/creatures/models/combatant.dart';
import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/creatures/models/creature_instance.dart';
import 'package:boddygame/features/creatures/models/species_def.dart';
import 'package:boddygame/features/creatures/models/status_effects.dart';
import 'package:boddygame/features/creatures/services/combat_ai.dart';
import 'package:boddygame/features/creatures/services/combat_engine.dart';

Combatant make(
  String id, {
  bool player = true,
  int speed = 10,
  int hp = 200,
  int attack = 60,
  int defense = 30,
  CreatureElement element = CreatureElement.fire,
  List<AbilityDef> abilities = const [],
}) => Combatant(
  id: id,
  name: id,
  element: element,
  rarity: CreatureRarity.common,
  isPlayerSide: player,
  level: 10,
  stats: {
    CreatureStat.hp: hp,
    CreatureStat.attack: attack,
    CreatureStat.defense: defense,
    CreatureStat.speed: speed,
  },
  abilities: abilities,
);

const _attack = AbilityDef(
  id: 'attack',
  name: 'Attack',
  element: CreatureElement.neutral,
  kind: AbilityKind.damage,
  target: AbilityTarget.enemy,
  power: 40,
  apCost: 2,
);

const _warCry = AbilityDef(
  id: 'war_cry',
  name: 'War Cry',
  element: CreatureElement.neutral,
  kind: AbilityKind.buff,
  target: AbilityTarget.allAllies,
  selfBuff: SelfBuffKind.rage,
  selfBuffValue: 0.25,
  selfBuffTurns: 2,
  apCost: 2,
);

const _springWater = AbilityDef(
  id: 'spring',
  name: 'Spring Water',
  element: CreatureElement.water,
  kind: AbilityKind.heal,
  target: AbilityTarget.ally,
  healPct: 0.3,
  cleanse: true,
  apCost: 2,
);

/// Engine with the first player acting and everyone on a full pool.
CombatEngine armed(List<Combatant> players, List<Combatant> enemies) {
  final e = CombatEngine(players: players, enemies: enemies, rng: math.Random(1));
  for (final c in [...players, ...enemies]) {
    c.ap = maxActionPointsForStage(c.stage);
  }
  e.forceActing(players.first);
  return e;
}

void main() {
  group('team buffs (NEU 2026-12-05)', () {
    test('an allAllies buff lands on every ally on the field', () {
      final a = make('a', speed: 50, abilities: [_attack, _warCry]);
      final b = make('b');
      final c = make('c');
      final e = armed([a, b, c], [make('x', player: false)]);
      expect(e.useAbility(a, _warCry, a), isNull);
      for (final m in [a, b, c]) {
        expect(m.selfBuffs[SelfBuffKind.rage]?.value, 0.25, reason: m.id);
      }
      // The caster's own copy skips one countdown (cast in its own turn); an
      // ally's does not — its next upkeep already follows a full turn of it.
      expect(a.selfBuffs[SelfBuffKind.rage]!.fresh, isTrue);
      expect(b.selfBuffs[SelfBuffKind.rage]!.fresh, isFalse);
      // One buff cue per monster, so the screen can animate all three.
      expect(e.lastEvents.where((ev) => ev.buff).length, 3);
    });

    test('a self buff still lands on the user only', () {
      const rage = AbilityDef(
        id: 'rage',
        name: 'Battle Rage',
        element: CreatureElement.neutral,
        kind: AbilityKind.buff,
        target: AbilityTarget.self,
        selfBuff: SelfBuffKind.rage,
        apCost: 2,
      );
      final a = make('a', speed: 50, abilities: [_attack, rage]);
      final b = make('b');
      final e = armed([a, b], [make('x', player: false)]);
      e.useAbility(a, rage, b); // a stray ally pick changes nothing
      expect(a.selfBuffs.containsKey(SelfBuffKind.rage), isTrue);
      expect(b.selfBuffs, isEmpty);
    });

    test('an ally buff lands on the picked ally', () {
      const guard = AbilityDef(
        id: 'guard',
        name: 'Guard',
        element: CreatureElement.neutral,
        kind: AbilityKind.buff,
        target: AbilityTarget.ally,
        selfBuff: SelfBuffKind.armor,
        selfBuffValue: 0.8,
        selfBuffTurns: 2,
        apCost: 1,
      );
      final a = make('a', speed: 50, abilities: [_attack, guard]);
      final b = make('b');
      final e = armed([a, b], [make('x', player: false)]);
      e.useAbility(a, guard, b);
      expect(b.selfBuffs[SelfBuffKind.armor]?.value, 0.8);
      expect(a.selfBuffs, isEmpty);
      // The defense really rises for the ally.
      expect(b.effectiveDefense, closeTo(30 * 1.8, 1e-9));
    });
  });

  group('cleanse (NEU 2026-12-05)', () {
    test('clears the ally\'s main status AND every debuff, and heals it', () {
      final a = make('a', speed: 50, abilities: [_attack, _springWater]);
      final b = make('b', hp: 200)..hp = 100;
      b.applyMainStatus(MainStatusKind.sleep);
      b.applySecondaryDebuff(SecondaryDebuffKind.defenseDown);
      b.applySecondaryDebuff(SecondaryDebuffKind.blind);
      b.applySelfBuff(SelfBuffKind.haste);
      final e = armed([a, b], [make('x', player: false)]);
      expect(e.useAbility(a, _springWater, b), isNull);
      expect(b.mainStatus, isNull);
      expect(b.secondaryDebuffs, isEmpty);
      // Buffs are not ailments.
      expect(b.selfBuffs.containsKey(SelfBuffKind.haste), isTrue);
      expect(b.hp, 160);
      expect(e.lastAction, contains('cleansed'));
    });

    test('is an effect in the list, priced, worded and round-tripped', () {
      expect(_springWater.effects.map((x) => x.kind), contains(AbilityEffectKind.cleanse));
      const e = AbilityEffect(kind: AbilityEffectKind.cleanse);
      expect(e.power, kCleansePower);
      expect(summariseAbilityEffect(e), contains('removes ailments and debuffs'));
      expect(describeAbilityEffect(e).first, contains('main status'));
      final row = _springWater.toDefRow();
      expect(row['cleanse'], isTrue);
      expect(AbilityDef.fromDefRow(row).cleanse, isTrue);
      // A plain move does not write the new columns (works on an old schema).
      expect(_attack.toDefRow().containsKey('cleanse'), isFalse);
      expect(_attack.toDefRow().containsKey('signature_species'), isFalse);
      // withEffects keeps it (the effect list is the write side too).
      expect(_springWater.withEffects(_springWater.effects).cleanse, isTrue);
    });

    test('regeneration of a heal move lands on its target, not the caster', () {
      const bloom = AbilityDef(
        id: 'bloom',
        name: 'Bloom',
        element: CreatureElement.plant,
        kind: AbilityKind.heal,
        target: AbilityTarget.allAllies,
        healPct: 0.1,
        regenValue: 0.06,
        regenTurns: 3,
        apCost: 2,
      );
      final a = make('a', speed: 50, abilities: [_attack, bloom]);
      final b = make('b');
      final e = armed([a, b], [make('x', player: false)]);
      e.useAbility(a, bloom, a);
      expect(a.regenTurnsRemaining, 3);
      expect(b.regenTurnsRemaining, 3);
    });
  });

  group('signature moves (NEU 2026-12-05)', () {
    setUp(() {
      kAbilityDefs
        ..clear()
        ..addAll({
          'beam': const AbilityDef(
            id: 'beam',
            name: 'Beam',
            element: CreatureElement.light,
            kind: AbilityKind.damage,
            target: AbilityTarget.enemy,
            power: 26,
          ),
          'crown': const AbilityDef(
            id: 'crown',
            name: 'Solar Crown',
            element: CreatureElement.light,
            kind: AbilityKind.buff,
            target: AbilityTarget.allAllies,
            selfBuff: SelfBuffKind.rage,
            signatureSpecies: 'solarion',
          ),
        });
    });
    tearDown(kAbilityDefs.clear);

    test('only the own species may learn it', () {
      List<String> ids(String? sp) => learnableAbilitiesFor(
        CreatureElement.light,
        0,
        speciesId: sp,
      ).map((a) => a.id).toList();
      expect(ids('solarion'), containsAll(['beam', 'crown']));
      expect(ids('prismalynx'), ['beam']);
      expect(ids(null), ['beam']);
    });

    test('is marked for the player', () {
      expect(abilityNotes(kAbilityDefs['crown']!), contains('Signature move'));
    });
  });

  group('movesets (2026-12-05)', () {
    AbilityDef mv(String id, CreatureElement el, int power, {int unlock = 0}) =>
        AbilityDef(
          id: id,
          name: id,
          element: el,
          kind: AbilityKind.damage,
          target: AbilityTarget.enemy,
          power: power,
          apCost: 2,
          unlockStage: unlock,
        );
    const species = SpeciesDef(
      id: 'sp',
      name: 'Sp',
      element: CreatureElement.plant,
      rarity: CreatureRarity.common,
      stats: {},
      stages: [
        SpeciesStage(name: 'a'),
        SpeciesStage(name: 'b'),
        SpeciesStage(name: 'c'),
      ],
      evoLevel1: 10,
      evoLevel2: 20,
    );
    setUp(() {
      kAbilityDefs
        ..clear()
        ..addAll({
          'attack': _attack,
          'big1': mv('big1', CreatureElement.neutral, 90),
          'big2': mv('big2', CreatureElement.neutral, 80),
          'big3': mv('big3', CreatureElement.neutral, 70),
          'vine': mv('vine', CreatureElement.plant, 30),
          'root': mv('root', CreatureElement.plant, 28),
          'late': mv('late', CreatureElement.plant, 60, unlock: 1),
        });
    });
    tearDown(kAbilityDefs.clear);

    test('a wild shows its type: own-element moves first, neutral fills', () {
      final young = Combatant.fromSpecies(species, level: 1, id: 'w');
      final ids = young.abilities.map((a) => a.id).toList();
      // Base form: Attack + two moves, one of them its own type.
      expect(ids.length, 3);
      expect(ids, contains('vine'));
      expect(ids, isNot(contains('late')));
      final grown = Combatant.fromSpecies(species, level: 12, id: 'w');
      final g = grown.abilities.map((a) => a.id).toList();
      expect(g, containsAll(['late', 'vine']));
      expect(g.length, 4);
    });

    test('an equipped move above the stage stays learned but is not fielded', () {
      kSpeciesDefs['sp'] = species;
      addTearDown(() => kSpeciesDefs.remove('sp'));
      final c = CreatureInstance(
        id: 'c',
        userId: 'u',
        speciesId: 'sp',
        gender: CreatureGender.male,
        level: 5,
        stage: 0,
        statBase: const {},
        statSlope: const {},
        learnedAbilityIds: const ['attack', 'vine', 'late'],
        equippedAbilityIds: const ['attack', 'vine', 'late'],
      );
      final ids = Combatant.fromInstance(c).abilities.map((a) => a.id);
      expect(ids, ['attack', 'vine']);
    });
  });

  test('priority says what it does — the NEXT turn comes sooner', () {
    const jab = AbilityDef(
      id: 'jab',
      name: 'Tackle',
      element: CreatureElement.neutral,
      kind: AbilityKind.damage,
      target: AbilityTarget.enemy,
      power: 30,
      priority: 1,
    );
    expect(abilityNotes(jab), contains('Next turn comes sooner'));
    expect(abilityNotes(jab), isNot(contains('Acts first')));
  });

  group('tactical AI', () {
    test('finishes a nearly dead enemy instead of buffing', () {
      const rage = AbilityDef(
        id: 'rage',
        name: 'Battle Rage',
        element: CreatureElement.neutral,
        kind: AbilityKind.buff,
        target: AbilityTarget.self,
        selfBuff: SelfBuffKind.rage,
        apCost: 2,
      );
      final a = make('a', speed: 50, abilities: [_attack, rage]);
      final x = make('x', player: false)..hp = 5;
      final e = armed([a], [x]);
      TacticalAi(e).act();
      expect(e.lastAbility?.id, 'attack');
      expect(e.outcome, CombatOutcome.victory);
    });

    test('heals a badly hurt ally with an ally heal', () {
      final a = make('a', speed: 50, abilities: [_attack, _springWater]);
      final b = make('b', hp: 200)..hp = 30;
      final e = armed([a, b], [make('x', player: false, attack: 90)]);
      TacticalAi(e).act();
      expect(e.lastAbility?.id, 'spring');
      expect(b.hp, greaterThan(30));
    });

    test('plays whole battles to an end, both sides', () {
      for (var seed = 0; seed < 20; seed++) {
        final e = CombatEngine(
          players: [
            make('a', abilities: [_attack, _warCry]),
            make('b', speed: 12, abilities: [_attack, _springWater]),
          ],
          enemies: [
            make('x', player: false, speed: 11, abilities: [_attack, _warCry]),
            make('y', player: false, speed: 9),
          ],
          rng: math.Random(seed),
        );
        final ai = TacticalAi(e);
        var guard = 0;
        while (e.outcome == null && guard++ < 600) {
          if (e.needsPlayerSwitch && e.autoSwitchIn()) continue;
          ai.act();
        }
        expect(e.outcome, isNotNull, reason: 'seed $seed stalled');
      }
    });
  });
}
