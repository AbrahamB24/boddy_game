import 'package:flutter/material.dart' show Colors;
import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/core/tuning/game_tuning.dart';
import 'package:boddygame/features/settlement/data/building_definitions.dart';
import 'package:boddygame/features/settlement/data/building_effects.dart';
import 'package:boddygame/features/settlement/models/energy_model.dart';
import 'package:boddygame/features/settlement/models/resource_model.dart';
import 'package:boddygame/features/settlement/services/game_engine.dart';
import 'package:boddygame/features/settlement/services/gold_economy.dart';

// PRODUCTION NEVER STOPS (user 2026-11-28b): "Produktion läuft immer weiter,
// auch wenn kein Monster im Gebäude ist oder alle zugewiesenen Monster K.O.
// sind. Ohne Arbeiter produziert ein Gebäude eine Basisrate …; Monster geben
// darauf einen Bonus." Plus the global cost/time curves and the skip curve of
// the same pass (docs/balancing.md §11).
void main() {
  setUp(() => GameTuning.i.debugClear());
  tearDown(() => GameTuning.i.debugClear());

  BuildingDef producer(String id) => BuildingDef(
    id: id,
    name: id,
    color: Colors.brown,
    gridW: 2,
    gridH: 2,
    workshops: kBuildingEffects[id]!.workshops,
    effects: kBuildingEffects[id]!.effects,
  );

  final t0 = DateTime.utc(2026, 11, 28, 8);
  EnergyModel energyAt(double pct) =>
      EnergyModel(settlementId: 's', energyPct: pct, lastUpdatedAt: t0);
  ResourceModel empty() =>
      ResourceModel(settlementId: 's', wood: 0, stone: 0, lastUpdatedAt: t0);

  group('the idle base', () {
    test('an EMPTY level-1 lumber camp makes 20 points × post mult', () {
      final base = producer('small_wood_camp').idleProductionAt(1);
      expect(base['wood'], closeTo(20 * kWoodStonePostMult, 1e-9));
      // A large camp has two base seats — twice the base.
      expect(
        producer('large_wood_camp').idleProductionAt(1)['wood'],
        closeTo(2 * 20 * kWoodStonePostMult, 1e-9),
      );
    });

    test('it grows +30 % per level, compounding (a curve, not a table)', () {
      final camp = producer('small_quarry');
      final l1 = camp.idleProductionAt(1)['stone']!;
      expect(camp.idleProductionAt(2)['stone'], closeTo(l1 * 1.3, 1e-9));
      expect(camp.idleProductionAt(5)['stone'], closeTo(l1 * 2.8561, 1e-6));
    });

    test('a good is priced in trade value: fish trickles 1/3.5 as many', () {
      final fish = producer('fish_shop').idleProductionAt(1)['fish']!;
      final post = kBuildingEffects['fish_shop']!.workshops.single;
      expect(
        fish,
        closeTo(20 * post.mult * kBasicSellRate / kGoodsSellRate, 1e-9),
      );
    });

    test('service posts have no base — their timers already run unstaffed', () {
      for (final id in [
        'healing_hut',
        'builder_camp',
        'scout_post',
        'storehouse',
        'breeding_hut',
      ]) {
        expect(producer(id).idleProductionAt(1), isEmpty, reason: id);
      }
    });

    test('EVERY producer in the table gets one — new buildings included', () {
      // The point of a formula: an era-II clay pit or a building added next
      // week has a base the day it exists, with no number of its own.
      for (final e in kBuildingEffects.entries) {
        final makesStock = e.value.workshops.any(
          (w) => !w.isCombined && isStockResource(w.resource) &&
              w.resource != 'gold',
        );
        if (!makesStock) continue;
        expect(
          producer(e.key).idleProductionAt(1).values.fold(0.0, (a, b) => a + b),
          greaterThan(0),
          reason: e.key,
        );
      }
    });

    test('dial 0 switches it off', () {
      GameTuning.i.set(Dials.idleBasePoints, 0);
      expect(producer('small_wood_camp').idleProductionAt(3), isEmpty);
    });

    test('passiveProductionAt adds authored stock effects (the Castle)', () {
      final castle = BuildingDef(
        id: 'castle',
        name: 'Castle',
        color: Colors.grey,
        gridW: 4,
        gridH: 4,
        isMainBuilding: true,
        effects: kBuildingEffects['castle']!.effects,
      );
      final p = castle.passiveProductionAt(1, 1);
      expect(p['wood'], 20);
      expect(p['stone'], 20);
      expect(p['gold'], 1);
    });
  });

  group('the tick: base in real time, monsters × energy', () {
    test('an EMPTY pool still produces the base (no energy cliff)', () {
      final r = GameEngine.tick(
        energyAt(0),
        empty(),
        const [],
        t0.add(const Duration(hours: 10)),
        // A posted monster's 8 wood/h — worth nothing at 0 % energy …
        workshopPower: const {'wood': 8},
        // … the buildings' own 24 wood/h run on.
        basePower: const {'wood': 24, 'stone': 20},
      );
      expect(r.resources.wood, closeTo(240, 1e-6));
      expect(r.resources.stone, closeTo(200, 1e-6));
    });

    test('a knocked-out crew (no worker power) leaves the base untouched', () {
      // The presence rule drops a K.O. monster from workshopPower; the base
      // never asked who is posted.
      final staffed = GameEngine.tick(
        energyAt(100),
        empty(),
        const [],
        t0.add(const Duration(hours: 1)),
        workshopPower: const {'wood': 4},
        basePower: const {'wood': 4},
      );
      final knockedOut = GameEngine.tick(
        energyAt(100),
        empty(),
        const [],
        t0.add(const Duration(hours: 1)),
        workshopPower: const {},
        basePower: const {'wood': 4},
      );
      expect(knockedOut.resources.wood, closeTo(4, 1e-9));
      expect(staffed.resources.wood, greaterThan(knockedOut.resources.wood));
    });

    test('offline catch-up = the live ticks: one 20 h tick equals 240 short '
        'ones', () {
      const base = {'wood': 12.0, 'fish': 1.5};
      const work = {'wood': 6.0};
      final once = GameEngine.tick(
        energyAt(100),
        empty(),
        const [],
        t0.add(const Duration(hours: 20)),
        workshopPower: work,
        basePower: base,
      );
      var e = energyAt(100);
      var res = empty();
      for (var i = 1; i <= 240; i++) {
        final r = GameEngine.tick(
          e,
          res,
          const [],
          t0.add(Duration(minutes: 5 * i)),
          workshopPower: work,
          basePower: base,
        );
        e = r.energy;
        res = r.resources;
      }
      expect(res.wood, closeTo(once.resources.wood, 1e-6));
      expect(res.goods['fish'], closeTo(once.resources.goods['fish']!, 1e-6));
      // 20 h of base (240) + the monster over the draining pool's 20 h.
      expect(
        once.resources.wood,
        closeTo(240 + 6 * energyDrain(100, 20).effectiveHours, 1e-6),
      );
    });

    test('the header rate splits the same way', () {
      final rates = GameEngine.hourlyRates(
        energyAt(50),
        const {'wood': 10},
        basePower: const {'wood': 4},
      );
      expect(rates['wood'], closeTo(4 + 10 * 0.5, 1e-9));
    });
  });

  group('the global level curves', () {
    BuildingDef plain({double? cf, double? tf}) => BuildingDef(
      id: 'x',
      name: 'X',
      color: Colors.brown,
      gridW: 2,
      gridH: 2,
      resourceCost: const {'wood': 100},
      constructionHours: 0.1,
      costFactor: cf,
      timeFactor: tf,
    );

    test('a def without its own factor follows the dials', () {
      final d = plain();
      expect(d.costFactor, 1.5);
      expect(d.timeFactor, 2.0);
      expect(d.resourceCostAt(3)['wood'], closeTo(225, 1e-9));
      expect(d.constructionSecondsAt(3), closeTo(360 * 2, 1e-9));
      // …and keeps following them when the author turns the dial.
      GameTuning.i.set(Dials.buildingCostGrowth, 1.8);
      expect(d.resourceCostAt(2)['wood'], closeTo(180, 1e-9));
    });

    test('an authored factor still wins, and only that one is saved', () {
      final own = plain(cf: 1.3);
      expect(own.costFactor, 1.3);
      expect(own.timeFactor, 2.0);
      final meta = own.toDefRow()['metadata'] as Map;
      expect(meta['costFactor'], 1.3);
      expect(meta.containsKey('timeFactor'), isFalse);
      expect(
        (plain().toDefRow()['metadata'] as Map).containsKey('costFactor'),
        isFalse,
      );
    });

    test('cost outgrows the idle base per level, so upgrading is a choice', () {
      expect(kBuildingCostGrowth, greaterThan(1 + kIdleBaseGrowth));
    });
  });

  group('skip price: concave in the time left', () {
    test('the first minute keeps its 2026-09-22 price', () {
      expect(goldToSkip(const Duration(minutes: 1)), 10);
    });

    test('an hour costs 216, a day 2 338 (CoC-like, not 600/h)', () {
      expect(goldToSkip(const Duration(hours: 1)), 216);
      expect(goldToSkip(const Duration(days: 1)), 2338);
    });

    test('splitting a wait never pays: two halves cost more than the whole', () {
      final whole = goldToSkip(const Duration(hours: 4));
      final half = goldToSkip(const Duration(hours: 2));
      expect(2 * half, greaterThan(whole));
    });
  });
}
