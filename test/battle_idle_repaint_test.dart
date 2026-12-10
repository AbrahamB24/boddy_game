// Performance round 7 (2026-12-10): while the player picks a move, only the
// animated bits (idle breathing, the target glow, status FX) may repaint —
// never the whole battle screen. Every ticking animation in a field slot sits
// inside a LayoutBuilder; a dirty element there re-runs that LayoutBuilder's
// layout, and without the slot's own RepaintBoundary that relayout repainted
// the page (~350 render objects, ~450 paints per idle frame). With the
// boundaries it is ~110.
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/creatures/battle_screen.dart';
import 'package:boddygame/features/creatures/models/combatant.dart';
import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/creatures/models/creature_instance.dart';
import 'package:boddygame/features/creatures/models/species_def.dart';
import 'package:boddygame/features/creatures/services/creatures_controller.dart';

void main() {
  final species = SpeciesDef(
    id: 'repaint_test',
    name: 'Testling',
    element: CreatureElement.fire,
    rarity: CreatureRarity.common,
    stats: {
      for (final s in CreatureStat.values)
        s: const StatCurve(stageBase: [20, 24, 28], growth: 1),
    },
    stages: const [SpeciesStage(name: 'Kit')],
  );
  setUpAll(() => kSpeciesDefs[species.id] = species);

  CreatureInstance mine(String id) => CreatureInstance(
    id: id,
    userId: 'u',
    speciesId: species.id,
    nickname: 'Mine $id',
    gender: CreatureGender.male,
    statBase: {for (final s in CreatureStat.values) s: 20},
    statSlope: const {},
  );

  testWidgets('battle idle does not repaint the whole screen every frame', (
    t,
  ) async {
    t.view.physicalSize = const Size(932, 430);
    t.view.devicePixelRatio = 1;
    addTearDown(t.view.reset);
    final party = [for (var i = 0; i < 3; i++) mine('m$i')];
    CreaturesController().creatures = party;
    await t.pumpWidget(
      MaterialApp(
        home: BattleScreen(
          team: party,
          enemies: [
            for (var i = 0; i < 3; i++)
              Combatant.fromSpecies(species, level: 3, id: 'e$i'),
          ],
        ),
      ),
    );
    // Wait for the player's turn, then let entry, floats and turn change
    // settle.
    for (var i = 0; i < 300; i++) {
      await t.pump(const Duration(milliseconds: 100));
      if (i > 40 && find.text('Attack').evaluate().isNotEmpty) break;
    }
    for (var i = 0; i < 60; i++) {
      await t.pump(const Duration(milliseconds: 100));
    }
    // Counts the frames in which the route's own page boundary (the one the
    // Navigator keys with a GlobalKey) was repainted.
    var pagePainted = false;
    debugOnProfilePaint = (ro) {
      RenderObject? b = ro;
      while (b != null && !b.isRepaintBoundary) {
        b = b.parent;
      }
      if (b != null &&
          b.debugCreator.toString().startsWith('RepaintBoundary-[GlobalKey')) {
        pagePainted = true;
      }
    };
    var pageFrames = 0;
    for (var i = 0; i < 120; i++) {
      pagePainted = false;
      await t.pump(const Duration(milliseconds: 16));
      if (pagePainted) pageFrames++;
    }
    debugOnProfilePaint = null;
    // Before the fix: 120 of 120 frames (~350 render objects each). Now only a
    // turn change or a hit repaints the page — never the idle animations.
    expect(pageFrames, lessThan(40));
    await t.pumpWidget(const SizedBox());
    await t.pump(const Duration(seconds: 6));
  });

  testWidgets('a warm-up battle stands still: no turns, no timers', (t) async {
    t.view.physicalSize = const Size(932, 430);
    t.view.devicePixelRatio = 1;
    addTearDown(t.view.reset);
    final party = [for (var i = 0; i < 3; i++) mine('w$i')];
    await t.pumpWidget(
      MaterialApp(
        home: BattleScreen(
          warmUp: true,
          team: party,
          enemies: [Combatant.fromSpecies(species, level: 3, id: 'we')],
        ),
      ),
    );
    await t.pump(const Duration(milliseconds: 16));
    // Already arrived: the command deck is drawn (its shaders are what the
    // warm-up is for), not "Get ready…".
    expect(find.text('Get ready…'), findsNothing);
    expect(find.text('Attack'), findsOneWidget);
    // Nothing is scheduled: no AI turn, no intro, no sheet loading.
    await t.pump(const Duration(seconds: 5));
    expect(t.binding.hasScheduledFrame, isFalse);
    await t.pumpWidget(const SizedBox());
  });
}
