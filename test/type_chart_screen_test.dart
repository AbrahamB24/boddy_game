import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/core/theme/game_icon_data.dart' show kEmojiToIcon;
import 'package:boddygame/core/theme/voxel_icons.dart' show GameIcon;
import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/creatures/widgets/type_chart_screen.dart';

// The type chart ("Ring, auswählbar", user 2026-09-22): the ring of the eight real
// types with the arrows of ONE selected type, and a card that says the same in
// words — all of it read off CreatureElement.multiplierVs.
void main() {

  Future<void> open(WidgetTester t, {CreatureElement? initial}) async {
    t.view.physicalSize = const Size(932, 430);
    t.view.devicePixelRatio = 1;
    addTearDown(t.view.reset);
    await t.pumpWidget(MaterialApp(home: TypeChartScreen(initial: initial)));
    await t.pump(const Duration(milliseconds: 200));
  }

  Finder heading(String name) => find.byWidgetPredicate(
    (w) => w is Text && w.data == name && w.style?.fontSize == 23,
  );

  test('the chart holds the eight real types, never Neutral', () {
    expect(kChartTypes, hasLength(8));
    expect(kChartTypes, isNot(contains(CreatureElement.neutral)));
  });

  test('the lists are the matrix, in one fixed element order', () {
    const f = CreatureElement.fire;
    // One fixed element order for every list (user 2026-12-05), so "Weak
    // against" and "Beaten by" line up — not strongest first any more.
    List<CreatureElement> ordered(Iterable<CreatureElement> l) =>
        l.toList()..sort((a, b) => a.index.compareTo(b.index));
    expect(typesHitHard(f), ordered([
      CreatureElement.plant, // ×1.5
      CreatureElement.ice, // ×1.25
      CreatureElement.shadow, // ×1.25
    ]));
    expect(typesHitWeak(f), ordered([
      CreatureElement.lightning, // ×0.75
      CreatureElement.stone, // ×0.75
      CreatureElement.water, // ×0.5
    ]));
    expect(typesHittingHard(f), ordered([
      CreatureElement.water, // ×1.5
      CreatureElement.lightning, // ×1.25
      CreatureElement.stone, // ×1.25
    ]));
    // Every type: exactly 3 strengths, 3 weaknesses, 1 neutral (2026-11-17),
    // and the matrix is reciprocal.
    for (final a in kChartTypes) {
      expect(typesHitHard(a), hasLength(3), reason: '$a strengths');
      expect(
        typesHitWeak(a).where((b) => b != a),
        hasLength(3),
        reason: '$a weaknesses',
      );
      for (final b in kChartTypes.where((b) => b != a)) {
        expect(
          a.multiplierVs(b) > 1,
          b.multiplierVs(a) < 1,
          reason: '$a vs $b',
        );
      }
    }
    // Every listed pair really is an advantage / a disadvantage.
    for (final a in kChartTypes) {
      for (final b in typesHitHard(a)) {
        expect(a.multiplierVs(b), greaterThan(1));
      }
      for (final b in typesHitWeak(a)) {
        expect(a.multiplierVs(b), lessThan(1));
      }
      for (final b in typesHittingHard(a)) {
        expect(b.multiplierVs(a), greaterThan(1));
      }
    }
  });

  testWidgets('opens on Fire with its three lists, without overflow', (
    t,
  ) async {
    await open(t);
    expect(find.text('Type chart'), findsOneWidget);
    expect(heading('Fire'), findsOneWidget);
    expect(find.text('STRONG AGAINST'), findsOneWidget);
    expect(find.text('WEAK AGAINST'), findsOneWidget);
    expect(find.text('BEATEN BY'), findsOneWidget);
    // Plant is Fire's ×1.5 target.
    expect(find.text('×1.5'), findsWidgets);
    expect(t.takeException(), isNull);
  });

  testWidgets('in a fight it opens on the enemy\'s own type', (t) async {
    await open(t, initial: CreatureElement.water);
    expect(heading('Water'), findsOneWidget);
    expect(heading('Fire'), findsNothing);
    expect(t.takeException(), isNull);
  });

  testWidgets('tapping a type in the ring selects it', (t) async {
    await open(t);
    // The ring's nodes are the type icons now (not emoji text); the ring is
    // the left card, so its icon comes first in the tree.
    await t.tap(
      find.byWidgetPredicate(
        (w) => w is GameIcon && w.name == kEmojiToIcon[CreatureElement.water.emoji],
      ).first,
    );
    // The info card cross-fades to the new type; let the old one go.
    await t.pump(const Duration(milliseconds: 1200));
    await t.pump(const Duration(milliseconds: 100));
    expect(heading('Water'), findsOneWidget);
    expect(heading('Fire'), findsNothing);
    expect(t.takeException(), isNull);
  });

  testWidgets('every type fits the page', (t) async {
    for (final e in kChartTypes) {
      // A fresh page each time — the same widget type would keep its state.
      await t.pumpWidget(const SizedBox());
      await open(t, initial: e);
      expect(heading(e.label), findsOneWidget, reason: e.label);
      expect(t.takeException(), isNull, reason: e.label);
    }
  });
}
