import 'package:flutter_test/flutter_test.dart';
import 'package:boddygame/features/settlement/data/building_definitions.dart';

// user 2026-11-30: "der per-stat-Wert muss mit dem Levelaufstieg bei jedem
// Produktions- und Storagegebäude wachsen, damit sich ein Upgrade lohnt".
void main() {
  test('every stat-driven post grows with the building level', () {
    final bad = <String>[];
    for (final def in kFallbackBuildingDefs.values) {
      if (def.maxLevelPerEra.isEmpty && !def.workshops.any((w) => true)) {
        continue;
      }
      for (final w in def.workshops) {
        if (w.resource == WorkshopRole.kTraining) continue;
        final l1 = w.levelScale(1), l2 = w.levelScale(2), l5 = w.levelScale(5);
        if (!(l2 > l1 && l5 > l2)) {
          bad.add('${def.id}/${w.resource}: ×${l1.toStringAsFixed(2)} '
              '${l2.toStringAsFixed(2)} ${l5.toStringAsFixed(2)}');
        }
      }
    }
    expect(bad, isEmpty, reason: bad.join('\n'));
  });
}
