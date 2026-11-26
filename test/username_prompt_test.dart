import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/core/ui/pressable.dart';
import 'package:boddygame/features/onboarding/username_prompt_dialog.dart';

// The username ask that follows the tutorial's closing card (pro pass
// 2026-11-26): fits a phone-sized landscape, skippable, validates, reports a
// taken name instead of closing.
void main() {
  Future<void> open(
    WidgetTester t, {
    required Future<void> Function(String) save,
    required VoidCallback onDone,
  }) async {
    t.view.physicalSize = const Size(640, 320);
    t.view.devicePixelRatio = 1;
    addTearDown(t.view.reset);
    await t.pumpWidget(
      MaterialApp(
        home: Scaffold(body: UsernamePromptCard(save: save, onDone: onDone)),
      ),
    );
    await t.pump();
  }

  Future<void> press(WidgetTester t, String label) async {
    await t.tap(find.text(label));
    await t.pump(Pressable.duration + const Duration(milliseconds: 20));
    await t.pump();
  }

  testWidgets('Later closes without saving', (t) async {
    var done = false;
    var saved = false;
    await open(t, save: (_) async => saved = true, onDone: () => done = true);
    expect(t.takeException(), isNull);
    await press(t, 'Later');
    expect(done, isTrue);
    expect(saved, isFalse);
  });

  testWidgets('a too-short name is refused, a good one is saved', (t) async {
    String? saved;
    var done = false;
    await open(t, save: (n) async => saved = n, onDone: () => done = true);
    await t.enterText(find.byType(TextField), 'a');
    await press(t, 'Save');
    expect(find.text('At least 2 characters.'), findsOneWidget);
    expect(done, isFalse);
    await t.enterText(find.byType(TextField), 'Brave Tide');
    await press(t, 'Save');
    expect(saved, 'Brave Tide');
    expect(done, isTrue);
  });

  testWidgets('a taken name keeps the card open with a hint', (t) async {
    var done = false;
    await open(
      t,
      save: (_) async => throw Exception('duplicate key 23505'),
      onDone: () => done = true,
    );
    await t.enterText(find.byType(TextField), 'Taken');
    await press(t, 'Save');
    expect(find.textContaining('taken'), findsOneWidget);
    expect(done, isFalse);
  });
}
