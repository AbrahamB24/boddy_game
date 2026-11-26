import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/core/ui/pressable.dart';
import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/creatures/models/creature_instance.dart';
import 'package:boddygame/features/creatures/models/species_def.dart';
import 'package:boddygame/features/creatures/widgets/creature_card.dart';
import 'package:boddygame/features/onboarding/starter_welcome_dialog.dart';

// The "you got your first monster" beat (pro pass 2026-11-25).
void main() {
  final species = SpeciesDef(
    id: 'sw_test',
    name: 'Testling',
    element: CreatureElement.water,
    rarity: CreatureRarity.common,
    stats: {
      for (final s in CreatureStat.values)
        s: const StatCurve(stageBase: [20, 24, 28], growth: 1),
    },
    stages: const [SpeciesStage(name: 'Kit')],
  );
  setUpAll(() => kSpeciesDefs[species.id] = species);

  testWidgets('shows the new monster, fits a phone-height landscape, closes', (
    t,
  ) async {
    t.view.physicalSize = const Size(640, 320);
    t.view.devicePixelRatio = 1;
    addTearDown(t.view.reset);
    var done = false;
    final monster = CreatureInstance(
      id: 'a',
      userId: 'u',
      speciesId: species.id,
      gender: CreatureGender.male,
      statBase: {for (final s in CreatureStat.values) s: 20},
      statSlope: const {},
    );
    await t.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: StarterWelcomeCard(monster: monster, onContinue: () => done = true),
        ),
      ),
    );
    await t.pump(const Duration(milliseconds: 700));
    expect(t.takeException(), isNull);
    expect(find.byType(CreatureCard), findsOneWidget);
    await t.tap(find.byType(Pressable).last);
    await t.pump(Pressable.duration + const Duration(milliseconds: 20));
    expect(done, isTrue);
  });
}
