import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/settlement/data/building_definitions.dart';
import 'package:boddygame/features/settlement/models/placed_building.dart';
import 'package:boddygame/features/settlement/settlement_controller.dart';
import 'package:boddygame/features/settlement/widgets/settlement_map.dart';

// The settlement screen rebuilds the whole map on EVERY controller
// notification (the 10 s production tick among them). Tiles, their keyed
// wrappers and the night lights are cached, so such a rebuild must not touch
// the buildings at all (perf 2026-12-10: was ~820 element rebuilds with 100
// houses + 300 roads, now ~17).
void main() {
  PlacedBuilding placed(String id, String type, int x, int y) => PlacedBuilding(
    id: id,
    settlementId: 's',
    buildingTypeId: type,
    gridX: x,
    gridY: y,
    level: 1,
    constructionSecondsRequired: 0,
    constructionSecondsBuilt: 0,
    isComplete: true,
    placedAt: DateTime.utc(2026),
  );

  testWidgets('a parent rebuild does not rebuild the town', (t) async {
    t.view.physicalSize = const Size(932, 430);
    t.view.devicePixelRatio = 1;
    addTearDown(t.view.reset);
    final ctrl = SettlementController();
    final list = <PlacedBuilding>[];
    var n = 0;
    for (var row = 0; row < 10; row++) {
      final y = kInitialPlotY + row * 4;
      for (var col = 0; col < 10; col++) {
        list.add(placed('h${n++}', 'small_house', kInitialPlotX + col * 3, y));
      }
      for (var x = kInitialPlotX; x < kInitialPlotX + 30; x++) {
        list.add(placed('r${n++}', 'road', x, y + 2));
      }
    }
    ctrl.buildings = list;
    addTearDown(() => ctrl.buildings = []);
    late StateSetter outer;
    await t.pumpWidget(
      MaterialApp(
        home: StatefulBuilder(
          builder: (context, setState) {
            outer = setState;
            return SettlementMap(ctrl: ctrl);
          },
        ),
      ),
    );
    for (var i = 0; i < 10; i++) {
      await t.pump(const Duration(milliseconds: 100));
    }

    var rebuilds = 0;
    debugOnRebuildDirtyWidget = (e, _) => rebuilds++;
    addTearDown(() => debugOnRebuildDirtyWidget = null);
    // The ambient clock alone (smoke, lights) — the baseline.
    for (var k = 0; k < 5; k++) {
      await t.pump(const Duration(milliseconds: 16));
    }
    final ambient = rebuilds;
    rebuilds = 0;
    for (var k = 0; k < 5; k++) {
      outer(() {});
      await t.pump(const Duration(milliseconds: 16));
    }
    final withParent = rebuilds;
    debugOnRebuildDirtyWidget = null;
    // 400 placed parts: anything near one rebuild per part means the caches
    // are bypassed again.
    expect((withParent - ambient) / 5, lessThan(60));

    await t.pumpWidget(const SizedBox());
    await t.pump(const Duration(seconds: 2));
  });
}
