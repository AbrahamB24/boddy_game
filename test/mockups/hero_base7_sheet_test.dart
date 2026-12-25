import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('hero base sheet', (t) async {
    final out = Platform.environment['MOCKUP_OUT'];
    if (out == null) return;
    t.view.physicalSize = const Size(1280, 320);
    t.view.devicePixelRatio = 1;
    final key = GlobalKey();
    final imgs = <ui.Image>[];
    await t.runAsync(() async {
      for (var i = 1; i <= 4; i++) {
        final bytes = File('docs/mockups/hero_base7/base7_${['e_gesicht_vorn','f_gesicht_34','a_dreiviertel','b_vorn'][i-1]}.png').readAsBytesSync();
        final c = await ui.instantiateImageCodec(bytes);
        imgs.add((await c.getNextFrame()).image);
      }
    });
    await t.pumpWidget(Directionality(
      textDirection: TextDirection.ltr,
      child: RepaintBoundary(
        key: key,
        child: Container(
          color: const Color(0xFFE9DDBF),
          child: Wrap(children: [
            for (final im in imgs)
              SizedBox(width: 320, height: 320, child: RawImage(image: im)),
          ]),
        ),
      ),
    ));
    await t.runAsync(() async {
      final b = key.currentContext!.findRenderObject()! as RenderRepaintBoundary;
      final img = await b.toImage(pixelRatio: 1);
      final d = await img.toByteData(format: ui.ImageByteFormat.png);
      File('$out/hero_base7_face.png').writeAsBytesSync(d!.buffer.asUint8List());
    });
  });
}
