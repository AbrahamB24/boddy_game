import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/creatures/creature_detail_screen.dart';
import 'package:boddygame/features/creatures/models/ability_def.dart';
import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/creatures/models/creature_instance.dart';
import 'package:boddygame/features/creatures/models/species_def.dart';
import 'package:boddygame/features/creatures/services/creature_power.dart';
import 'package:boddygame/features/creatures/services/creatures_controller.dart';

// The monster detail screen, "Glas auf Farbe" (user 2026-09-21, variant 11 with
// the tab rail of variant 3): the element colour over the whole page, the monster
// on the left, a rail of four tabs, and the tab's content as glass cards. Pumped at the game's own landscape size, so a column that does not fit
// (a RenderFlex overflow) fails here rather than on a phone.
void main() {
  final species = SpeciesDef(
    id: 'detail_test',
    name: 'Tidetest',
    element: CreatureElement.water,
    rarity: CreatureRarity.rare,
    description: 'A calm giant of the tides.',
    stats: {
      for (final s in CreatureStat.values)
        s: const StatCurve(stageBase: [20, 24, 28], growth: 1),
    },
    stages: const [
      SpeciesStage(name: 'Tiny'),
      SpeciesStage(name: 'Tidetest'),
      SpeciesStage(name: 'Big'),
    ],
  );

  setUpAll(() {    kSpeciesDefs[species.id] = species;
    kAbilityDefs['attack'] = const AbilityDef(
      id: 'attack',
      name: 'Attack',
      element: CreatureElement.neutral,
      kind: AbilityKind.damage,
      target: AbilityTarget.enemy,
      power: 40,
    );
    kAbilityDefs['tide'] = const AbilityDef(
      id: 'tide',
      name: 'Tide Crash',
      description: 'A wave hits one enemy.',
      element: CreatureElement.water,
      kind: AbilityKind.damage,
      target: AbilityTarget.enemy,
      power: 60,
    );
  });

  CreatureInstance monster({
    int level = 12,
    List<String> equipped = const [],
  }) => CreatureInstance(
    id: 'm1',
    userId: 'u',
    speciesId: species.id,
    gender: CreatureGender.female,
    level: level,
    stage: 1,
    statBase: {for (final s in CreatureStat.values) s: 30.0},
    statSlope: {for (final s in CreatureStat.values) s: 1.5},
    currentHp: 40,
    learnedAbilityIds: equipped,
    equippedAbilityIds: equipped,
  );

  Future<void> show(WidgetTester t, CreatureInstance c) async {
    t.view.physicalSize = const Size(932, 430);
    t.view.devicePixelRatio = 1;
    addTearDown(t.view.reset);
    await t.pumpWidget(
      MaterialApp(home: CreatureDetailScreen(previewCreature: c)),
    );
    await t.pump(const Duration(milliseconds: 200));
  }

  testWidgets('the header carries name, level, power, rarity and element', (
    t,
  ) async {
    await show(t, monster());
    expect(find.text('Tidetest'), findsWidgets);
    expect(find.text('Lv 12'), findsOneWidget);
    expect(find.textContaining(kPowerIcon), findsOneWidget);
    expect(find.text('Rare'), findsOneWidget);
    expect(find.textContaining('Water'), findsOneWidget);
    expect(t.takeException(), isNull);
  });

  testWidgets('General: Condition and About on the left, Work and Strengths '
      'on the right, both columns the same height', (t) async {
    await show(t, monster());
    expect(find.text('CONDITION'), findsOneWidget);
    expect(find.text('ABOUT'), findsOneWidget);
    expect(find.text('WORK'), findsOneWidget);
    expect(find.text('STRENGTHS'), findsOneWidget);
    expect(find.text('A calm giant of the tides.'), findsOneWidget);
    expect(find.text('Stage 2 of 3'), findsOneWidget);
    // Left column: Condition on top, About under it; right: Work on top.
    Rect box(String title) => t.getRect(
      find
          .ancestor(of: find.text(title), matching: find.byType(Container))
          .first,
    );
    final condition = box('CONDITION');
    final about = box('ABOUT');
    final work = box('WORK');
    final strengths = box('STRENGTHS');
    expect(condition.top, lessThan(about.top));
    expect(work.top, lessThan(strengths.top));
    expect(work.left, greaterThan(condition.right - 1));
    // Both columns end on the same line.
    expect(about.bottom, moreOrLessEquals(strengths.bottom, epsilon: 1));
    // Four strengths (statValue > 10 for every stat in the test species).
    expect(find.text('Attack'), findsOneWidget);
    expect(t.takeException(), isNull);
  });

  testWidgets('Stats: the level and gene switches change what is shown', (
    t,
  ) async {
    await show(t, monster());
    await t.tap(find.text('Stats'));
    await t.pump(const Duration(milliseconds: 200));
    expect(find.text('COMBAT'), findsOneWidget);
    expect(find.text('WORK'), findsOneWidget);
    expect(find.text('EXPEDITION'), findsOneWidget);
    // Everything fits without scrolling (user 2026-09-21).
    expect(find.byType(SingleChildScrollView), findsNothing);
    // Level 12 at 30 base + 1.5 per level.
    expect(find.text('${30 + (1.5 * 11).round()}'), findsWidgets);
    await t.tap(find.text('Lv 1'));
    await t.pump(const Duration(milliseconds: 200));
    expect(find.text('30'), findsWidgets);
    await t.tap(find.text('Per level'));
    await t.pump(const Duration(milliseconds: 200));
    expect(find.text('+1.5'), findsWidgets);
    expect(t.takeException(), isNull);
  });

  testWidgets(
    'Abilities: four slots, Attack is an ordinary one, empty ones are "+"',
    (t) async {
      await show(t, monster(equipped: ['attack', 'tide']));
      await t.tap(find.text('Abilities'));
      await t.pump(const Duration(milliseconds: 200));
      // Slot 0 is Attack, slot 1 the equipped move, slots 2 and 3 are empty.
      expect(find.text('Attack'), findsOneWidget);
      expect(find.text('Tide Crash'), findsOneWidget);
      expect(find.byIcon(Icons.add), findsNWidgets(2));
      expect(find.text('Empty slot'), findsNWidgets(2));
      // Two above each other on the left, two on the right.
      final attack = t.getTopLeft(find.text('Attack'));
      final tide = t.getTopLeft(find.text('Tide Crash'));
      expect(tide.dy, greaterThan(attack.dy));
      expect(tide.dx, moreOrLessEquals(attack.dx, epsilon: 1));
      final adds = find.byIcon(Icons.add);
      final xs = {
        for (var i = 0; i < 2; i++) t.getCenter(adds.at(i)).dx.round(),
      };
      // Both empty slots are the right column, beside the left one's moves.
      expect(xs.length, 1, reason: 'one column');
      expect(xs.first, greaterThan(attack.dx));
      // A preview creature is not owned, so nothing there can be changed and the
      // Combat School button is not offered.
      expect(find.textContaining('Learn new'), findsNothing);
      // Tapping the move shows what it does, without a swap list.
      await t.tap(find.text('Tide Crash'));
      await t.pump(const Duration(milliseconds: 300));
      expect(find.text('A wave hits one enemy.'), findsWidgets);
      expect(find.text('Empty this slot'), findsNothing);
      expect(t.takeException(), isNull);
    },
  );

  testWidgets('Evolution: the line uses the width, and a button waits for the '
      'level', (t) async {
    await show(t, monster(level: 1));
    await t.tap(find.text('Evolution'));
    await t.pump(const Duration(milliseconds: 200));
    expect(find.text('LINE'), findsOneWidget);
    expect(find.text('Level too low'), findsOneWidget);
    // Since 2026-12-05 every form is its own trading card, named; a form you
    // have not seen is the same card DARKENED. The monster is a preview at
    // stage 2 of 3 and none of the species is owned, so the two other forms
    // are darkened and its own is not.
    expect(find.text('Tidetest'), findsWidgets);
    expect(find.text('Tiny'), findsWidgets);
    expect(find.text('Big'), findsWidgets);
    final dark = find.byWidgetPredicate(
      (w) =>
          w is ColorFiltered &&
          w.colorFilter ==
              const ColorFilter.mode(Color(0xCC000000), BlendMode.srcATop),
    );
    expect(dark, findsNWidgets(2));
    // The three forms spread over the card: first and last far apart.
    expect(
      t.getCenter(find.text('Big').first).dx -
          t.getCenter(find.text('Tiny').first).dx,
      greaterThan(300),
    );
    expect(t.takeException(), isNull);
  });

  testWidgets('the tab rail is centred on the screen height', (t) async {
    await show(t, monster());
    // A key's symbol and word together sit at its centre.    double keyY(String symbol, String word) =>        (t.getCenter(find.text(symbol)).dy + t.getCenter(find.text(word)).dy) / 2;    final first = keyY('❤️', 'General');    final last = keyY('⚔️', 'Abilities');    expect((first + last) / 2, moreOrLessEquals(215, epsilon: 3));
    expect(t.takeException(), isNull);
  });

  testWidgets('Stats: Combat and Expedition together are as tall as Work', (
    t,
  ) async {
    await show(t, monster());
    await t.tap(find.text('Stats'));
    await t.pump(const Duration(milliseconds: 200));
    Rect box(String title) => t.getRect(
      find
          .ancestor(of: find.text(title), matching: find.byType(Container))
          .first,
    );
    final combat = box('COMBAT');
    final expedition = box('EXPEDITION');
    final work = box('WORK');
    expect(combat.top, moreOrLessEquals(work.top, epsilon: 1));
    expect(expedition.bottom, moreOrLessEquals(work.bottom, epsilon: 1));
    expect(t.takeException(), isNull);
  });

  // An OWNED creature (creatureId, not previewCreature) — Release and the
  // evolve-ready badge only ever show for one of these (user 2026-09-02):
  // neither makes sense on a starter preview.
  Future<void> showOwned(WidgetTester t, CreatureInstance c) async {
    CreaturesController().creatures = [c];
    addTearDown(() => CreaturesController().creatures = []);
    t.view.physicalSize = const Size(932, 430);
    t.view.devicePixelRatio = 1;
    addTearDown(t.view.reset);
    await t.pumpWidget(
      MaterialApp(home: CreatureDetailScreen(creatureId: c.id)),
    );
    await t.pump(const Duration(milliseconds: 200));
  }

  CreatureInstance owned({required int level, required int stage}) =>
      CreatureInstance(
        id: 'owned1',
        userId: 'u',
        speciesId: species.id,
        gender: CreatureGender.female,
        level: level,
        stage: stage,
        statBase: {for (final s in CreatureStat.values) s: 30.0},
        statSlope: {for (final s in CreatureStat.values) s: 1.5},
        currentHp: 40,
      );

  testWidgets('the Evolution tile itself shows the ready-to-evolve arrow '
      '(user 2026-09-29)', (t) async {
    // Stage 0, past the species' default evoLevel1 (25).
    await showOwned(t, owned(level: 26, stage: 0));
    expect(find.bySemanticsLabel('Evolution ready'), findsOneWidget);
    expect(t.takeException(), isNull);
  });

  testWidgets('a level too low for its stage shows no badge on the tile', (
    t,
  ) async {
    await showOwned(t, owned(level: 5, stage: 0));
    expect(find.bySemanticsLabel('Evolution ready'), findsNothing);
    expect(t.takeException(), isNull);
  });

  testWidgets(
    'Release sits below Strengths, on the General tab (user 2026-09-29)',
    (t) async {
      await showOwned(t, owned(level: 5, stage: 0));
      final strengths = t.getRect(find.text('STRENGTHS'));
      final release = t.getRect(find.text('Release'));
      expect(release.top, greaterThan(strengths.bottom));
      // In the same (right) column, not off in some other corner.
      expect(
        release.center.dx,
        moreOrLessEquals(strengths.center.dx, epsilon: 40),
      );
      expect(t.takeException(), isNull);
    },
  );
}
