import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/creatures/models/breeding_job.dart';
import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/creatures/models/species_def.dart';
import 'package:boddygame/features/creatures/widgets/egg_trading_card.dart';

import 'mockups/shot.dart';

// The Bag's egg tile as a trading card (user 2026-12-06): it must lay out in a
// grid cell without overflow, for every type/rarity, and show the species name
// and the gene power. Set MOCKUP_OUT to also write a screenshot.
void main() {
  const types = CreatureElement.values;
  const rarities = [
    CreatureRarity.common,
    CreatureRarity.uncommon,
    CreatureRarity.rare,
    CreatureRarity.epic,
    CreatureRarity.legendary,
  ];
  final defs = <SpeciesDef>[
    for (var i = 0; i < 8; i++)
      SpeciesDef(
        id: 'egg_card_$i',
        name: 'Egg ${types[i % types.length].name}',
        element: types[i % types.length],
        rarity: rarities[i % rarities.length],
        stats: {
          for (final s in CreatureStat.values)
            s: const StatCurve(stageBase: [20, 24, 28], growth: 1),
        },
        stages: const [SpeciesStage(name: 'Kit')],
      ),
  ];
  setUp(() {
    for (final d in defs) {
      kSpeciesDefs[d.id] = d;
    }
  });
  tearDown(() {
    for (final d in defs) {
      kSpeciesDefs.remove(d.id);
    }
  });

  BreedingJob egg(SpeciesDef d, double base) => BreedingJob(
    id: d.id,
    userId: 'u',
    parentAId: 'a',
    parentBId: 'b',
    speciesId: d.id,
    startedAt: DateTime(2026),
    readyAt: DateTime(2026),
    status: BreedingStatus.egg,
    childBase: {for (final s in CreatureStat.values) s: base},
  );

  Widget grid() => Scaffold(
    backgroundColor: const Color(0xFF532E23),
    body: Padding(
      padding: const EdgeInsets.all(14),
      child: GridView.builder(
        gridDelegate: const SliverGridDelegateWithMaxCrossAxisExtent(
          maxCrossAxisExtent: 120,
          mainAxisSpacing: 12,
          crossAxisSpacing: 12,
          childAspectRatio: 0.60,
        ),
        itemCount: defs.length,
        itemBuilder: (_, i) => EggTradingCard(
          job: egg(defs[i], 10.0 + i * 3),
          quality: (10.0 + i * 3) / 31,
          selected: i == 0,
        ),
      ),
    ),
  );

  testWidgets('shot', (t) async {
    await shoot(t, 'egg_trading_cards', grid());
  });

  testWidgets('lays out in a grid cell with every type and rarity', (t) async {
    t.view.physicalSize = const Size(932, 430) * 2;
    t.view.devicePixelRatio = 2;
    addTearDown(t.view.reset);
    await t.pumpWidget(MaterialApp(home: grid()));
    await t.pump();
    expect(t.takeException(), isNull);
    expect(find.byType(EggTradingCard), findsWidgets);
  });
}
