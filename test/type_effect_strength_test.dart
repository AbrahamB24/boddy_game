// Typ-Effekt-Stärke (balance-systems 2026-12-09, docs/balancing.md §4f):
// the dial scales the type table's deviation from ×1.0; default 1.0 leaves
// the drawn table untouched.
import 'package:flutter_test/flutter_test.dart';
import 'package:boddygame/core/tuning/game_tuning.dart';
import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/creatures/services/combat_monte_carlo.dart';

void main() {
  tearDown(GameTuning.i.debugClear);

  // standardCombatant is a fire creature.
  final fireTarget = standardCombatant(level: 5);

  test('default 1.0 = drawn table (water→fire ×1.5, plant→fire ×0.5)', () {
    expect(GameTuning.i.raw(Dials.typeEffectStrength), 1.0);
    expect(fireTarget.incomingTypeMult(CreatureElement.water), 1.5);
    expect(fireTarget.incomingTypeMult(CreatureElement.plant), 0.5);
    expect(fireTarget.incomingTypeMult(CreatureElement.neutral), 1.0);
  });

  test('0.5 halves the deviation, 0 makes types irrelevant', () {
    GameTuning.i.set(Dials.typeEffectStrength, 0.5);
    expect(fireTarget.incomingTypeMult(CreatureElement.water), 1.25);
    expect(fireTarget.incomingTypeMult(CreatureElement.plant), 0.75);
    GameTuning.i.set(Dials.typeEffectStrength, 0);
    expect(fireTarget.incomingTypeMult(CreatureElement.water), 1.0);
    expect(fireTarget.incomingTypeMult(CreatureElement.plant), 1.0);
  });
}
