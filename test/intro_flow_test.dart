import 'dart:math' as math;

import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/creatures/models/area.dart';
import 'package:boddygame/features/creatures/models/combatant.dart';
import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/creatures/models/creature_instance.dart';
import 'package:boddygame/features/creatures/models/species_def.dart';
import 'package:boddygame/features/creatures/services/capture_math.dart';
import 'package:boddygame/features/creatures/services/gather_math.dart';
import 'package:boddygame/features/onboarding/intro_flow.dart';
import 'package:boddygame/features/settlement/data/building_definitions.dart';
import 'package:boddygame/features/settlement/models/placed_building.dart';
import 'package:boddygame/features/settlement/services/game_engine.dart';

const _area = AreaDef(
  id: 'a',
  name: 'A',
  emoji: '🌲',
  order: 1,
  battleStage: 1,
);

const _spot = ResourceSpotDef(
  id: 'sp',
  resource: 'wood',
);

CreatureInstance _mob() => CreatureInstance(
  id: 'c',
  userId: 'u',
  speciesId: 's',
  gender: CreatureGender.male,
  statBase: const {
    CreatureStat.gathering: 25.0,
    CreatureStat.carry: 40.0,
  },
  statSlope: const {},
);

SpeciesDef _species() => SpeciesDef(
  id: 'mouse',
  name: 'Mouse',
  element: CreatureElement.fire,
  rarity: CreatureRarity.common,
  stats: const {
    CreatureStat.hp: StatCurve(stageBase: [60, 60, 60], growth: 1.5),
    CreatureStat.attack: StatCurve(stageBase: [40, 40, 40], growth: 1),
    CreatureStat.defense: StatCurve(stageBase: [40, 40, 40], growth: 1),
  },
  stages: const [
    SpeciesStage(name: 's'),
    SpeciesStage(name: 's'),
    SpeciesStage(name: 's'),
  ],
);

SpeciesDef _rarity(
  String id,
  CreatureRarity rarity, {
  CreatureElement element = CreatureElement.fire,
}) => SpeciesDef(
  id: id,
  name: id,
  element: element,
  rarity: rarity,
  stats: const {},
  stages: const [
    SpeciesStage(name: 's'),
    SpeciesStage(name: 's'),
    SpeciesStage(name: 's'),
  ],
);

void main() {
  group('starter pool', () {
    tearDown(kSpeciesDefs.clear);

    test('offers the fire/water/plant epics and nothing else', () {
      kSpeciesDefs
        ..clear()
        ..addAll({
          'fire': _rarity('fire', CreatureRarity.epic,
              element: CreatureElement.fire),
          'water': _rarity('water', CreatureRarity.epic,
              element: CreatureElement.water),
          'plant': _rarity('plant', CreatureRarity.epic,
              element: CreatureElement.plant),
          // Not starters: an epic of the wrong element, and the right element
          // at the wrong rarity.
          'shadow': _rarity('shadow', CreatureRarity.epic,
              element: CreatureElement.shadow),
          'commonFire': _rarity('commonFire', CreatureRarity.common,
              element: CreatureElement.fire),
        });
      final choices = starterChoices();
      expect(choices, hasLength(3));
      expect(choices.every((s) => s.rarity == CreatureRarity.epic), isTrue);
      expect(
        choices.map((s) => s.element).toSet(),
        {CreatureElement.fire, CreatureElement.water, CreatureElement.plant},
      );
    });

    test('is empty when content exists but no starter epic does', () {
      // Not the same as "no species defined" — the picker says so, because
      // otherwise a dev sees "none defined" while staring at their species.
      kSpeciesDefs
        ..clear()
        ..addAll({'leg': _rarity('leg', CreatureRarity.legendary)});
      expect(kSpeciesDefs, isNotEmpty);
      expect(starterChoices(), isEmpty);
    });

    test('is sorted by name so the grid order is stable', () {
      kSpeciesDefs
        ..clear()
        ..addAll({
          'c': _rarity('c', CreatureRarity.epic,
              element: CreatureElement.fire),
          'a': _rarity('a', CreatureRarity.epic,
              element: CreatureElement.water),
          'b': _rarity('b', CreatureRarity.epic,
              element: CreatureElement.plant),
        });
      expect(starterChoices().map((s) => s.name), ['a', 'b', 'c']);
    });
  });

  group('IntroStep', () {
    test('walks the chain in order and terminates at done', () {
      var step = IntroStep.values.first;
      final seen = <IntroStep>[step];
      while (step != IntroStep.done) {
        step = step.next;
        seen.add(step);
      }
      expect(seen, IntroStep.values);
      // done is absorbing — a late milestone callback can't wrap around.
      expect(IntroStep.done.next, IntroStep.done);
    });

    test('the script order encodes its causal chain', () {
      // Each bound is a real dependency of the guided script, not taste:
      int at(IntroStep s) => s.index;
      // The welcome blurb comes before anything is asked of the player.
      expect(at(IntroStep.welcome), 0);
      // Nothing works without a creature.
      expect(at(IntroStep.pickStarter), lessThan(at(IntroStep.firstNode)));
      // The first node fight is what leaves the starter hurt.
      expect(
        at(IntroStep.firstNode),
        lessThan(at(IntroStep.buildHealingHut)),
      );
      // The hut must stand before it can be linked up...
      expect(
        at(IntroStep.buildHealingHut),
        lessThan(at(IntroStep.buildRoad)),
      );
      // ...and connected before a healer can be stationed there.
      expect(
        at(IntroStep.buildRoad),
        lessThan(at(IntroStep.assignHealer)),
      );
      // ...and before it can treat anyone.
      expect(
        at(IntroStep.assignHealer),
        lessThan(at(IntroStep.healStarter)),
      );
      // A hurt starter can't hunt — heal first, catch second.
      expect(at(IntroStep.healStarter), lessThan(at(IntroStep.firstCapture)));
      // Two monsters before the second node is asked of them.
      expect(at(IntroStep.firstCapture), lessThan(at(IntroStep.secondNode)));
    });

    test('stored numbers are unique and the old ones never move', () {
      final stored = [for (final s in IntroStep.values) s.stored];
      expect(stored.toSet().length, stored.length);
      // Every finished account holds 9.
      expect(IntroStep.done.stored, 9);
      expect(IntroStep.secondNode.stored, 8);
      for (final s in IntroStep.values) {
        expect(IntroStep.fromStored(s.stored), s);
      }
    });

    test('the Scout Post comes after battle 2 and fits beside the Castle', () {
      expect(
        IntroStep.buildScoutPost.index,
        greaterThan(IntroStep.secondNode.index),
      );
      expect(buildingUnlockBattle('scout_post'), 2);
      PlacedBuilding at(String id, String type, int x, int y, [int rot = 0]) =>
          PlacedBuilding(
            id: id,
            settlementId: 's',
            buildingTypeId: type,
            gridX: x,
            gridY: y,
            level: 1,
            rotation: rot,
            placedAt: DateTime.utc(2026),
            constructionSecondsRequired: 0,
            constructionSecondsBuilt: 0,
            isComplete: true,
          );
      final castle = at('c', 'castle', kMainHallStartX, kMainHallStartY);
      final road = at('r', 'road', kTutorialScoutRoadX, kTutorialScoutRoadY);
      final post = at(
        'p',
        'scout_post',
        kTutorialScoutPostX,
        kTutorialScoutPostY,
        kTutorialScoutPostRotation,
      );
      expect(
        GameEngine.isAreaBuildable(post.gridX, post.gridY, 6, 6, [castle]),
        isTrue,
      );
      expect(
        GameEngine.connectedBuildingIds([castle, road, post]),
        contains('p'),
      );
    });

    test('every build step points at a real bundled building', () {
      for (final entry in kIntroBuildSteps.entries) {
        expect(
          kFallbackBuildingDefs.containsKey(entry.value),
          isTrue,
          reason: '${entry.value} is not a bundled building',
        );
        expect(introBuildTarget(entry.key), entry.value);
      }
      // Steps that aren't build steps have no target.
      expect(introBuildTarget(IntroStep.pickStarter), isNull);
      expect(introBuildTarget(IntroStep.done), isNull);
    });

    test('only done is inactive — the jumpstart window is the chain', () {
      for (final s in IntroStep.values) {
        expect(s.isActive, s != IntroStep.done, reason: s.name);
      }
    });

    test('an out-of-range persisted value reads as done, never as step 0', () {
      // The failure that matters: a veteran whose column is missing/garbage
      // must NOT be dropped back into the tutorial with a fresh jumpstart.
      expect(IntroStep.fromStored(-1), IntroStep.done);
      expect(IntroStep.fromStored(99), IntroStep.done);
      expect(IntroStep.fromStored(0), IntroStep.welcome);
      expect(
        IntroStep.fromStored(IntroStep.done.stored),
        IntroStep.done,
      );
    });
  });

  group('intro cards', () {
    test('every active step has copy, and done has none', () {
      for (final s in IntroStep.values) {
        final card = introCardFor(s);
        if (s == IntroStep.done) {
          expect(card, isNull);
          continue;
        }
        expect(card, isNotNull, reason: s.name);
        expect(card!.title.trim(), isNotEmpty, reason: s.name);
        expect(card.body.trim(), isNotEmpty, reason: s.name);
      }
    });

    test('a call-to-action always has somewhere to go', () {
      for (final s in IntroStep.values) {
        final card = introCardFor(s);
        if (card == null) continue;
        // A narration-only card (no button) can still name a destination
        // with no ctaLabel — firstNode does this on purpose (user
        // 2026-09-02: "kein Button open the map"), pointing the settlement
        // screen's own quick-pad hand-off at the same destination a CTA
        // would have used. What must never happen is the other direction:
        // a VISIBLE button with nowhere to send the player.
        if (card.ctaLabel != null) {
          expect(
            card.destination,
            isNotNull,
            reason: '${s.name}: a CTA label needs a destination',
          );
        }
      }
    });
  });

  group('jumpstart', () {
    test('scales time only while active', () {
      expect(jumpstartTimeScale(true), kJumpstartTimeScale);
      expect(jumpstartTimeScale(false), 1.0);
    });

    test('is a speed-up, not a slow-down', () {
      expect(kJumpstartTimeScale, greaterThan(0));
      expect(kJumpstartTimeScale, lessThan(1));
      expect(kJumpstartEnemyStatMult, greaterThan(0));
      expect(kJumpstartEnemyStatMult, lessThan(1));
    });

    test('shortens a gather trip proportionally', () {
      GatherPlan plan({double timeScale = 1.0}) => planGather(
        area: _area,
        spot: _spot,
        members: [_mob()],
        availableStock: 600,
        timeScale: timeScale,
      );
      final full = plan().duration.inSeconds;
      final boosted = plan(timeScale: kJumpstartTimeScale).duration.inSeconds;
      expect(boosted, closeTo(full * kJumpstartTimeScale, 1));
    });

    test('shortens a capture hunt\'s step target proportionally', () {
      // Hunts moved off a wall clock onto real steps (user 2026-10-02) —
      // the jumpstart now shrinks the STEP target the same way it used to
      // shrink the duration, so the tutorial's gold-skip stays cheap.
      final o = kCaptureHuntOptions.first;
      final full = effectiveHuntSteps(o);
      final boosted = effectiveHuntSteps(o, timeScale: kJumpstartTimeScale);
      expect(boosted, closeTo(full * kJumpstartTimeScale, 1));
    });

    test('weakens a wild without touching the genes a catch keeps', () {
      final species = _species();
      // Same seed both sides: only statScale differs, so any gene difference
      // would be the scale leaking where it must not.
      Combatant wild(double scale) => Combatant.fromSpecies(
        species,
        level: 5,
        id: 'w',
        rng: math.Random(42),
        statScale: scale,
      );
      final normal = wild(1.0);
      final eased = wild(kJumpstartEnemyStatMult);

      expect(eased.maxHp, lessThan(normal.maxHp));
      expect(
        eased.stats[CreatureStat.attack]!,
        lessThan(normal.stats[CreatureStat.attack]!),
      );
      // THE invariant: a monster caught during the intro is a full-quality
      // individual — the handicap is battle stats only.
      expect(eased.wildStatBase, normal.wildStatBase);
      expect(eased.wildStatSlope, normal.wildStatSlope);
    });

    test('a stat can never be scaled away to zero', () {
      final species = _species();
      final crushed = Combatant.fromSpecies(
        species,
        level: 1,
        id: 'w',
        rng: math.Random(1),
        statScale: 0.001,
      );
      for (final entry in crushed.stats.entries) {
        expect(entry.value, greaterThanOrEqualTo(1), reason: entry.key.name);
      }
      expect(crushed.maxHp, greaterThanOrEqualTo(1));
    });
  });

  // docs/balancing.md §6: Era I in 5–7 days and 5–8 catches/day are RATES.
  // The jumpstart must stay a temporary multiplier layered ON TOP of the
  // balanced values — the moment it becomes the default, both anchors move.
  group('the balanced path stays the default', () {
    test('gather and capture are unscaled unless a caller opts in', () {
      final unscaled = planGather(
        area: _area,
        spot: _spot,
        members: [_mob()],
        availableStock: 600,
      );
      final explicit = planGather(
        area: _area,
        spot: _spot,
        members: [_mob()],
        availableStock: 600,
        timeScale: 1.0,
      );
      expect(unscaled.duration, explicit.duration);
      final o = kCaptureHuntOptions.first;
      expect(effectiveHuntSteps(o), effectiveHuntSteps(o, timeScale: 1.0));
    });

    test('wild stats are unscaled unless a caller opts in', () {
      final species = _species();
      Combatant wild({double? scale}) => Combatant.fromSpecies(
        species,
        level: 5,
        id: 'w',
        rng: math.Random(7),
        statScale: scale ?? 1.0,
      );
      expect(wild().stats, wild(scale: 1.0).stats);
    });
  });
}
