import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/dev/fx_lab_screen.dart';

// The Animation Lab must open (and say so) even before any species have been
// loaded, instead of throwing on an empty list.
void main() {
  testWidgets('animation lab opens with no species loaded', (t) async {
    await t.binding.setSurfaceSize(const Size(932, 430));
    await t.pumpWidget(const MaterialApp(home: FxLabScreen()));
    await t.pump(const Duration(milliseconds: 300));
    expect(t.takeException(), isNull);
    expect(find.textContaining('No species loaded'), findsOneWidget);
    await t.binding.setSurfaceSize(null);
  });
}
