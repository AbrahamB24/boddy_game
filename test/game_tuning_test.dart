import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/core/tuning/game_tuning.dart';
import 'package:boddygame/features/creatures/models/combatant.dart';
import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/creatures/models/expedition.dart';
import 'package:boddygame/features/creatures/services/capture_math.dart';
import 'package:boddygame/features/creatures/services/combat_engine.dart';
import 'package:boddygame/features/creatures/services/gather_math.dart';
import 'package:boddygame/features/creatures/services/overworld_path.dart';
import 'package:boddygame/features/settlement/data/building_definitions.dart';
import 'package:boddygame/features/settlement/services/trade_center.dart';

// Every gameplay constant became a DIAL on 2026-07-29. That conversion is the
// kind that breaks silently — a getter reading the wrong id still compiles, and
// the game just plays differently. So the contract is pinned twice over:
//
//   1. the DEFAULTS still produce exactly the numbers the code shipped, and
//   2. turning a dial actually moves the game value it claims to.
//
// A dial that fails (1) changed the balance by accident. One that fails (2) is
// wired to nothing and would look editable while doing nothing at all.
void main() {
  setUp(() => GameTuning.i.debugClear());
  tearDown(() => GameTuning.i.debugClear());

  group('the registry itself', () {
    test('every id is unique', () {
      final ids = kDials.map((d) => d.id).toList();
      expect(ids.toSet().length, ids.length);
    });

    test('every dial is renderable — label, help and a group', () {
      for (final d in kDials) {
        expect(d.label.trim(), isNotEmpty, reason: d.id);
        expect(d.help.trim(), isNotEmpty, reason: d.id);
        expect(d.section.trim(), isNotEmpty, reason: d.id);
      }
    });

    test('every group has dials — no empty menu', () {
      for (final g in TuningGroup.values) {
        expect(kDials.where((d) => d.group == g), isNotEmpty, reason: g.name);
      }
    });

    test('an untouched dial reports itself as untouched', () {
      expect(GameTuning.i.isOverridden(Dials.energyFullSteps), isFalse);
      GameTuning.i.set(Dials.energyFullSteps, 8000);
      expect(GameTuning.i.isOverridden(Dials.energyFullSteps), isTrue);
      GameTuning.i.reset(Dials.energyFullSteps);
      expect(GameTuning.i.isOverridden(Dials.energyFullSteps), isFalse);
      expect(kEnergyFullSteps, 5000);
    });

    test('the field conversions round-trip', () {
      for (final d in kDials) {
        expect(
          d.fromField(d.toField(d.def)),
          closeTo(d.def, 1e-9),
          reason: d.id,
        );
      }
    });

    test('a stored value for a dial nobody declares is ignored', () {
      // Guards the rename hazard: a dropped dial must not resurrect as a
      // number no getter reads.
      expect(GameTuning.i.raw('nonexistentDial'), 0);
    });
  });

  group('the defaults are exactly what the code used to hardcode', () {
    test('settlement', () {
      expect(kBaseExpeditionSlots, 0);
      expect(kBaseCaravanSlots, 0);
      // 1 → 2 (2026-12-16, docs/balancing.md §13): several builds in parallel.
      expect(kBaseBuildSlots, 2);
      // 0 → 1 in the build-curve pass (2026-11-28b, docs/balancing.md §11):
      // one pre-paid build in line keeps the site busy between check-ins.
      expect(kBaseQueueSlots, 1);
      // The global level curves: ×1.5/×2.0 (2026-11-28b) → ×1.35/×1.8
      // (2026-12-16, §13, era-I cap level 10).
      expect(kBuildingCostGrowth, 1.35);
      expect(kBuildingTimeGrowth, 1.8);
      expect(kIdleBasePoints, 20);
      expect(kIdleBaseGrowth, closeTo(0.3, 1e-9));
      // The +50 %/level curve: L1 ×1, L2 ×1.5, L5 ×3.
      expect(buildingYieldFactor(1), 1.0);
      expect(buildingYieldFactor(2), 1.5);
      expect(buildingYieldFactor(5), 3.0);
      // Raised 2026-09-28 (a lone stat-114 monster was already −66 % breeding
      // / on its way there in construction): see the dials' own comments.
      expect(kBuildPointsForHalfTime, 300); // Stat-Hebel 2026-12-24 (was 17500)
      expect(buildTimeCut(300), closeTo(0.5, 1e-9));
      expect(kBreedingK, 250); // Stat-Hebel 2026-12-24 (was 35000)
      expect(breedingTimeCut(250), closeTo(0.5, 1e-9));
      expect(kEnergyFullSteps, 5000);
      expect(kEnergyFloorMultiplier, closeTo(0.0, 1e-9));
      expect(kEnergyBoostPerThousandSteps, closeTo(0.05, 1e-9));
      expect(kEnergyMaxBoost, closeTo(0.25, 1e-9));
      expect(kMaxTradeDiscount, 0.6);
      expect(kGoodsBuyMarkup, 2.5);
      expect(kBarterFee, 0.25);
    });

    test('campaign', () {
      expect(kBattlesBeforeBoss, 18);
      expect(kFallbackBattlesPerRegion, 19);
      expect(kBossLevelBonus, 3);
      expect(kMaxPartySize, 6);
      // The old ladder was [6, 15, era2Start, +6, +12] with era2Start = 20.
      expect(partySizeThresholds(), [6, 15, 19, 26, 32]);
      expect(partySizeForBattle(1), 1);
      expect(partySizeForBattle(6), 1);
      expect(partySizeForBattle(7), 2);
      expect(partySizeForBattle(16), 3);

      expect(kTravelSeconds, 300);
      expect(kMaxTripSeconds, 24 * 3600);
    });

    test('monster', () {
      expect(kMaxEras, 8);
      expect(kLevelsPerEra, 10);
      expect(kCreatureMaxLevel, 80);
      expect(kActionPointsByStage, [4, 6, 8]);
      // 2/3/4, not 3/4/5 (user 2026-09-07: "Stufe 1 regeneriert 2 AP, Stufe
      // 2 3AP, und Stufe 3 regeneriert 4AP").
      expect(kApRegenByStage, [2, 3, 4]);
      expect(kBaseActionPoints, 4);
      expect(kMaxActionPoints, 8);
      // 2, not 3 (user 2026-09-08: "attack soll nur 2 AP kosten") — pinned
      // explicitly now, no longer auto-derived from power.
      expect(kBasicAttackApCost, 2);
      expect(kSwitchApCost, 2);
      // 1, not 2 (user 2026-09-08: "damit es einige [Buffs] mit nur 1 AP
      // gibt") — a floor, so only a weak/short buff actually reaches it.
      expect(kBuffApCost, 1);
      expect(kStartApFirst, 2);
      expect(kStartApSecond, 3);
      expect(CombatEngine.kFieldSlots, 3);
      expect(CombatEngine.kBaseAccuracy, 0.92);
      // 0 = off by default now (user 2026-08-29: "es soll keine Grenze
      // geben") — was 0.5.
      expect(CombatEngine.kMaxHitHpFraction, 0.0);
      expect(kWildStatMult, 0.95);
      expect(kBaseSigmaPct, 0.08);
      expect(kSlopeSigmaPct, 0.06);
      expect(kSigmaClampFactor, 2.0);
      expect(kBreedingFavoredChance, 0.60);
      expect(kCaptureWildStatMult, 0.75);
      expect(kQteRoundSpeedup, 0.80);
      expect(kQteWindowCenter, 0.35);
      expect(kQteWindowCatchK, 100);
      expect(kQteMaxWidthBonus, 1.2);
    });
  });

  group('turning a dial actually moves the game', () {
    test('the level curve', () {
      GameTuning.i.set(Dials.buildingLevelGrowth, 0.1);
      expect(buildingYieldFactor(3), closeTo(1.2, 1e-9));
    });

    test('base expedition slots', () {
      GameTuning.i.set(Dials.baseExpeditionSlots, 3);
      expect(kBaseExpeditionSlots, 3);
    });

    test('the energy budget stays internally consistent', () {
      GameTuning.i.set(Dials.energyFullSteps, 10000);
      GameTuning.i.set(Dials.energyFloorMultiplier, 0.5);
      GameTuning.i.set(Dials.energyBoostPerThousandSteps, 0.1);
      GameTuning.i.set(Dials.energyMaxBoost, 0.5);
      GameTuning.i.set(Dials.energyFullHours, 10);
      expect(kEnergyFullSteps, 10000);
      expect(kEnergyFloorMultiplier, closeTo(0.5, 1e-9));
      expect(kEnergyFullHours, 10);
      // Half of the (doubled) step target is half of the pool.
      expect(energyAfterSteps(0, 5000), closeTo(50, 1e-9));
      // 1000 steps past 100 % buy the full +10 %, up to the +50 % ceiling.
      expect(energyAfterSteps(100, 1000), closeTo(110, 1e-9));
      expect(energyAfterSteps(0, 30000), closeTo(150, 1e-9));
      // 100 % lasts the dial's 10 h, so 150 % lasts 15.
      expect(energyDrain(150, 15).endPercent, closeTo(0, 1e-9));
      // An empty pool still runs at the floor.
      expect(energyMultiplierForPercent(0), closeTo(0.5, 1e-9));
    });

    test('the party ladder — and out-of-order entries still rise', () {
      GameTuning.i.set(Dials.partyStep2, 30);
      GameTuning.i.set(Dials.partyStep3, 2);
      expect(partySizeThresholds().first, 2);
      expect(partySizeForBattle(3), 2);
      // The cap still wins over the ladder.
      GameTuning.i.set(Dials.maxPartySize, 2);
      expect(partySizeForBattle(999), 2);
    });

    test('the boss bonus', () {
      GameTuning.i.set(Dials.bossLevelBonus, 10);
      final boss = kFallbackBattlesPerRegion;
      expect(
        enemyLevelForBattle(boss) - enemyLevelForBattle(boss - 1),
        greaterThanOrEqualTo(10),
      );
    });

    test('the AP table', () {
      GameTuning.i.set(Dials.apCapacity3, 12);
      expect(kActionPointsByStage, [4, 6, 12]);
      expect(kMaxActionPoints, 12);
      expect(maxActionPointsForStage(2), 12);
    });

    test('the level cap', () {
      GameTuning.i.set(Dials.maxEras, 3);
      GameTuning.i.set(Dials.levelsPerEra, 5);
      expect(kCreatureMaxLevel, 15);
      expect(creatureLevelCap(99), 15);
    });

    test('the trade spread', () {
      GameTuning.i.set(Dials.goodsBuyMarkup, 4);
      expect(goodsBuyMarkup(0), closeTo(4, 1e-9));
    });
  });
}
