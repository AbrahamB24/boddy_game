import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/core/ui/pressable.dart';
import 'package:boddygame/features/onboarding/intro_flow.dart';
import 'package:boddygame/features/onboarding/intro_graduation_dialog.dart';
import 'package:boddygame/features/settlement/settlement_controller.dart';

// The guided start ends with a closing card (pro pass 2026-11-25) — but only
// when the player actually FINISHED it, never after pressing Skip.
void main() {
  tearDown(() {
    SettlementController()
      ..introStep = IntroStep.done
      ..introGraduationPending = false;
  });

  test('finishing the last step queues the closing card', () async {
    final ctrl = SettlementController()..introStep = IntroStep.buildScoutRoad;
    await ctrl.advanceIntro(IntroStep.buildScoutRoad);
    expect(ctrl.introStep, IntroStep.done);
    expect(ctrl.introGraduationPending, isTrue);
  });

  test('skipping does not', () async {
    final ctrl = SettlementController()..introStep = IntroStep.secondNode;
    await ctrl.skipIntro();
    expect(ctrl.introStep, IntroStep.done);
    expect(ctrl.introGraduationPending, isFalse);
  });

  testWidgets('the card lists the next goals and closes on its button', (
    t,
  ) async {
    t.view.physicalSize = const Size(932, 430);
    t.view.devicePixelRatio = 1;
    addTearDown(t.view.reset);
    var done = false;
    await t.pumpWidget(
      MaterialApp(
        home: Scaffold(body: IntroGraduationCard(onDone: () => done = true)),
      ),
    );
    await t.pump();
    expect(t.takeException(), isNull);
    expect(find.textContaining('Grow your settlement'), findsOneWidget);
    await t.tap(find.byType(Pressable));
    await t.pump(Pressable.duration + const Duration(milliseconds: 20));
    expect(done, isTrue);
  });
}
