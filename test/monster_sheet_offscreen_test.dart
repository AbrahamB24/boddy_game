import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/creatures/widgets/monster_sheet.dart';

// Perf 2026-12-09: inside a scroll view a MonsterSheetPlayer far outside the
// visible area holds its picture (no repaints), and animates again once it is
// scrolled near the view. Outside a scroll view nothing changes.
void main() {
  final set = MonsterSheets.forUrl('creature-images/tidelord_0.png')!.set;
  const itemH = 120.0;
  const viewH = 400.0;

  bool isSheet(RenderObject ro) =>
      ro is RenderCustomPaint &&
      ro.painter.runtimeType.toString() == '_SheetPainter';

  /// Global top of every sheet painted while pumping [frames] frames.
  Future<List<double>> paintedTops(WidgetTester t, int frames) async {
    final tops = <double>[];
    debugOnProfilePaint = (ro) {
      if (isSheet(ro)) {
        tops.add((ro as RenderBox).localToGlobal(Offset.zero).dy);
      }
    };
    for (var i = 0; i < frames; i++) {
      await t.pump(const Duration(milliseconds: 16));
    }
    debugOnProfilePaint = null;
    return tops;
  }

  testWidgets('far-off players in a scroll view hold still, near ones play', (
    t,
  ) async {
    t.view.physicalSize = const Size(400, viewH);
    t.view.devicePixelRatio = 1;
    addTearDown(t.view.reset);
    final controller = ScrollController();
    await t.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: SingleChildScrollView(
            controller: controller,
            child: Column(
              children: [
                for (var i = 0; i < 30; i++)
                  SizedBox(
                    height: itemH,
                    child: MonsterSheetPlayer(set: set, height: itemH),
                  ),
              ],
            ),
          ),
        ),
      ),
    );
    await t.pump(const Duration(milliseconds: 100));

    // Idle at the top: plenty of repaints, all of them within the view plus
    // half a view (the margin) — none of the 20+ cards further down.
    var tops = await paintedTops(t, 300);
    expect(tops, isNotEmpty);
    expect(tops.every((y) => y < viewH * 1.5 + itemH), isTrue);

    // Jump to the end: the last cards play, the first ones hold still.
    controller.jumpTo(controller.position.maxScrollExtent);
    await t.pump();
    tops = await paintedTops(t, 300);
    expect(tops, isNotEmpty);
    expect(tops.every((y) => y > -viewH * 0.5 - itemH), isTrue);

    await t.pumpWidget(const SizedBox());
    await t.pump(const Duration(seconds: 1));
  });

  testWidgets('outside a scroll view every player keeps playing', (t) async {
    t.view.physicalSize = const Size(400, viewH);
    t.view.devicePixelRatio = 1;
    addTearDown(t.view.reset);
    await t.pumpWidget(
      MaterialApp(
        home: Stack(
          children: [
            // Way off screen, but no scroll view: not paused (the battle and
            // the map walkers are never in one).
            Positioned(
              left: 0,
              top: 2000,
              width: 200,
              height: itemH,
              child: MonsterSheetPlayer(set: set, height: itemH),
            ),
          ],
        ),
      ),
    );
    await t.pump(const Duration(milliseconds: 100));
    final tops = await paintedTops(t, 300);
    expect(tops, isNotEmpty);
    await t.pumpWidget(const SizedBox());
    await t.pump(const Duration(seconds: 1));
  });
}
