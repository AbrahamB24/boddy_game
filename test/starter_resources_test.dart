import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/onboarding/intro_flow.dart';
import 'package:boddygame/features/settlement/models/resource_model.dart';
import 'package:boddygame/features/settlement/services/settlement_service.dart';

// Found in the live tutorial QA 2026-11-25: the jumpstart fish was written only
// to the legacy `fish` column, ResourceModel reads the `goods` jsonb, so every
// new account started with 0 fish and could not pay the starter's 20-goods
// Hospital bill — the heal step was a soft lock.
void main() {
  test('a new account really starts with the jumpstart fish and gold', () {
    final row = SettlementService.starterResourceRow('s1')
      ..['last_updated_at'] = DateTime.utc(2026, 11, 25).toIso8601String();
    final res = ResourceModel.fromMap(row);
    expect(res.goods['fish'], kJumpstartGiftFish);
    expect(res.gold, kJumpstartGiftGold);
  });
}
