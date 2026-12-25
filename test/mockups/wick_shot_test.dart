import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/onboarding/intro_companion.dart';
import 'shot_sized.dart';

void main() {
  testWidgets('wick moods', (t) async {
    await t.pumpWidget(const MaterialApp(home: SizedBox()));
    await t.runAsync(() => precacheImage(
      const AssetImage("assets/images/ui/wizard.png"),
      t.element(find.byType(SizedBox)),
    ));
    await shootSized(
      t,
      'wick_moods',
      Container(
        color: const Color(0xFFE9DDBF),
        alignment: Alignment.center,
        child: Row(
          mainAxisAlignment: MainAxisAlignment.spaceEvenly,
          crossAxisAlignment: CrossAxisAlignment.end,
          children: [
            for (final m in WickMood.values)
              WickCompanion(mood: m, size: 130, popIn: false),
          ],
        ),
      ),
      const Size(760, 260),
    );
  });
}
