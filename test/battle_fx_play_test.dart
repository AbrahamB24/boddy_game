import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/creatures/battle_screen.dart';
import 'package:boddygame/features/creatures/models/combatant.dart';
import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/creatures/models/creature_instance.dart';
import 'package:boddygame/features/creatures/models/species_def.dart';
import 'package:boddygame/features/creatures/services/creatures_controller.dart';

// Plays a real fight through the screen so every battle FX path (lunge, impact
// burst, held HP, ghost bar, flights, K.O. dust, swap-in light) runs for real.
void main() {
  final species = SpeciesDef(
    id: 'fx_test',
    name: 'Testling',
    element: CreatureElement.fire,
    rarity: CreatureRarity.common,
    stats: {
      for (final s in CreatureStat.values)
        s: const StatCurve(stageBase: [20, 24, 28], growth: 1),
    },
    stages: const [SpeciesStage(name: 'Kit')],
  );
  setUpAll(() => kSpeciesDefs[species.id] = species);

  CreatureInstance mine(String id) => CreatureInstance(
    id: id,
    userId: 'u',
    speciesId: species.id,
    nickname: 'Mine $id',
    gender: CreatureGender.male,
    statBase: {for (final s in CreatureStat.values) s: 20},
    statSlope: const {},
  );

  testWidgets('a whole fight plays without a single exception', (t) async {
    t.view.physicalSize = const Size(932, 430);
    t.view.devicePixelRatio = 1;
    addTearDown(t.view.reset);
    final party = [for (var i = 0; i < 3; i++) mine('m$i')];
    CreaturesController().creatures = party;
    await t.pumpWidget(
      MaterialApp(
        home: BattleScreen(
          team: party,
          enemies: [
            Combatant.fromSpecies(species, level: 3, id: 'e0'),
            Combatant.fromSpecies(species, level: 3, id: 'e1'),
          ],
        ),
      ),
    );
    for (var i = 0; i < 40; i++) {
      await t.pump(const Duration(milliseconds: 100));
    }
    for (var round = 0; round < 14; round++) {
      if (find.text('Attack').evaluate().isNotEmpty) {
        await t.tap(find.text('Attack'), warnIfMissed: false);
      }
      for (var i = 0; i < 40; i++) {
        await t.pump(const Duration(milliseconds: 100));
      }
      if (find.text('End turn').evaluate().isNotEmpty && round.isOdd) {
        await t.tap(find.text('End turn'), warnIfMissed: false);
        for (var i = 0; i < 30; i++) {
          await t.pump(const Duration(milliseconds: 100));
        }
      }
    }
    expect(t.takeException(), isNull);
    await t.pumpWidget(const SizedBox());
    await t.pump(const Duration(seconds: 6));
  });
}
