// The tutorial's Trail Boots (user 2026-12-16): one item, 500 steps, handed
// out when the guided hunt ends chapter 4, opened from the bag through the
// pedometer's own path (SettlementController.redeemPack -> addSteps).
import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/onboarding/intro_flow.dart';
import 'package:boddygame/features/settlement/data/item_definitions.dart';
import 'package:boddygame/features/settlement/models/energy_model.dart';
import 'package:boddygame/features/settlement/services/game_engine.dart';

void main() {
  group('Trail Boots (tutorial steps item)', () {
    test('exists in the FALLBACK roster as a 500-steps package', () {
      final def = kFallbackItemDefs[kTutorialStepsItemId];
      expect(def, isNotNull, reason: 'survives the defs merge');
      expect(def!.kind, ItemKind.resourcePack);
      expect(def.resourceId, kStepsResourceId);
      expect(def.magnitude, 500);
      expect(kItemDefs[kTutorialStepsItemId], isNotNull);
    });

    test('is a gift: not bought, not sold, not crafted', () {
      final def = kFallbackItemDefs[kTutorialStepsItemId]!;
      expect(def.buyPrice, 0);
      expect(def.sellPrice, 0);
      expect(def.ingredients, isEmpty);
    });

    test('reads as a package from its id alone', () {
      final p = parsePackId(kTutorialStepsItemId);
      expect(p?.resourceId, kStepsResourceId);
      expect(p?.amount, 500);
    });

    test('the Hunt chapter hands out one and 5 Fish Baits', () {
      expect(kIntroHuntRewardItems, {kTutorialStepsItemId: 1, 'catch_lure': 5});
    });

    test('500 steps fill the Energy pool like 500 walked steps', () {
      final now = DateTime(2026, 12, 16, 12);
      final empty = EnergyModel(
        settlementId: 's',
        energyPct: 0,
        lastUpdatedAt: now,
      );
      final after = GameEngine.addSteps(empty, 500, now);
      expect(after.energyPct, greaterThan(0));
      expect(after.stepsToday, 500);
    });
  });
}
