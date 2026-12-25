import 'dart:io';
import 'dart:ui' as ui;

import 'package:boddygame/features/onboarding/intro_companion.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('wick frames', (t) async {
    final out = Platform.environment['MOCKUP_OUT'];
    if (out == null) return;
    Directory(out).createSync(recursive: true);
    t.view.physicalSize = const Size(640, 340);
    t.view.devicePixelRatio = 2;
    final mood = ValueNotifier(WickMood.calm);
    final hop = ValueNotifier(0);
    final key = GlobalKey();
    await t.pumpWidget(const MaterialApp(home: SizedBox()));
    await t.runAsync(() => precacheImage(
          const AssetImage('assets/images/ui/wizard.png'),
          t.element(find.byType(SizedBox)),
        ));
    await t.pumpWidget(
      MaterialApp(
        debugShowCheckedModeBanner: false,
        home: RepaintBoundary(
          key: key,
          child: Container(
            color: const Color(0xFFE9DDBF),
            alignment: Alignment.center,
            child: ValueListenableBuilder(
              valueListenable: hop,
              builder: (_, h, _) => ValueListenableBuilder(
                valueListenable: mood,
                builder: (_, m, _) =>
                    WickCompanion(mood: m, hopTick: h, size: 200),
              ),
            ),
          ),
        ),
      ),
    );
    // timeline in ms: label per segment (also written to timeline.txt)
    final segs = <(String, int, WickMood, bool)>[
      ('Einblenden + ruhig', 1800, WickMood.calm, false),
      ('Sprechen', 2600, WickMood.talk, false),
      ('Zeigen', 2600, WickMood.point, false),
      ('Hüpfer bei Fortschritt', 1400, WickMood.calm, true),
      ('Jubeln', 2000, WickMood.cheer, false),
    ];
    final lines = <String>[];
    var n = 0;
    for (final s in segs) {
      mood.value = s.$3;
      if (s.$4) hop.value++;
      lines.add('${s.$1}|$n');
      for (var ms = 0; ms < s.$2; ms += 50) {
        await t.pump(const Duration(milliseconds: 50));
        await t.runAsync(() async {
          final b = key.currentContext!.findRenderObject()! as RenderRepaintBoundary;
          final img = await b.toImage(pixelRatio: 1);
          final d = await img.toByteData(format: ui.ImageByteFormat.png);
          File('$out/f${n.toString().padLeft(3, '0')}.png')
              .writeAsBytesSync(d!.buffer.asUint8List());
        });
        n++;
      }
    }
    File('$out/timeline.txt').writeAsStringSync('$n\n${lines.join('\n')}');
  });
}
