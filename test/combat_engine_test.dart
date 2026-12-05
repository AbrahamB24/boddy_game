import 'dart:math' as math;

import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/creatures/models/ability_def.dart';
import 'package:boddygame/features/creatures/models/combatant.dart';
import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/creatures/models/creature_instance.dart';
import 'package:boddygame/features/creatures/models/species_def.dart';
import 'package:boddygame/features/creatures/models/status_effects.dart';
import 'package:boddygame/core/tuning/game_tuning.dart';
import 'package:boddygame/features/creatures/services/combat_engine.dart';
import 'package:boddygame/features/creatures/services/combat_tuning.dart';
import 'package:boddygame/features/creatures/services/overworld_path.dart';

Combatant make({
  required String id,
  bool player = true,
  int speed = 10,
  int hp = 200,
  int attack = 60,
  int defense = 30,
  int level = 10,
  int stage = 0,
  CreatureElement element = CreatureElement.fire,
  List<AbilityDef> abilities = const [],
}) => Combatant(
  id: id,
  name: id,
  element: element,
  rarity: CreatureRarity.common,
  isPlayerSide: player,
  level: level,
  stage: stage,
  stats: {
    CreatureStat.hp: hp,
    CreatureStat.attack: attack,
    CreatureStat.defense: defense,
    CreatureStat.speed: speed,
    CreatureStat.catchRate: 5,
  },
  abilities: abilities,
);

/// An engine whose combatants start on FULL pools.
///
/// Since the 2026-07-20 AP redesign a battle opens deliberately lean (2 AP for
/// the first actor, 3 for the other) — below an attack's cost. That opening is
/// exercised by the `action points` group, which builds its engines raw. Every
/// other test here is about damage, status, reserves or types and just needs
/// its actors able to act, so it arms them instead of choreographing a bank-up
/// that has nothing to do with what it asserts.
CombatEngine armedEngine({
  required List<Combatant> players,
  required List<Combatant> enemies,
  math.Random? rng,
}) {
  final engine = CombatEngine(players: players, enemies: enemies, rng: rng);
  for (final c in [...players, ...enemies]) {
    c.ap = maxActionPointsForStage(c.stage);
  }
  return engine;
}

void main() {
  // CombatTuning is a global singleton; restore defaults so a dial test can't
  // bleed into the others.
  tearDown(() => CombatTuning().resetToDefaults());

  group('combat tuning dials feed the damage formula', () {
    test('higher damage scale hits harder, lower hits softer', () {
      int hit(double scale) {
        CombatTuning().damageScale = scale;
        final a = make(id: 'a');
        final b = make(id: 'b', player: false);
        final engine = armedEngine(
          players: [a],
          enemies: [b],
          rng: math.Random(1),
        );
        engine.basicAttack(a, b);
        engine.dispose();
        return b.maxHp - b.hp;
      }

      expect(hit(1.2), greaterThan(hit(0.3)));
    });

    test('higher defense weight blocks more damage', () {
      int hit(double w) {
        CombatTuning().defenseWeight = w;
        final a = make(id: 'a');
        final b = make(id: 'b', player: false, defense: 60);
        final engine = armedEngine(
          players: [a],
          enemies: [b],
          rng: math.Random(1),
        );
        engine.basicAttack(a, b);
        engine.dispose();
        return b.maxHp - b.hp;
      }

      // w=0 → defense ignored (attack dominates) → more damage than w=3.
      expect(hit(0.0), greaterThan(hit(3.0)));
    });
  });

  group('the per-hit cap (user 2026-08-29: "es soll keine Grenze geben")', () {
    // Reversed from the 2026-07-17 requirement this replaced: a big enough
    // level gap made every move an overleveled attacker owned land on the
    // exact same clamped number regardless of its own power — Forest
    // Sovereign Lv50's Vine Strike and Leaf Storm, different power stats,
    // both dealing exactly 21 to a Lv13 Umbros. That read as "power does
    // nothing" rather than as the anti-one-shot floor it actually was, so
    // the floor is off by default now; the mechanism itself stays, for
    // anyone who wants it back via the dial.
    tearDown(GameTuning.i.debugClear);

    test('off by default — an absurd attacker CAN one-shot', () {
      final glass = make(id: 'glass', hp: 30, defense: 1, speed: 5);
      final monster = make(
        id: 'monster',
        player: false,
        attack: 9999,
        speed: 99,
      );
      final engine = armedEngine(
        players: [glass],
        enemies: [monster],
        rng: math.Random(0),
      );
      engine.performAutoAction();
      expect(glass.alive, isFalse);
      engine.dispose();
    });

    test('a positive dial value still caps the hit, same as before', () {
      GameTuning.i.set(Dials.maxHitHpFraction, 0.5);
      for (var seed = 0; seed < 40; seed++) {
        final glass = make(id: 'glass', hp: 30, defense: 1, speed: 5);
        final monster = make(
          id: 'monster',
          player: false,
          attack: 9999,
          speed: 99,
        );
        final engine = armedEngine(
          players: [glass],
          enemies: [monster],
          rng: math.Random(seed),
        );
        engine.performAutoAction();
        expect(
          glass.alive,
          isTrue,
          reason: 'seed $seed: one-shot from full HP',
        );
        expect(
          glass.maxHp - glass.hp,
          lessThanOrEqualTo((glass.maxHp * 0.5).floor()),
          reason: 'seed $seed: single hit exceeded the cap',
        );
        engine.dispose();
      }
    });
  });

  // ── Simultaneous field (user design 2026-07-27) ───────────────────────
  // "Wenn pro Seite mehrere Monster kämpfen, kämpfen diese wie in einem jrpg
  // gleichzeitig … Maximal 3 Monster können pro Seite gleichzeitig kämpfen."
  //
  // These replace the 1v1 reserve group (2026-07-17), which asserted the exact
  // opposite: that a party fought one monster at a time and the rest were an
  // untargetable bench. That model is gone, so the tests that pinned it down
  // had to go with it.
  group('the field holds three a side', () {
    test('all three take turns — the bench does not', () {
      final p = [
        make(id: 'p1', speed: 20),
        make(id: 'p2', speed: 20),
        make(id: 'p3', speed: 20),
        make(id: 'p4', speed: 999), // reserve, and the fastest of the lot
      ];
      final e1 = make(id: 'e1', player: false, speed: 10);
      final engine = armedEngine(players: p, enemies: [e1]);

      expect(engine.fieldPlayers, [p[0], p[1], p[2]]);
      expect(engine.benchedPlayers, [p[3]]);
      final order = engine.forecast(8);
      // The three on the field are all in the queue…
      for (final c in [p[0], p[1], p[2], e1]) {
        expect(order.contains(c), isTrue, reason: '${c.name} misses its turns');
      }
      // …and the reserve is not, however fast it is.
      expect(order.contains(p[3]), isFalse);
    });

    test('a fourth enemy steps in the moment a slot opens', () {
      final p = make(id: 'p', attack: 9999, speed: 99);
      final e = [
        make(id: 'e1', player: false, speed: 1)..hp = 1,
        make(id: 'e2', player: false, speed: 1),
        make(id: 'e3', player: false, speed: 1),
        make(id: 'e4', player: false, speed: 1),
      ];
      final engine = armedEngine(players: [p], enemies: e);
      expect(engine.fieldEnemies, [e[0], e[1], e[2]]);

      var g = 0;
      while (e[0].alive && g++ < 20) {
        engine.basicAttack(p, e[0]);
      }
      expect(e[0].alive, isFalse);
      expect(engine.outcome, isNull);
      // No pause, no pick: the pack fills its own gap (user 2026-07-27 — the
      // enemy bench is unlimited and "springt direkt ein").
      expect(engine.fieldEnemies.contains(e[3]), isTrue);
      expect(engine.fieldEnemies.length, 3);
    });

    test('victory only when the whole enemy roster is down', () {
      final p = make(id: 'p', attack: 9999, speed: 99);
      final e = [
        for (var i = 0; i < 4; i++)
          make(id: 'e$i', player: false, speed: 1)..hp = 1,
      ];
      final engine = armedEngine(players: [p], enemies: e);
      var g = 0;
      while (engine.outcome == null && g++ < 60) {
        final target = engine.fieldEnemies.first;
        engine.basicAttack(p, target);
        // p only holds so much AP; hand the turn back when it runs dry.
        if (!engine.isPlayerTurn) engine.performAutoAction();
      }
      expect(engine.outcome, CombatOutcome.victory);
      expect(e.every((c) => !c.alive), isTrue);
    });

    test('an empty player slot pauses for a reserve, then play resumes', () {
      final p = [
        make(id: 'p1', speed: 1)..hp = 1,
        make(id: 'p2', speed: 1),
        make(id: 'p3', speed: 1),
        make(id: 'p4', speed: 1), // the reserve
      ];
      final e = make(id: 'e', player: false, attack: 9999, speed: 99);
      final engine = armedEngine(players: p, enemies: [e]);
      var g = 0;
      while (p[0].alive && g++ < 20) {
        engine.basicAttack(e, p[0]);
      }
      expect(p[0].alive, isFalse);
      expect(engine.outcome, isNull);
      expect(
        engine.needsPlayerSwitch,
        isTrue,
        reason: 'the slot is empty and p4 can fill it',
      );
      expect(engine.switchActivePlayer(3), isNull);
      expect(engine.needsPlayerSwitch, isFalse);
      // It took the FALLEN monster's slot, not somebody else's.
      expect(engine.playerField[0], p[3]);
      expect(engine.fieldPlayers.length, 3);
    });

    test('a slot nobody can fill is simply left empty', () {
      final p = [make(id: 'p1', speed: 1)..hp = 1, make(id: 'p2', speed: 1)];
      final e = make(id: 'e', player: false, attack: 9999, speed: 99);
      final engine = armedEngine(players: p, enemies: [e]);
      var g = 0;
      while (p[0].alive && g++ < 20) {
        engine.basicAttack(e, p[0]);
      }
      expect(engine.needsPlayerSwitch, isFalse, reason: 'no reserve exists');
      expect(engine.outcome, isNull, reason: 'p2 is still standing');
      expect(engine.fieldPlayers, [p[1]]);
    });

    test('defeat only when the whole player roster is down', () {
      final p1 = make(id: 'p1', speed: 1)..hp = 1;
      final e = make(id: 'e', player: false, attack: 9999, speed: 99);
      final engine = armedEngine(players: [p1], enemies: [e]);
      var g = 0;
      while (engine.outcome == null && g++ < 20) {
        engine.basicAttack(e, p1);
      }
      expect(engine.outcome, CombatOutcome.defeat);
    });

    test('a voluntary switch costs no turn — the reserve still acts', () {
      final p1 = make(id: 'p1', speed: 50);
      final bench = make(id: 'bench', speed: 5);
      final e = make(id: 'e', player: false, speed: 1);
      // Three on the field, so `bench` really is a reserve.
      final engine = armedEngine(
        players: [
          p1,
          make(id: 'p2', speed: 1),
          make(id: 'p3', speed: 1),
          bench,
        ],
        enemies: [e],
      );
      expect(engine.isPlayerTurn, isTrue);
      expect(engine.currentActor, p1);
      // Swap the ACTING monster out — the reserve inherits its slot and its
      // turn, so it is still the player's move.
      expect(engine.switchActivePlayer(3), isNull);
      expect(engine.playerField[0], bench, reason: 'it took p1\'s slot');
      expect(engine.isPlayerTurn, isTrue);
      expect(engine.currentActor, bench);
    });

    test('a monster already on the field cannot be switched in', () {
      final p1 = make(id: 'p1', speed: 50);
      final p2 = make(id: 'p2', speed: 5);
      final e = make(id: 'e', player: false, speed: 1);
      final engine = armedEngine(players: [p1, p2], enemies: [e]);
      expect(
        engine.switchActivePlayer(1),
        isNotNull,
        reason: 'p2 is standing right there',
      );
    });
  });

  test('the party is exactly a full field plus a full reserve', () {
    // The user's own numbers (2026-07-27): 3 fight at once, "max. 3 Reserve".
    // kMaxPartySize is what the linear path grows the party TO, so the two have
    // to stay locked together — raising one without the other silently means
    // either dead reserve slots or a party that cannot fill the field.
    expect(CombatEngine.kFieldSlots, 3);
    expect(kMaxPartySize, CombatEngine.kFieldSlots * 2);
  });

  group('targeting a crowded field', () {
    test('a strike hits the monster it was aimed at, not the first one', () {
      final p = make(id: 'p', attack: 200, speed: 99);
      final e = [
        make(id: 'e1', player: false, speed: 1),
        make(id: 'e2', player: false, speed: 1),
        make(id: 'e3', player: false, speed: 1),
      ];
      final engine = armedEngine(players: [p], enemies: e, rng: math.Random(1));
      engine.basicAttack(p, e[2]);
      expect(e[2].hp, lessThan(e[2].maxHp));
      expect(e[0].hp, e[0].maxHp);
      expect(e[1].hp, e[1].maxHp);
    });

    test('allEnemies finally means all of them', () {
      // Under the 1v1 model this resolved to the single active opponent, so a
      // spread move was a single-target move with a grander name.
      final blast = AbilityDef(
        id: 'blast',
        name: 'Blast',
        element: CreatureElement.shadow,
        kind: AbilityKind.damage,
        target: AbilityTarget.allEnemies,
        power: 40,
      );
      final p = make(id: 'p', abilities: [blast], stage: 2, speed: 99);
      final e = [
        for (var i = 0; i < 3; i++) make(id: 'e$i', player: false, speed: 1),
      ];
      final engine = armedEngine(players: [p], enemies: e, rng: math.Random(2));
      expect(engine.useAbility(p, blast, e[0]), isNull);
      for (final c in e) {
        expect(c.hp, lessThan(c.maxHp), reason: '${c.name} was spared');
      }
    });

    test('a stale target falls back instead of fizzling the move', () {
      final p = make(id: 'p', attack: 400, speed: 99);
      final e = [
        make(id: 'e1', player: false, speed: 1),
        make(id: 'e2', player: false, speed: 1),
      ];
      final engine = armedEngine(players: [p], enemies: e, rng: math.Random(3));
      e[0].hp = 0; // fell to an ally a moment ago; the UI still points at it
      final hit = AbilityDef(
        id: 'hit',
        name: 'Hit',
        element: CreatureElement.shadow,
        kind: AbilityKind.damage,
        target: AbilityTarget.enemy,
        power: 30,
      );
      expect(engine.useAbility(p, hit, e[0]), isNull);
      expect(e[1].hp, lessThan(e[1].maxHp));
    });
  });

  group('multi-hit and cleave (user 2026-09-08)', () {
    test('same-target multi-hit lands at most 3 times, and can reach 3', () {
      final triple = AbilityDef(
        id: 'triple',
        name: 'Triple Strike',
        element: CreatureElement.shadow,
        kind: AbilityKind.damage,
        target: AbilityTarget.enemy,
        power: 20,
        extraHitChance: 1.0,
        extraHitSameTarget: true,
      );
      var maxHits = 0;
      for (var seed = 0; seed < 30; seed++) {
        final p = make(id: 'p', abilities: [triple], stage: 2, speed: 99);
        final e = make(id: 'e', player: false, hp: 5000, speed: 1);
        final engine = armedEngine(
          players: [p],
          enemies: [e],
          rng: math.Random(seed),
        );
        expect(engine.useAbility(p, triple, e), isNull);
        final hits = engine.lastEvents
            .where((ev) => ev.target == e && !ev.debuff)
            .length;
        expect(
          hits,
          lessThanOrEqualTo(3),
          reason: 'capped at 3 total hits regardless of chance',
        );
        if (hits > maxHits) maxHits = hits;
      }
      expect(
        maxHits,
        3,
        reason:
            'a certain (100 %) extra-hit chance must reach the 3-hit '
            'cap at least once in 30 tries',
      );
    });

    test('same-target multi-hit never spills onto another enemy', () {
      final triple = AbilityDef(
        id: 'triple2',
        name: 'Triple Strike',
        element: CreatureElement.shadow,
        kind: AbilityKind.damage,
        target: AbilityTarget.enemy,
        power: 20,
        extraHitChance: 1.0,
        extraHitSameTarget: true,
      );
      final p = make(id: 'p', abilities: [triple], stage: 2, speed: 99);
      final e = [
        make(id: 'e0', player: false, hp: 5000, speed: 1),
        make(id: 'e1', player: false, hp: 5000, speed: 1),
      ];
      final engine = armedEngine(players: [p], enemies: e, rng: math.Random(5));
      expect(engine.useAbility(p, triple, e[0]), isNull);
      expect(
        e[1].hp,
        e[1].maxHp,
        reason: 'a same-target move never touches a different enemy',
      );
    });

    test('cleave stops early with only one enemy on the field', () {
      final cleave = AbilityDef(
        id: 'cleave_solo',
        name: 'Cleave',
        element: CreatureElement.shadow,
        kind: AbilityKind.damage,
        target: AbilityTarget.enemy,
        power: 20,
        extraHitChance: 1.0,
      );
      final p = make(id: 'p', abilities: [cleave], stage: 2, speed: 99);
      final solo = make(id: 'solo', player: false, hp: 5000, speed: 1);
      final engine = armedEngine(
        players: [p],
        enemies: [solo],
        rng: math.Random(9),
      );
      expect(engine.useAbility(p, cleave, solo), isNull);
      expect(
        engine.lastEvents.where((ev) => !ev.debuff).length,
        1,
        reason:
            'no OTHER enemy exists to cleave onto, so it stops at 1 hit '
            'even at a certain extra-hit chance',
      );
    });

    test('cleave never hits the same enemy twice, and can reach 3 distinct '
        'enemies', () {
      final cleave = AbilityDef(
        id: 'cleave_field',
        name: 'Cleave',
        element: CreatureElement.shadow,
        kind: AbilityKind.damage,
        target: AbilityTarget.enemy,
        power: 20,
        extraHitChance: 1.0,
      );
      var maxDistinct = 0;
      for (var seed = 0; seed < 30; seed++) {
        final p = make(id: 'p', abilities: [cleave], stage: 2, speed: 99);
        final e = [
          for (var i = 0; i < 3; i++)
            make(id: 'e$i', player: false, hp: 5000, speed: 1),
        ];
        final engine = armedEngine(
          players: [p],
          enemies: e,
          rng: math.Random(seed),
        );
        expect(engine.useAbility(p, cleave, e[0]), isNull);
        final hitEvents = engine.lastEvents.where(
          (ev) => !ev.debuff && ev.target != p,
        );
        final distinctTargets = hitEvents.map((ev) => ev.target).toSet();
        expect(
          distinctTargets.length,
          hitEvents.length,
          reason: 'cleave must never land twice on the same enemy',
        );
        if (distinctTargets.length > maxDistinct) {
          maxDistinct = distinctTargets.length;
        }
      }
      expect(
        maxDistinct,
        3,
        reason:
            'a certain (100 %) extra-hit chance must reach 3 distinct '
            'enemies at least once in 30 tries with 3 up',
      );
    });
  });

  group('extra-hit pricing (user 2026-09-08)', () {
    test('totalPower prices extra hits by their compounding chance', () {
      final move = AbilityDef(
        id: 'x',
        name: 'X',
        element: CreatureElement.fire,
        kind: AbilityKind.damage,
        target: AbilityTarget.enemy,
        power: 40,
        extraHitChance: 0.5,
      );
      // 40 (hit 1) + 40×0.5 (expected hit 2) + 40×0.5×0.5 (expected hit 3).
      expect(move.totalPower, closeTo(40 + 20 + 10, 0.001));
    });

    test('a chance to hit again costs more AP than a plain hit of the same '
        'power', () {
      final plain = AbilityDef(
        id: 'plain',
        name: 'Plain',
        element: CreatureElement.fire,
        kind: AbilityKind.damage,
        target: AbilityTarget.enemy,
        power: 80,
      );
      final withExtra = AbilityDef(
        id: 'extra',
        name: 'Extra',
        element: CreatureElement.fire,
        kind: AbilityKind.damage,
        target: AbilityTarget.enemy,
        power: 80,
        extraHitChance: 0.6,
      );
      expect(
        CombatEngine.abilityApCost(withExtra),
        greaterThan(CombatEngine.abilityApCost(plain)),
      );
    });
  });

  test('faster combatant acts first and more often', () {
    final fast = make(id: 'fast', speed: 20);
    final slow = make(id: 'slow', player: false, speed: 10);
    final engine = armedEngine(players: [fast], enemies: [slow]);

    expect(engine.currentActor, fast);
    final order = engine.forecast(9);
    final fastTurns = order.where((c) => c == fast).length;
    final slowTurns = order.where((c) => c == slow).length;
    // Double speed = double turn frequency.
    expect(fastTurns, greaterThanOrEqualTo(slowTurns * 2 - 1));
  });

  test('basic attack damages and spends AP', () {
    // The battle opens LEAN (user 2026-07-20): the first actor holds only
    // kStartApFirst (2) AP. Since 2026-09-08 ("attack soll nur 2 AP
    // kosten") that is now enough to attack immediately — the asymmetric
    // opening (2 AP vs. 3 for whoever goes second) still favours the second
    // actor, it just no longer locks the FIRST one out of acting at all,
    // which is what "so dass man diese auch benutzt" asked for.
    final a = make(id: 'a');
    final b = make(id: 'b', player: false);
    final engine = CombatEngine(
      players: [a],
      enemies: [b],
      rng: math.Random(42),
    );
    expect(engine.turnAp, kStartApFirst);
    expect(
      kStartApFirst,
      greaterThanOrEqualTo(kBasicAttackApCost),
      reason: 'the opener can now afford an attack on turn 1',
    );
    engine.basicAttack(a, b);
    expect(b.hp, lessThan(b.maxHp));
    expect(a.ap, kStartApFirst - kBasicAttackApCost);
    expect(engine.outcome, isNull);
  });

  group('action points (user redesign 2026-07-20)', () {
    test('capacity 4/6/8 and regen 2/3/4 grow with evolution stage', () {
      expect(maxActionPointsForStage(0), 4); // 1st form
      expect(maxActionPointsForStage(1), 6); // 2nd form
      expect(maxActionPointsForStage(2), 8); // 3rd form
      expect(maxActionPointsForStage(9), 8); // clamped past the final stage
      // 2/3/4, not 3/4/5 (user 2026-09-07).
      expect(apRegenForStage(0), 2);
      expect(apRegenForStage(1), 3);
      expect(apRegenForStage(2), 4);
      expect(apRegenForStage(9), 4);
      // THE rule the whole redesign rests on: regen sits strictly BELOW
      // capacity, so a full pool can only ever come from holding back.
      for (var s = 0; s < 3; s++) {
        expect(
          apRegenForStage(s),
          lessThan(maxActionPointsForStage(s)),
          reason: 'stage $s would refill itself every turn',
        );
      }
    });

    test('the battle opens on 2 AP for the first actor, 3 for the other', () {
      // Equal speed → they strictly alternate (the index epsilon puts the
      // player first). A faster `a` would simply take two turns in a row and
      // never hand over, which is not what this is about.
      final a = make(id: 'a');
      final b = make(id: 'b', player: false);
      final engine = CombatEngine(players: [a], enemies: [b]);
      expect(engine.currentActor, a);
      expect(a.ap, kStartApFirst);
      expect(b.ap, kStartApSecond);
      // ...and the second monster's OWN first turn is that 3, not 3 + regen.
      engine.endTurn();
      expect(engine.currentActor, b);
      expect(engine.turnAp, kStartApSecond);
    });

    test('AP regenerate onto what is left — they are not refilled', () {
      final a = make(id: 'a', stage: 2); // capacity 8, regen 5
      final b = make(id: 'b', player: false, hp: 5000);
      final engine = CombatEngine(players: [a], enemies: [b]);
      expect(a.ap, kStartApFirst);
      engine.endTurn(); // bank the 2
      engine.basicAttack(b, a); // enemy swings, turn comes back
      expect(engine.currentActor, a);
      expect(
        a.ap,
        kStartApFirst + apRegenForStage(2),
        reason: 'a refill would have handed it the full 8',
      );
    });

    test('regen stops at the capacity', () {
      final a = make(id: 'a'); // capacity 4, regen 3
      final b = make(id: 'b', player: false, hp: 5000);
      final engine = CombatEngine(players: [a], enemies: [b]);
      for (var i = 0; i < 3; i++) {
        engine.endTurn(); // never spend
        engine.basicAttack(b, a);
      }
      expect(a.ap, maxActionPointsForStage(0));
    });

    test('you can bank AP to afford a move one turn could not pay for', () {
      // The point of the redesign, in one test.
      final big = AbilityDef(
        id: 'big',
        name: 'Big',
        element: CreatureElement.fire,
        kind: AbilityKind.damage,
        target: AbilityTarget.enemy,
        power: 60,
        apCost: 4,
      );
      final a = make(id: 'a', abilities: [big]);
      final b = make(id: 'b', player: false, hp: 5000);
      final engine = CombatEngine(players: [a], enemies: [b]);
      expect(
        engine.useAbility(a, big, b),
        isNotNull,
        reason: '2 AP on the opening turn cannot pay 4',
      );
      engine.endTurn();
      engine.basicAttack(b, a);
      expect(a.ap, 4); // 2 banked + 3 regen, capped at 4
      expect(engine.useAbility(a, big, b), isNull);
      expect(a.ap, 0);
    });

    test('the AI does not bank when an affordable hit finishes the target', () {
      // Regression (live QA 2026-11-29): a starter kept saving for Splash
      // while a faster wild knocked it out — one Attack would have won.
      final attack = AbilityDef(
        id: 'attack',
        name: 'Attack',
        element: CreatureElement.neutral,
        kind: AbilityKind.damage,
        target: AbilityTarget.enemy,
        power: 40,
        apCost: 2,
      );
      final big = AbilityDef(
        id: 'big',
        name: 'Big',
        element: CreatureElement.fire,
        kind: AbilityKind.damage,
        target: AbilityTarget.enemy,
        power: 150,
        apCost: 4,
      );
      CombatEngine duel(int foeHp) {
        final a = make(id: 'a', speed: 200, abilities: [attack, big]);
        final b = make(id: 'b', player: false, speed: 10, hp: foeHp);
        final engine = CombatEngine(
          players: [a],
          enemies: [b],
          rng: math.Random(2),
        );
        a.ap = 3; // the attack is affordable, Big is not
        return engine;
      }

      final weak = duel(5);
      expect(weak.isPlayerTurn, isTrue);
      weak.performAutoAction();
      expect(weak.lastAction, isNot(contains('builds AP')));
      expect(weak.enemies.single.alive, isFalse);

      // A target the attack cannot drop: banking for Big still happens.
      final tough = duel(5000);
      tough.performAutoAction();
      expect(tough.lastAction, contains('builds AP'));
    });

    test('buffs and debuffs are cheap — play them alongside an attack', () {
      // User 2026-07-17: buffs/debuffs should be worth playing, so they cost
      // little — a buff + an attack fits inside one turn (2 + 3 = 5).
      final buff = AbilityDef(
        id: 'rage',
        name: 'Rage',
        element: CreatureElement.shadow,
        kind: AbilityKind.buff,
        target: AbilityTarget.self,
        selfBuff: SelfBuffKind.rage,
      );
      final debuffMove = AbilityDef(
        id: 'weaken',
        name: 'Weaken',
        element: CreatureElement.shadow,
        kind: AbilityKind.damage,
        target: AbilityTarget.enemy,
        power: 20,
        inflictDebuff: SecondaryDebuffKind.speedDown,
      );
      final bigHit = AbilityDef(
        id: 'blast',
        name: 'Blast',
        element: CreatureElement.shadow,
        kind: AbilityKind.damage,
        target: AbilityTarget.enemy,
        power: 90,
      );
      // A buff is a flat cheap cost; a debuff move is capped mid; a big pure
      // attack is expensive. The buff floor is kBuffApCost, but a buff/debuff
      // at catalog-default magnitude/duration (raised 2026-09-08, "Buffs und
      // Debuffs sollen sich wirklich lohnen") now prices a bit ABOVE that
      // floor — still clearly cheaper than a heavy pure attack, just no
      // longer pinned to an exact digit here.
      expect(
        CombatEngine.abilityApCost(buff),
        greaterThanOrEqualTo(kBuffApCost),
      );
      expect(
        CombatEngine.abilityApCost(buff),
        lessThan(CombatEngine.abilityApCost(bigHit)),
      );
      expect(
        CombatEngine.abilityApCost(debuffMove),
        lessThan(CombatEngine.abilityApCost(bigHit)),
      );
    });

    test('a banked pool buys two attacks in one turn', () {
      // capacity 8, regen 4 (user 2026-09-07 dropped the 3rd-form regen from
      // 5 to 4); attack costs 2 AP, not 3 (user 2026-09-08 made the basic
      // attack's cost an explicit dial instead of power-derived) — see
      // Dials.apRegen3/basicAttackApCost's own doc comments.
      final a = make(id: 'a', stage: 2); // capacity 8, regen 4
      final b = make(id: 'b', player: false, hp: 5000);
      final engine = CombatEngine(players: [a], enemies: [b]);
      engine.endTurn(); // bank the opening 2
      engine.basicAttack(b, a);
      expect(engine.turnAp, 6); // 2 + 4
      engine.basicAttack(a, b); // 6 → 4
      expect(engine.currentActor, a, reason: 'still a\'s turn, 4 AP left');
      engine.basicAttack(a, b); // 4 → 2
      expect(engine.currentActor, a, reason: 'still a\'s turn, 2 AP left (>= attack cost)');
      engine.basicAttack(a, b); // 2 → 0
      expect(engine.currentActor, b, reason: '0 AP < 2, a\'s turn ends');
    });

    test('End Turn banks the unspent AP instead of forfeiting them', () {
      // The old rule threw the remainder away, which made holding back
      // pointless — the exact thing this redesign removes.
      final a = make(id: 'a', stage: 2);
      final b = make(id: 'b', player: false);
      final engine = CombatEngine(players: [a], enemies: [b]);
      expect(engine.isPlayerTurn, isTrue);
      final before = a.ap;
      engine.endTurn();
      expect(engine.currentActor, b);
      expect(a.ap, before, reason: 'unspent AP are kept, not lost');
    });

    test(
      'a switch is paid by the monster leaving; the reserve keeps its own',
      () {
        final a = make(id: 'a', stage: 2, speed: 50);
        // Three on the field, so `b` is a genuine reserve (the field holds 3 a
        // side since 2026-07-27).
        final filler1 = make(id: 'f1', speed: 1);
        final filler2 = make(id: 'f2', speed: 1);
        final b = make(id: 'b', stage: 2);
        final e = make(id: 'e', player: false, speed: 1);
        final engine = CombatEngine(
          players: [a, filler1, filler2, b],
          enemies: [e],
        );
        expect(engine.currentActor, a);
        expect(a.ap, kStartApFirst);
        final ok = engine.switchActivePlayer(3);
        expect(ok, isNull);
        expect(engine.playerField[0], b);
        expect(
          a.ap,
          kStartApFirst - kSwitchApCost,
          reason: 'the outgoing monster pays out of its own pool',
        );
        expect(
          b.ap,
          kStartApSecond,
          reason: 'the reserve arrives on its own AP — nothing is handed over',
        );
      },
    );
  });

  test(
    'type matrix: 1.5 super-effective beats 0.5 resisted (STAB held equal)',
    () {
      final fireMove = AbilityDef(
        id: 'fire_move',
        name: 'Fire Move',
        element: CreatureElement.fire,
        kind: AbilityKind.damage,
        target: AbilityTarget.enemy,
        power: 80,
      );

      int damageAgainst(CreatureElement targetElement) {
        // Attacker is ALSO fire, so STAB (1.5x) applies identically in both
        // calls — only the target's element (and thus the type multiplier)
        // differs between the two measurements.
        // Stage 2 → 7 AP, enough for the power-80 move (6 AP).
        final attacker = make(id: 'atk', abilities: [fireMove], stage: 2);
        final target = make(
          id: 'tgt',
          player: false,
          element: targetElement,
          hp: 5000,
        );
        final engine = armedEngine(
          players: [attacker],
          enemies: [target],
          rng: math.Random(7), // same seed -> same variance/crit both runs
        );
        final error = engine.useAbility(attacker, fireMove, target);
        expect(error, isNull);
        return 5000 - target.hp;
      }

      final vsPlant = damageAgainst(CreatureElement.plant); // 1.5x
      final vsWater = damageAgainst(CreatureElement.water); // 0.5x
      expect(vsPlant, greaterThan(vsWater));
      // 1.5x vs 0.5x with identical variance/crit -> factor 3 up to floor
      // rounding (user lowered advantage from 2.0 to 1.5, 2026-07-17).
      expect(vsPlant, closeTo(vsWater * 3, 2.99));
    },
  );

  test('Licht hits Schatten hard (not the reverse) and both resist themselves', () {
    // Advantage is 1.5 (not 2.0) since 2026-07-17; self-resist stays 0.5.
    // Schatten → Licht became 0.5 on 2026-11-17 (3 strengths / 3 weaknesses).
    expect(CreatureElement.light.multiplierVs(CreatureElement.shadow), 1.5);
    expect(CreatureElement.shadow.multiplierVs(CreatureElement.light), 0.5);
    expect(CreatureElement.light.multiplierVs(CreatureElement.light), 0.5);
    expect(CreatureElement.shadow.multiplierVs(CreatureElement.shadow), 0.5);
  });

  group('ability AP cost (user 2026-07-19)', () {
    test(
      'an explicit apCost overrides the derived cost (clamped to the cap)',
      () {
        const powerful = AbilityDef(
          id: 'x',
          name: 'X',
          element: CreatureElement.shadow,
          kind: AbilityKind.damage,
          target: AbilityTarget.enemy,
          power: 200,
        );
        // Auto (apCost 0): power 200 derives the ceiling, which the 2026-07-20
        // AP redesign raised to the final form's capacity.
        expect(CombatEngine.abilityApCost(powerful), kMaxActionPoints);
        // Explicit wins.
        expect(CombatEngine.abilityApCost(powerful.withApCost(3)), 3);
        // Explicit is clamped into 1..kMaxActionPoints.
        expect(
          CombatEngine.abilityApCost(powerful.withApCost(99)),
          kMaxActionPoints,
        );
      },
    );

    test('a starting ability (unlockStage 0) is capped at 4 AP', () {
      kAbilityDefs['nuke'] = const AbilityDef(
        id: 'nuke',
        name: 'Nuke',
        element: CreatureElement.shadow,
        kind: AbilityKind.damage,
        target: AbilityTarget.enemy,
        power: 200, // auto-derives 7 AP
      );
      addTearDown(() => kAbilityDefs.remove('nuke'));

      const species = SpeciesDef(
        id: 'sp',
        name: 'Sp',
        element: CreatureElement.shadow,
        rarity: CreatureRarity.common,
        stats: {},
        stages: [
          SpeciesStage(name: 'a'),
          SpeciesStage(name: 'b'),
          SpeciesStage(name: 'c'),
        ],
        abilities: [SpeciesAbility(abilityId: 'nuke', unlockStage: 0)],
      );

      // Every combatant also carries the universal Attack ability now (user
      // 2026-09-03: "attack soll eine normale Fähigkeit sein" —
      // Combatant._resolveAbilities puts it on everyone ahead of the
      // species' own moves), so it's `.abilities` as a whole, not `.single`.
      AbilityDef nukeOf(Combatant c) =>
          c.abilities.firstWhere((a) => a.id == 'nuke');

      // The cap is for a move a PLAYER trained (balance run 2026-11-29: a wild
      // only fields what its stage pays at full price — see the next test).
      CreatureInstance trained(int level, int stage) => CreatureInstance(
        id: 'i$level',
        userId: 'u',
        speciesId: 'sp',
        gender: CreatureGender.male,
        level: level,
        stage: stage,
        statBase: {for (final s in CreatureStat.values) s: 20.0},
        statSlope: {for (final s in CreatureStat.values) s: 1.0},
        equippedAbilityIds: const ['attack', 'nuke'],
      );

      // Base form (stage 0 → 4 AP): the power-200 starting move is capped to 4.
      final base = Combatant.fromInstance(trained(1, 0));
      expect(nukeOf(base).resolvedApCost, 4);

      // Even on the final evolution the SAME starting move stays capped at its
      // unlock stage's 4 AP.
      final evolved = Combatant.fromInstance(trained(99, 2));
      expect(nukeOf(evolved).resolvedApCost, 4);
      expect(species.id, 'sp');
    });

    test('a wild never fields a move its stage cannot pay in full', () {
      // Regression (balance run 2026-11-29): "strongest first" + the stage cap
      // gave every Lv-1 wild a power-100 move for 4 AP.
      kAbilityDefs['nuke'] = const AbilityDef(
        id: 'nuke',
        name: 'Nuke',
        element: CreatureElement.shadow,
        kind: AbilityKind.damage,
        target: AbilityTarget.enemy,
        power: 200, // auto-derives 7+ AP
      );
      kAbilityDefs['jab'] = const AbilityDef(
        id: 'jab',
        name: 'Jab',
        element: CreatureElement.shadow,
        kind: AbilityKind.damage,
        target: AbilityTarget.enemy,
        power: 26, // 2 AP
      );
      addTearDown(() => kAbilityDefs
        ..remove('nuke')
        ..remove('jab'));
      const species = SpeciesDef(
        id: 'sp',
        name: 'Sp',
        element: CreatureElement.shadow,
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
      final young = Combatant.fromSpecies(species, level: 1, id: 'w');
      expect(young.abilities.map((a) => a.id), isNot(contains('nuke')));
      expect(young.abilities.map((a) => a.id), contains('jab'));
      // The final form's 8-AP pool pays for it — the strong wild keeps it.
      final adult = Combatant.fromSpecies(species, level: 30, id: 'w');
      expect(adult.abilities.map((a) => a.id), contains('nuke'));
    });

    test('a wild legendary fights at its own level, not the lair curve', () {
      // Regression (balance run 2026-11-29): the Lv-20 region boss read the
      // owned-legendary asymptote and fought like a Lv-61 monster.
      const legend = SpeciesDef(
        id: 'legend',
        name: 'Legend',
        element: CreatureElement.light,
        rarity: CreatureRarity.legendary,
        stats: {
          CreatureStat.hp: StatCurve(stageBase: [50, 50, 50], growth: 1),
          CreatureStat.attack: StatCurve(stageBase: [50, 50, 50], growth: 1),
        },
        stages: [
          SpeciesStage(name: 'a'),
          SpeciesStage(name: 'b'),
          SpeciesStage(name: 'c'),
        ],
      );
      final boss = Combatant.fromSpecies(
        legend,
        level: 20,
        id: 'b',
        isBoss: true,
      );
      // Legendaries roll no spread: 50 + 1 × 19 = 69, × the boss mult (1.0 since 2026-12-05: bosses are steered by level only).
      expect(boss.stat(CreatureStat.hp), 69);
      expect(boss.stat(CreatureStat.attack), 69);
    });
  });

  test('ability requires AP and reports an error instead of acting', () {
    // Power 100 → 7 AP; a base-stage monster only has 4, so it's refused.
    final pricey = AbilityDef(
      id: 'pricey',
      name: 'Pricey',
      element: CreatureElement.shadow,
      kind: AbilityKind.damage,
      target: AbilityTarget.enemy,
      power: 100,
    );
    final a = make(id: 'a', abilities: [pricey]);
    final b = make(id: 'b', player: false);
    final engine = armedEngine(players: [a], enemies: [b]);

    final error = engine.useAbility(a, pricey, b);

    expect(error, isNotNull);
    expect(b.hp, b.maxHp); // nothing happened
    expect(engine.currentActor, isNot(b)); // turn NOT consumed
  });

  test('haste buff makes a slow combatant overtake in the forecast', () {
    final slowAlly = make(id: 'slow', speed: 10);
    final enemy = make(id: 'enemy', player: false, speed: 15);
    final engine = armedEngine(players: [slowAlly], enemies: [enemy]);

    final before = engine.forecast(6).where((c) => c == slowAlly).length;
    slowAlly.applySelfBuff(SelfBuffKind.haste);
    final after = engine.forecast(6).where((c) => c == slowAlly).length;

    expect(after, greaterThan(before));
  });

  test('victory when all enemies die; the reward is the kill formula', () {
    final a = make(id: 'a', attack: 999);
    final weak = make(id: 'weak', player: false, hp: 1, defense: 0);
    final engine = armedEngine(
      players: [a],
      enemies: [weak],
      rng: math.Random(1),
    );

    engine.basicAttack(a, weak);

    expect(engine.outcome, CombatOutcome.victory);
    // Read through the CONFIG rather than restating its numbers — the curve
    // is dev-tunable, and a literal here only ever pinned the day it was
    // written (it said 9 · L^2.3 long after the default moved to L^1.3).
    expect(engine.totalXpReward, kXpBalance.killXp(weak.level).round());
  });

  test('heal never exceeds max HP', () {
    // 1v1 reserve model: the only ally on the field is the caster itself, so a
    // heal is a self-heal.
    final mend = AbilityDef(
      id: 'mend',
      name: 'Mend',
      element: CreatureElement.shadow,
      kind: AbilityKind.heal,
      target: AbilityTarget.ally,
      healPct: 0.99,
    );
    final healer = make(id: 'healer', abilities: [mend], stage: 2); // 7 AP
    healer.hp = 50;
    final enemy = make(id: 'enemy', player: false);
    final engine = armedEngine(players: [healer], enemies: [enemy]);

    engine.useAbility(healer, mend, healer);

    expect(healer.hp, healer.maxHp);
  });

  test('lifesteal heals the attacker a fraction of the damage dealt', () {
    final drain = AbilityDef(
      id: 'drain',
      name: 'Drain',
      element: CreatureElement.shadow,
      kind: AbilityKind.damage,
      target: AbilityTarget.enemy,
      power: 80,
      lifestealPct: 0.5,
    );
    final attacker = make(id: 'atk', abilities: [drain], stage: 2); // 7 AP
    attacker.hp = 10;
    final target = make(id: 'tgt', player: false, hp: 500);
    final engine = armedEngine(
      players: [attacker],
      enemies: [target],
      rng: math.Random(3),
    );

    engine.useAbility(attacker, drain, target);

    expect(attacker.hp, greaterThan(10));
  });

  test('burn deals end-of-turn DoT and lowers attack', () {
    final burnMove = AbilityDef(
      id: 'burn_move',
      name: 'Burn Move',
      element: CreatureElement.shadow,
      kind: AbilityKind.damage,
      target: AbilityTarget.enemy,
      power: 10,
      inflictMain: MainStatusKind.burn,
      inflictMainChance: 1.0,
    );
    final attacker = make(id: 'atk', speed: 20, abilities: [burnMove]);
    final target = make(id: 'tgt', player: false, speed: 10, hp: 1000);
    final engine = armedEngine(
      players: [attacker],
      enemies: [target],
      rng: math.Random(5),
    );

    engine.useAbility(attacker, burnMove, target);
    expect(target.mainStatus, MainStatusKind.burn);
    expect(
      target.effectiveAttack,
      closeTo(target.stat(CreatureStat.attack) * 0.80, 0.01),
    );

    // Advance until the burned target has taken its own turn (and thus its
    // end-of-turn DoT tick) at least once.
    final hpBeforeDot = target.hp;
    var guard = 0;
    while (target.mainStatus != null && guard < 30) {
      if (engine.currentActor == target) {
        engine.basicAttack(target, attacker);
        break;
      }
      engine.performAutoAction();
      guard++;
    }
    expect(target.hp, lessThan(hpBeforeDot));
  });

  test('auto action fights until someone wins', () {
    final a = make(id: 'a', speed: 12);
    final b = make(id: 'b', player: false, speed: 10);
    final engine = armedEngine(players: [a], enemies: [b], rng: math.Random(3));

    var guard = 0;
    while (engine.outcome == null && guard < 200) {
      engine.performAutoAction();
      guard++;
    }
    expect(engine.outcome, isNotNull);
    expect(guard, lessThan(200));
  });
}
