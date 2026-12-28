import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/core/tuning/game_tuning.dart';
import 'package:boddygame/features/settlement/data/goods_definitions.dart';
import 'package:boddygame/features/settlement/models/energy_model.dart';
import 'package:boddygame/features/settlement/models/resource_model.dart';
import 'package:boddygame/features/settlement/services/game_engine.dart';

// The era ladder, PYRAMID since 2026-12-24 (docs/aufbau_redesign_phase1_5.md):
// AND ONE building element. The element assembles the era before's element with
// the era before's raw — element(N) = 2 × element(N−1) + 2 × rawForRegion(N−1) —
// and the era's OWN fresh raw is a separate build ingredient (building(N) costs
// element(N) + rawForRegion(N)), folded into the element only next era. Two
// properties still have to hold or the shape is wrong: wood and stone stay
// exactly equal forever, and each newer raw is needed in half the quantity of
// the one before it.
void main() {
  setUp(() => GameTuning.i.set(Dials.energyFullHours, 1e15));
  tearDown(() => GameTuning.i.debugClear());

  ResourceModel res({
    double wood = 0,
    double stone = 0,
    double gold = 0,
    Map<String, double> goods = const {},
  }) => ResourceModel(
    settlementId: 's',
    wood: wood,
    stone: stone,
    gold: gold,
    goods: goods,
    lastUpdatedAt: DateTime.utc(2026, 7, 22),
  );

  // A full pool — 100% rate, so a "one hour" tick banks exactly one hour's
  // worth (neither the floor nor a bonus scales it). The drain is switched off
  // in setUp for the same reason.
  EnergyModel energy(DateTime at) =>
      EnergyModel(settlementId: 's', energyPct: 100, lastUpdatedAt: at);

  GameTickResult tickOneHour(
    ResourceModel start,
    Map<String, double> workshopPower,
  ) {
    final t0 = start.lastUpdatedAt;
    return GameEngine.tick(
      energy(t0),
      start,
      const [],
      t0.add(const Duration(hours: 1)),
      workshopPower: workshopPower,
    );
  }

  group('the era ladder', () {
    test('every era from II on has exactly one element', () {
      for (var order = 2; order <= 8; order++) {
        final e = elementForRegion(order);
        expect(e, isNotNull, reason: 'era $order needs an element');
        expect(e!.refinedFrom, isNotEmpty);
      }
      expect(elementForRegion(1), isNull, reason: 'era I builds from raw wood');
    });

    test('PYRAMID: each element is 1× the one below plus 1× ITS OWN era raw', () {
      for (var order = 3; order <= 8; order++) {
        final element = elementForRegion(order)!;
        final below = elementForRegion(order - 1)!;
        final raw = rawForRegion(order)!;
        expect(element.refinedFrom, {
          below.id: 1.0,
          raw.id: 1.0,
        }, reason: '${element.id} must contain ${below.id} + ${raw.id}');
      }
      // The first rung: era II's raw (clay) plus wood, the era-I base.
      expect(elementForRegion(2)!.refinedFrom, {'clay': 1.0, 'wood': 0.25}); // wood 0.25: docs/balancing.md §16
    });

    test(
      'eras II–VIII each unlock their own fresh raw; era I uses the fields',
      () {
        expect(
          rawForRegion(1),
          isNull,
          reason: 'wood AND stone are ResourceModel fields',
        );
        for (var order = 2; order <= 8; order++) {
          final r = rawForRegion(order);
          expect(r, isNotNull, reason: 'era $order needs a fresh raw');
          expect(
            r!.refinedFrom,
            isEmpty,
            reason: 'a raw is gathered, not made',
          );
        }
        expect(rawForRegion(2)!.id, 'clay');
        expect(rawForRegion(8)!.id, 'aether'); // Silver
      },
    );

    test('the raw demand grows LINEARLY with the era (one unit per rung)', () {
      for (var order = 2; order <= 8; order++) {
        final raw = rawCostOf(elementForRegion(order)!.id);
        // A quarter unit of wood (Brick, docs/balancing.md §16) plus one unit
        // of every era raw up to this era.
        expect(raw['wood'], 0.25);
        expect(
          raw.values.reduce((a, b) => a + b),
          order - 0.75,
          reason: 'era $order element = $order raw units',
        );
      }
      final top = rawCostOf('vault');
      expect(top, {
        'wood': 0.25,
        'clay': 1,
        'lime': 1,
        'ore': 1,
        'coal': 1,
        'sand': 1,
        'crystal': 1,
        'aether': 1,
      });
    });

    test('raws and elements are never billed as supplies', () {
      final bill = goodsCost(40, 8, {
        'fish': 100.0,
        'fur': 100.0,
        'clay': 999.0,
        'frame': 999.0,
      });
      expect(bill.keys, isNot(contains('clay')));
      expect(bill.keys, isNot(contains('frame')));
      for (final g in goodsForRegion(8)) {
        expect(g.kind, GoodsKind.supply);
      }
      expect(
        materialsForRegion(3).map((g) => g.id),
        containsAll(['frame', 'clay']),
      );
      expect(materialsForRegion(1), isEmpty, reason: 'era I has neither');
    });
  });

  group('assembly', () {
    test('a workshop burns its inputs: 3 bricks/h costs 3 clay + 0.75 wood', () {
      final start = res(wood: 100, goods: {'clay': 100});
      final r = tickOneHour(start, {'frame': 3});
      expect(r.resources.goods['frame'], closeTo(3, 1e-9));
      expect(r.resources.wood, closeTo(100 - 0.75, 1e-9));
      expect(r.resources.goods['clay'], closeTo(100 - 3, 1e-9));
    });

    test('it can eat wood gathered in the SAME tick', () {
      final r = tickOneHour(
        res(goods: {'clay': 10}),
        {'wood': 20, 'frame': 3},
      );
      expect(r.resources.goods['frame'], closeTo(3, 1e-9));
      expect(r.resources.wood, closeTo(20 - 0.75, 1e-9));
    });

    test('no input, no output — elements are never made from nothing', () {
      final r = tickOneHour(res(wood: 100), {'frame': 3}); // no clay
      expect(r.resources.goods['frame'] ?? 0, 0);
      expect(r.resources.wood, 100);
    });

    test('the scarcest input throttles it instead of going negative', () {
      final r = tickOneHour(
        res(wood: 100, goods: {'clay': 2}),
        {'frame': 3},
      );
      expect(r.resources.goods['frame'], closeTo(2, 1e-9)); // 2 clay / 1
      expect(r.resources.goods['clay'], closeTo(0, 1e-9));
      expect(r.resources.wood, closeTo(100 - 0.5, 1e-9));
    });

    test('the ladder resolves in era order: daub eats this tick\'s bricks', () {
      final start = res(wood: 100, goods: {'clay': 10, 'lime': 10});
      final r = tickOneHour(start, {'frame': 6, 'daub': 2});
      expect(r.resources.goods['daub'], closeTo(2, 1e-9));
      expect(r.resources.goods['frame'], closeTo(6 - 2, 1e-9));
      expect(r.resources.goods['lime'], closeTo(10 - 2, 1e-9));
    });

    test('the hourly rate shows wood NET of what the workshop eats', () {
      final rates = GameEngine.hourlyRates(energy(DateTime.utc(2026, 7, 22)), {
        'wood': 20,
        'stone': 20,
        'frame': 3,
      });
      expect(rates['frame'], closeTo(3, 1e-9));
      expect(rates['wood'], closeTo(20 - 0.75, 1e-9));
      expect(rates['stone'], closeTo(20, 1e-9));
    });
  });

  // ── What the main screen's header strip is allowed to show ──
  // The strip is exactly seven cells in EVERY era (user 2026-07-29: this era's
  // build resources, this era's luxuries, gold, energy, housing) and it is a
  // single non-scrolling row — so "two build + two luxuries per era" is not a
  // nice property of the data, it is the layout's precondition. Break it and
  // the header silently overflows or reflows.
  group('current-era header set', () {
    test('every era from II on has exactly one element and one raw', () {
      for (var era = 2; era <= 8; era++) {
        final pair = buildGoodsOfRegion(era);
        expect(pair.length, 2, reason: 'era $era build pair');
        expect(pair.where((g) => g.isElement).length, 1, reason: 'era $era');
        expect(
          pair.where((g) => g.kind == GoodsKind.raw).length,
          1,
          reason: 'era $era',
        );
      }
    });

    test('era I builds from wood and stone, so it has no build GOODS', () {
      expect(buildGoodsOfRegion(1), isEmpty);
    });

    test(
      'every era introduces exactly one luxury (2026-09-12, down from two)',
      () {
        for (var era = 1; era <= 8; era++) {
          expect(luxuriesOfRegion(era).length, 1, reason: 'era $era luxuries');
          expect(luxuriesOfRegion(era).every((g) => g.isSupply), isTrue);
        }
      },
    );

    test(
      'the era set is NOT cumulative — that is what goodsForRegion is for',
      () {
        expect(luxuriesOfRegion(3).map((g) => g.id), isNot(contains('fish')));
        expect(goodsForRegion(3).map((g) => g.id), contains('fish'));
      },
    );
  });
}
