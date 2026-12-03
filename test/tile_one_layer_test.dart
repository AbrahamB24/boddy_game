import 'dart:ui' as ui;

import 'package:boddygame/features/settlement/data/building_definitions.dart'
    show kChimneyAnchor;
import 'package:boddygame/features/settlement/data/building_model.dart'
    show animFor;
import 'package:boddygame/features/settlement/widgets/animated_building_art.dart';
import 'package:boddygame/features/settlement/widgets/building_life.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';

// On the map a building's art, smoke and lamplight share ONE layer
// (performance round 2, 2026-12-03) instead of a layer each. A layer changes
// what is composited, never what is drawn: this pins that the merged tile is
// pixel for pixel the old one.
void main() {
  tearDown(() => AmbientClock.debugSeconds = null);

  testWidgets('one layer per tile draws the same pixels as three', (
    tester,
  ) async {
    const id = 'small_house';
    final spec = animFor(id, 2, 2);
    expect(spec, isNotNull, reason: 'the house has moving parts');
    final chimney = kChimneyAnchor[id];
    const width = 180.0;

    Widget tile({required bool isolated, Key? key}) => Directionality(
      textDirection: TextDirection.ltr,
      child: Align(
        alignment: Alignment.topLeft,
        child: RepaintBoundary(
          key: key,
          child: SizedBox(
            width: width,
            height: width * 1.4,
            child: Stack(
              clipBehavior: Clip.none,
              children: [
                Positioned(
                  left: 0,
                  bottom: 0,
                  width: width,
                  child: AnimatedBuildingArt(
                    defId: id,
                    spec: spec!,
                    width: width,
                    phaseSeed: 42,
                    isolated: isolated,
                  ),
                ),
                Positioned.fill(
                  child: BuildingLife(
                    chimney: chimney,
                    phaseSeed: 42,
                    isolated: isolated,
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );

    Future<List<int>> render(bool isolated) async {
      final key = GlobalKey();
      await tester.pumpWidget(tile(isolated: isolated, key: key));
      // Let the base picture and the atlas decode.
      await tester.runAsync(() async {
        for (var i = 0; i < 40; i++) {
          await Future<void>.delayed(const Duration(milliseconds: 50));
        }
      });
      await tester.pump();
      late List<int> px;
      await tester.runAsync(() async {
        final boundary =
            key.currentContext!.findRenderObject()! as RenderRepaintBoundary;
        final image = await boundary.toImage();
        final raw = await image.toByteData(format: ui.ImageByteFormat.rawRgba);
        px = raw!.buffer.asUint8List().toList();
      });
      return px;
    }

    // Frozen in mid-sway, with smoke in the air.
    AmbientClock.debugSeconds = 3.7;
    final three = await render(true);
    final one = await render(false);
    expect(three.toSet().length, greaterThan(50), reason: 'art was drawn');
    var diff = 0;
    for (var i = 0; i < three.length; i++) {
      if (three[i] != one[i]) diff++;
    }
    expect(diff, 0);
    await tester.pumpWidget(const SizedBox());
  });
}
