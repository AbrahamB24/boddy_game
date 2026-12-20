import 'package:flutter/material.dart' hide Text;
import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/onboarding/intro_companion.dart';
import 'package:boddygame/features/onboarding/intro_flow.dart';

// The tutorial is told as five chapters. These pin the grouping (every step in
// exactly one chapter, in order, nothing skipped) and the banner that closes
// each chapter.
void main() {
  test('every active step belongs to exactly one chapter, in order', () {
    var last = -1;
    for (final step in IntroStep.values) {
      final chapter = IntroChapter.of(step);
      if (!step.isActive) {
        expect(chapter, isNull);
        continue;
      }
      expect(chapter, isNotNull, reason: step.name);
      expect(chapter!.index, greaterThanOrEqualTo(last), reason: step.name);
      last = chapter.index;
    }
  });

  test('every chapter has at least one step and they add up to all steps', () {
    var total = 0;
    for (final c in IntroChapter.values) {
      expect(c.steps, isNotEmpty, reason: c.name);
      total += c.steps.length;
    }
    expect(total, IntroStep.done.index);
  });

  test('chapter progress rises through a chapter and is 0 at its start', () {
    final hospital = IntroChapter.hospital.steps;
    expect(introChapterProgress(hospital.first), 0);
    for (var i = 1; i < hospital.length; i++) {
      expect(
        introChapterProgress(hospital[i]),
        greaterThan(introChapterProgress(hospital[i - 1])),
      );
    }
    expect(introChapterProgress(IntroStep.done), 0);
  });

  test('only chapter 1 refuses a skip', () {
    expect(IntroChapter.yourMonster.allowsSkip, isFalse);
    for (final c in IntroChapter.values.skip(1)) {
      expect(c.allowsSkip, isTrue, reason: c.name);
    }
  });

  testWidgets('the chapter banner names the chapter and dismisses itself',
      (t) async {
    t.view.physicalSize = const Size(932, 430);
    t.view.devicePixelRatio = 1;
    addTearDown(t.view.reset);
    var done = 0;
    await t.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: Stack(
            children: [
              IntroChapterBanner(
                chapter: IntroChapter.firstBattle,
                onDone: () => done++,
                hold: const Duration(milliseconds: 500),
              ),
            ],
          ),
        ),
      ),
    );
    await t.pump(const Duration(milliseconds: 100));
    expect(find.textContaining('CHAPTER 2 COMPLETE'), findsOneWidget);
    expect(find.text('First Battle'), findsOneWidget);
    await t.pump(const Duration(seconds: 1));
    expect(done, 1);
  });
}
