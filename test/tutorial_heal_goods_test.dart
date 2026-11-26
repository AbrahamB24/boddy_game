import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/creatures/models/creature_instance.dart';
import 'package:boddygame/features/creatures/models/species_def.dart';
import 'package:boddygame/features/creatures/services/creatures_controller.dart';
import 'package:boddygame/features/creatures/services/healing_cost.dart';
import 'package:boddygame/features/onboarding/intro_flow.dart';
import 'package:boddygame/features/settlement/models/resource_model.dart';
import 'package:boddygame/features/settlement/settlement_controller.dart';

// The tutorial's heal step must always be payable, even on an account whose
// jumpstart fish never arrived (live QA 2026-11-25).
void main() {
  healStepTests();
  final species = SpeciesDef(
    id: 'hg_test',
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

  test('a starter with no goods in stock can still be healed', () async {
    final hurt = CreatureInstance(
      id: 'a',
      userId: 'u',
      speciesId: species.id,
      gender: CreatureGender.male,
      statBase: {for (final s in CreatureStat.values) s: 20},
      statSlope: const {},
      currentHp: 1,
    );
    CreaturesController().creatures = [hurt];
    final ctrl = SettlementController();
    ctrl.resources = ResourceModel(
      settlementId: 's',
      wood: 0,
      stone: 0,
      lastUpdatedAt: DateTime.utc(2026, 11, 25),
    );
    expect(
      canAfford(healCost([hurt], ctrl.resources!.asMap), ctrl.resources!.asMap),
      isFalse,
    );
    await ctrl.ensureTutorialHealGoods();
    final stock = ctrl.resources!.asMap;
    expect(canAfford(healCost([hurt], stock), stock), isTrue);
  });

  test('nothing is granted when the bill is already covered', () async {
    final hurt = CreatureInstance(
      id: 'a',
      userId: 'u',
      speciesId: species.id,
      gender: CreatureGender.male,
      statBase: {for (final s in CreatureStat.values) s: 20},
      statSlope: const {},
      currentHp: 1,
    );
    CreaturesController().creatures = [hurt];
    final ctrl = SettlementController();
    ctrl.resources = ResourceModel(
      settlementId: 's',
      wood: 5,
      stone: 5,
      goods: const {'fish': 500},
      lastUpdatedAt: DateTime.utc(2026, 11, 25),
    );
    await ctrl.ensureTutorialHealGoods();
    expect(ctrl.resources!.goods['fish'], 500);
  });
}

// The heal step now ends when the starter is MENDED, not when treatment merely
// starts — otherwise the gold-skip beat on the Hospital screen never showed.
void healStepTests() {
  final species = SpeciesDef(
    id: 'hs_test',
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

  CreatureInstance hurt() => CreatureInstance(
    id: 'h',
    userId: 'u',
    speciesId: species.id,
    gender: CreatureGender.male,
    statBase: {for (final s in CreatureStat.values) s: 20},
    statSlope: const {},
    currentHp: 1,
  );

  test('the heal step stays on while treatment runs, ends when mended', () async {
    final c = hurt();
    CreaturesController().creatures = [c];
    final ctrl = SettlementController()
      ..introStep = IntroStep.healStarter
      ..resources = ResourceModel(
        settlementId: 's',
        wood: 0,
        stone: 0,
        gold: 50,
        goods: const {'fish': 500},
        lastUpdatedAt: DateTime.utc(2026, 11, 25),
      );
    await CreaturesController().healOne(c);
    expect(c.isHealing, isTrue);
    expect(ctrl.introStep, IntroStep.healStarter);
    await CreaturesController().skipHealWithGold(c);
    await Future<void>.delayed(Duration.zero);
    expect(c.isHealing, isFalse);
    expect(ctrl.introStep, IntroStep.firstCapture);
  });
}
