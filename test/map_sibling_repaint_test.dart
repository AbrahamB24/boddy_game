import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/settlement/data/building_definitions.dart';
import 'package:boddygame/features/settlement/models/placed_building.dart';
import 'package:boddygame/features/settlement/settlement_controller.dart';
import 'package:boddygame/features/settlement/widgets/settlement_map.dart';

// Performance round 8 (2026-12-10): the map's animations (ambient clock,
// walkers, badges) sit under the map's LayoutBuilder. Any ticking element
// there re-runs that LayoutBuilder's layout, and the layout marked needsPaint
// up to the next RepaintBoundary — the settlement PAGE: the header bars, the
// quick pad and every other HUD piece repainted every frame (391 render
// objects per idle frame on the web). The map now has its own boundary, so a
// sibling of the map is never repainted by the map's animations.
class _CountingPainter extends CustomPainter {
  int paints = 0;
  @override
  void paint(Canvas canvas, Size size) => paints++;
  @override
  bool shouldRepaint(_CountingPainter old) => false;
}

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

  testWidgets('the map animating does not repaint the HUD beside it', (
    t,
  ) async {
    t.view.physicalSize = const Size(932, 430);
    t.view.devicePixelRatio = 1;
    addTearDown(t.view.reset);
    final ctrl = SettlementController();
    final list = <PlacedBuilding>[];
    var n = 0;
    for (var row = 0; row < 4; row++) {
      final y = kInitialPlotY + row * 4;
      for (var col = 0; col < 6; col++) {
        list.add(placed('h${n++}', 'small_house', kInitialPlotX + col * 3, y));
      }
      for (var x = kInitialPlotX; x < kInitialPlotX + 18; x++) {
        list.add(placed('r${n++}', 'road', x, y + 2));
      }
    }
    ctrl.buildings = list;
    addTearDown(() => ctrl.buildings = []);
    final hud = _CountingPainter();
    await t.pumpWidget(
      MaterialApp(
        home: Stack(
          children: [
            Positioned.fill(child: SettlementMap(ctrl: ctrl)),
            // A HUD piece in the same page layer as the map (no boundary of
            // its own), like the header bars.
            Positioned(
              left: 0,
              top: 0,
              width: 100,
              height: 40,
              child: CustomPaint(painter: hud),
            ),
          ],
        ),
      ),
    );
    for (var i = 0; i < 20; i++) {
      await t.pump(const Duration(milliseconds: 100));
    }
    hud.paints = 0;
    // Three seconds of idle map: smoke, lights, water, walkers.
    for (var i = 0; i < 180; i++) {
      await t.pump(const Duration(milliseconds: 16));
    }
    expect(hud.paints, 0);

    await t.pumpWidget(const SizedBox());
    await t.pump(const Duration(seconds: 2));
  });
}
