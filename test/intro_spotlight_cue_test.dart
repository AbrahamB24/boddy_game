import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/onboarding/intro_spotlight.dart';

// A callout that advances by tapping the dimmed area has to SAY so (live QA
// 2026-11-25) — and a plain "press the lit control" step must not.
void main() {
  Future<void> open(
    WidgetTester t, {
    VoidCallback? onScrimTap,
    bool beside = false,
  }) async {
    t.view.physicalSize = const Size(932, 430);
    t.view.devicePixelRatio = 1;
    addTearDown(t.view.reset);
    await t.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: Stack(
            children: [
              Center(
                child: SizedBox(
                  key: IntroSpotlightAnchors.of('cue-test'),
                  width: 80,
                  height: 40,
                ),
              ),
              IntroSpotlightOverlay(
                anchorName: 'cue-test',
                hint: 'Look here',
                onScrimTap: onScrimTap,
                hintBeside: beside,
              ),
            ],
          ),
        ),
      ),
    );
    await t.pump();
    await t.pump();
  }

  testWidgets('a tap-to-advance callout shows the continue cue', (t) async {
    await open(t, onScrimTap: () {});
    expect(find.textContaining('Tap anywhere to continue'), findsOneWidget);
  });

  testWidgets('a press-the-target step shows no cue', (t) async {
    await open(t);
    expect(find.textContaining('Look here'), findsOneWidget);
    expect(find.textContaining('Tap anywhere to continue'), findsNothing);
  });

  testWidgets('a beside-hint sits left of the hole and stays on a phone', (
    t,
  ) async {
    await open(t, beside: true);
    final hint = t.getRect(find.text('Look here'));
    final hole = t.getRect(find.byKey(IntroSpotlightAnchors.of('cue-test')));
    expect(hint.right, lessThanOrEqualTo(hole.left));
    expect(hint.left, greaterThanOrEqualTo(0));
  });
}
