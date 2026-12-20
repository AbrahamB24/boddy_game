import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/creatures/battle_prep_screen.dart';
import 'package:boddygame/features/creatures/models/combatant.dart';
import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/creatures/models/creature_instance.dart';
import 'package:boddygame/features/creatures/models/species_def.dart';
import 'package:boddygame/features/creatures/services/creatures_controller.dart';
import 'package:boddygame/features/common/widgets/empty_monster_slot.dart';
import 'package:boddygame/features/creatures/widgets/creature_family.dart';
import 'package:boddygame/features/creatures/widgets/picker_stage.dart';
import 'package:boddygame/features/onboarding/intro_flow.dart';
import 'package:boddygame/features/settlement/settlement_controller.dart';

// The tutorial's first fight: the player adds their one starter through the
// team picker. Found in the live QA pass 2026-11-25 — the picker rendered an
// empty column and threw a null-check while the tutorial spotlight was on.
void main() {
  final species = SpeciesDef(
    id: 'tp_test',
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
  tearDown(() => SettlementController().introStep = IntroStep.done);

  testWidgets('tutorial: Add opens the picker and the starter card renders', (
    t,
  ) async {
    t.view.physicalSize = const Size(932, 430);
    t.view.devicePixelRatio = 1;
    addTearDown(t.view.reset);
    SettlementController().introStep = IntroStep.firstNode;
    CreaturesController().creatures = [
      CreatureInstance(
        id: 'a',
        userId: 'u',
        speciesId: species.id,
        gender: CreatureGender.male,
        statBase: {for (final s in CreatureStat.values) s: 20},
        statSlope: const {},
      ),
    ];
    await t.pumpWidget(
      MaterialApp(
        home: BattlePrepScreen(
          title: 'Battle 1',
          enemies: [Combatant.fromSpecies(species, level: 1, id: 'e0')],
          partySize: 1,
          rewards: const [],
        ),
      ),
    );
    await t.pump(const Duration(milliseconds: 500));
    // dismiss the "Before you fight" panel, then open the picker
    await t.tapAt(const Offset(466, 215));
    await t.pump(const Duration(milliseconds: 500));
    // The slot is a bare "+" now (EmptySeat hides the 'Add' caption).
    expect(find.byType(EmptyMonsterSlot), findsOneWidget);
    await t.tap(find.byType(EmptyMonsterSlot));
    await t.pump(const Duration(milliseconds: 400));
    await t.pump(const Duration(milliseconds: 800));
    expect(t.takeException(), isNull);
    expect(find.byType(PickerStage), findsOneWidget);
    expect(find.byType(CreatureCrewCard), findsWidgets);
  });
}
