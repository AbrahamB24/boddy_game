import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/settlement/data/goods_definitions.dart';
import 'package:boddygame/features/settlement/models/energy_model.dart';
import 'package:boddygame/features/settlement/services/game_engine.dart';

// ── Verbrauch und echtes Total (user 2026-08-01) ────────────
// "wenn ich auf eine Ressource klicke, sollen mir auch die negativen Werte/
//  Verbrauch angezeigt werden und am Ende das Total, welches wirklich
//  produziert wird"
//
// The header rate has subtracted what refineries eat since they existed; the
// breakdown sheet listed only the gross. So the sheet's rows did not add up to
// the number printed above them — which is the one property a breakdown has.
//
// This pins the ENGINE half of that: the rate a refinery's input really carries.
// The sheet's rows are derived from exactly these numbers.
void main() {
  // A full pool — 100% rate, so these exact-value assertions hold.
  EnergyModel energy() => EnergyModel(
    settlementId: 's',
    energyPct: 100,
    lastUpdatedAt: DateTime(2026),
  );

  test('a refinery eats its inputs out of the rate', () {
    // 8 Bricks/h cost 8 clay/h and 2 wood/h (0.25 wood each, §16).
    final rates = GameEngine.hourlyRates(energy(), {'frame': 8, 'wood': 30});
    expect(kGoodsDefs['frame']!.refinedFrom, {'clay': 1, 'wood': 0.25});
    expect(rates['frame'], 8);
    expect(rates['wood'], 30 - 2, reason: '30 gross, 2 into the refinery');
    expect(rates['clay'], -8, reason: 'nothing dug, eight burned');
  });

  test('what is not being refined costs nothing', () {
    final rates = GameEngine.hourlyRates(energy(), {'wood': 12});
    expect(rates['wood'], 12);
  });

  test('two refineries on the same input both take their share', () {
    // daub eats frames; frames eat wood. Making both drains wood once and
    // frames once — the chain has to be counted per step, not collapsed.
    final rates = GameEngine.hourlyRates(energy(), {'frame': 4, 'daub': 3});
    expect(rates['wood'], -1, reason: '4 bricks × 0.25 wood');
    expect(rates['frame'], 4 - 3, reason: '4 made, 3 eaten by the mortar');
  });

  test('an empty pool floors production, and with it the burn, together', () {
    final flat = EnergyModel(
      settlementId: 's',
      energyPct: 0,
      lastUpdatedAt: DateTime(2026),
    );
    final rates = GameEngine.hourlyRates(flat, {'frame': 5, 'wood': 30});
    // Whatever the floor dial says, the two must scale TOGETHER: a settlement
    // making fewer planks must burn proportionally less wood for them.
    expect(rates['frame']!, closeTo(-(rates['clay'] ?? 0), 0.001));
  });
}
