import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';

const _names = [
  '1 aktuell (Phoenix)', '2 gross rund', '3 hoch oval', '4 Cartoon-Augapfel', '5 Punktaugen',
  '6 muede', '7 entschlossen', '8 Amber-Iris', '9 froehlich', '10 grosses Ei',
];

void main() {
  testWidgets('hero face sheet', (t) async {
    final out = Platform.environment['MOCKUP_OUT'];
    if (out == null) return;
    t.view.physicalSize = const Size(2000, 860);
    t.view.devicePixelRatio = 1;
    final key = GlobalKey();
    final imgs = <ui.Image>[];
    await t.runAsync(() async {
      for (var i = 1; i <= 10; i++) {
        final n = i.toString().padLeft(2, '0');
        final c = await ui.instantiateImageCodec(File('docs/mockups/hero_face/face_$n.png').readAsBytesSync());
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
            for (var i = 0; i < 10; i++)
              SizedBox(
                width: 400, height: 420, // ok
                child: Column(children: [
                  SizedBox(width: 400, height: 360, child: RawImage(image: imgs[i])),
                  Text(_names[i], style: const TextStyle(fontSize: 22, color: Color(0xFF3A2A18), decoration: TextDecoration.none)),
                ]),
              ),
          ]),
        ),
      ),
    ));
    await t.runAsync(() async {
      final b = key.currentContext!.findRenderObject()! as RenderRepaintBoundary;
      final img = await b.toImage(pixelRatio: 1);
      final d = await img.toByteData(format: ui.ImageByteFormat.png);
      File('$out/hero_face_sheet.png').writeAsBytesSync(d!.buffer.asUint8List());
    });
  });
}
