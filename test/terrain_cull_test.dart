import 'dart:ui' as ui;

import 'package:boddygame/features/settlement/data/iso_grid.dart'
    show isoCanvasSize;
import 'package:boddygame/features/settlement/services/game_engine.dart';
import 'package:boddygame/features/settlement/widgets/terrain_layer.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';

// The terrain hands the GPU only the props, shadows and water near the camera
// (TerrainLayer.visible, performance round 2026-12-02). This pins that what the
// camera SEES is pixel for pixel the full picture — before and after a pan
// that leaves the area the last picture covered.
final region = GameEngine.buildableRegionCells(const []);

Future<List<int>> _render(
  WidgetTester tester,
  double scale,
  Offset origin,
  Size window,
  ValueNotifier<Rect>? visible, [
  GlobalKey? sharedKey,
]) async {
  final key = sharedKey ?? GlobalKey();
  await tester.pumpWidget(
    Directionality(
      textDirection: TextDirection.ltr,
      child: Align(
        alignment: Alignment.topLeft,
        child: SizedBox.fromSize(
          size: window,
          child: RepaintBoundary(
            key: key,
            child: ClipRect(
              child: OverflowBox(
                alignment: Alignment.topLeft,
                minWidth: 0,
                minHeight: 0,
                maxWidth: double.infinity,
                maxHeight: double.infinity,
                child: Transform(
                  transform: Matrix4.identity()
                    ..scaleByDouble(scale, scale, 1, 1)
                    ..translateByDouble(-origin.dx, -origin.dy, 0, 1),
                  child: SizedBox.fromSize(
                    size: isoCanvasSize,
                    child: TerrainLayer(
                      buildableRegion: region,
                      visible: visible,
                    ),
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    ),
  );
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

Rect _view(double scale, Offset origin, Size window) => Rect.fromLTWH(
  origin.dx,
  origin.dy,
  window.width / scale,
  window.height / scale,
);

void main() {
  setUp(() => TerrainLayer.debugAnimate = false);
  tearDown(() {
    TerrainLayer.debugAnimate = true;
    TerrainLayer.debugCull = true;
  });

  testWidgets('culled terrain shows the same pixels as the full one', (
    tester,
  ) async {
    await tester.binding.setSurfaceSize(const Size(1000, 600));
    await tester.runAsync(() => TerrainLayer.preload(region));
    const window = Size(900, 500);
    for (final (scale, origin) in [
      (1.0, const Offset(4700, 2350)), // close: forest and its shadows
      (0.6, const Offset(1900, 900)), // the west coast: water and beach tiles
      (0.25, const Offset(2000, 1200)),
    ]) {
      TerrainLayer.debugCull = false;
      final full = await _render(tester, scale, origin, window, null);
      TerrainLayer.debugCull = true;
      final visible = ValueNotifier(_view(scale, origin, window));
      final culled = await _render(tester, scale, origin, window, visible);
      expect(full.toSet().length, greaterThan(100), reason: 'real terrain');
      var diff = 0;
      for (var i = 0; i < full.length; i++) {
        if (full[i] != culled[i]) diff++;
      }
      expect(diff, 0, reason: 'scale $scale at $origin');
    }
  });

  testWidgets('the wind asks for ~15 frames a second, not one per vsync', (
    tester,
  ) async {
    TerrainLayer.debugAnimate = true;
    final start = tester.binding.clock.now();
    TerrainLayer.debugNow = () =>
        tester.binding.clock.now().difference(start).inMicroseconds / 1e6;
    addTearDown(() => TerrainLayer.debugNow = null);
    await tester.runAsync(() => TerrainLayer.preload(region));
    await tester.pumpWidget(
      Directionality(
        textDirection: TextDirection.ltr,
        child: SizedBox.fromSize(
          size: isoCanvasSize,
          child: TerrainLayer(buildableRegion: region),
        ),
      ),
    );
    // One second at 60 Hz: count the vsyncs that actually have a frame to
    // draw. The Ticker this used to be scheduled every one of the 60.
    var frames = 0;
    await tester.pump();
    for (var i = 0; i < 60; i++) {
      // Let time pass WITHOUT forcing a frame, then see whether anything
      // asked for one.
      await tester.binding.delayed(const Duration(microseconds: 16667));
      if (tester.binding.hasScheduledFrame) frames++;
      await tester.pump();
    }
    expect(frames, inInclusiveRange(12, 18));
    await tester.pumpWidget(const SizedBox());
  });

  testWidgets('a zoomed-in camera hands the GPU a fraction of the terrain', (
    tester,
  ) async {
    await tester.runAsync(() => TerrainLayer.preload(region));
    final all = TerrainLayer.debugFrameLoad(region, null)!;
    // Measured 2026-12-02: 20 454 props, 13 900 shadows, 296 094 water and
    // 29 502 beach vertices — handed over on EVERY frame before culling.
    // (6 802 since the island map of 2026-12-18: the forest rim is sea now.)
    expect(all.props, greaterThan(5000));
    // A phone at zoom 1 (932 x 430 px) over the forest and the coast.
    final load = TerrainLayer.debugFrameLoad(
      region,
      Rect.fromLTWH(
        isoCanvasSize.width * 0.3,
        isoCanvasSize.height * 0.6,
        932,
        430,
      ),
    )!;
    expect(load.props, lessThan(all.props ~/ 8));
    expect(load.shadows, lessThan(all.shadows ~/ 8));
    expect(load.waterVerts, lessThan(all.waterVerts ~/ 4));
    expect(load.beachVerts, lessThan(all.beachVerts ~/ 4));
    // Fully zoomed out the whole map is in view: nothing may be left out.
    final whole = TerrainLayer.debugFrameLoad(
      region,
      Offset.zero & isoCanvasSize,
    )!;
    expect(whole.props, all.props);
    expect(whole.waterVerts, all.waterVerts);
  });

  testWidgets('a pan out of the covered area repaints before it shows', (
    tester,
  ) async {
    await tester.binding.setSurfaceSize(const Size(1000, 600));
    await tester.runAsync(() => TerrainLayer.preload(region));
    const window = Size(900, 500);
    const scale = 1.0;
    const from = Offset(1200, 2600), to = Offset(4200, 1900);
    final visible = ValueNotifier(_view(scale, from, window));
    final key = GlobalKey();
    await _render(tester, scale, from, window, visible, key);
    // The camera jumps three views away: the old picture holds none of it.
    visible.value = _view(scale, to, window);
    // Same key: the same layer state, so only the miss can repaint it.
    final moved = await _render(tester, scale, to, window, visible, key);
    TerrainLayer.debugCull = false;
    final full = await _render(tester, scale, to, window, null);
    var diff = 0;
    for (var i = 0; i < full.length; i++) {
      if (full[i] != moved[i]) diff++;
    }
    expect(diff, 0);
  });
}
