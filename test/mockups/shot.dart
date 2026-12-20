import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';

/// Renders [page] at 932×430 and writes it to $MOCKUP_OUT/[name].png.
Future<void> shoot(WidgetTester t, String name, Widget page) async {
  final out = Platform.environment['MOCKUP_OUT'];
  if (out == null) return;
  t.view.physicalSize = const Size(932, 430) * 2;
  t.view.devicePixelRatio = 2;
  final key = GlobalKey();
  await t.pumpWidget(
    MaterialApp(
      debugShowCheckedModeBanner: false,
      theme: ThemeData(fontFamily: 'Jersey15'),
      home: RepaintBoundary(key: key, child: page),
    ),
  );
  for (var i = 0; i < 10; i++) {
    await t.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 60)));
    await t.pump(const Duration(milliseconds: 50));
  }
  final ex = t.takeException();
  if (ex != null) print('PROBLEM $name: ${ex.toString().split(String.fromCharCode(10)).first}');
  await t.runAsync(() async {
    final b = key.currentContext!.findRenderObject()! as RenderRepaintBoundary;
    final img = await b.toImage(pixelRatio: 1);
    final data = await img.toByteData(format: ui.ImageByteFormat.png);
    File('$out/$name.png').writeAsBytesSync(data!.buffer.asUint8List());
  });
}
