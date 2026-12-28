import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/core/ui/fx_kit.dart';
import 'package:boddygame/core/ui/page_turn_transitions.dart';
import 'package:boddygame/features/settlement/widgets/build_pop_fx.dart';
import 'package:boddygame/features/creatures/models/breeding_job.dart';
import 'package:boddygame/features/creatures/models/combatant.dart';
import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/creatures/models/creature_instance.dart';
import 'package:boddygame/features/creatures/services/creatures_controller.dart' show LevelUpResult;
import 'package:boddygame/features/creatures/widgets/catch_success_fx.dart';
import 'package:boddygame/features/creatures/widgets/evolution_fx.dart';
import 'package:boddygame/features/creatures/widgets/hatch_reveal.dart';
import 'package:boddygame/features/creatures/widgets/level_up_fx.dart';

// Smoke tests for the animation scenes (user 2026-12-01): every scene is driven
// through its whole timeline at the real landscape size, so a layout exception
// (unbounded width, bad Positioned, a painter that throws) fails here rather
// than on the user's phone. They say nothing about how it LOOKS.

Widget _host(Widget child) => MaterialApp(
  home: MediaQuery(
    data: const MediaQueryData(size: Size(932, 430)),
    child: Scaffold(body: SizedBox(width: 932, height: 430, child: child)),
  ),
);

Future<void> _play(WidgetTester t, Widget scene, int ms) async {
  await t.pumpWidget(_host(scene));
  for (var i = 0; i < ms ~/ 100; i++) {
    await t.pump(const Duration(milliseconds: 100));
    expect(t.takeException(), isNull, reason: 'at ${i * 100} ms');
  }
}

void main() {
  test('fx helpers stay in range', () {
    expect(fxSeg(.5, 0, 1), .5);
    expect(fxSeg(-1, 0, 1), 0);
    expect(fxSeg(2, 0, 1), 1);
    expect(fxPop(1), const Offset(1, 1));
    expect(fxHop(0).dy, 0);
    expect(fxFlash(0, .2, .3), 0);
  });

  testWidgets('hatch reveal plays through without an exception', (t) async {
    const speciesId = 'unknown_species';
    final job = BreedingJob(
      id: 'j',
      userId: 'u',
      parentAId: 'a',
      parentBId: 'b',
      speciesId: speciesId,
      startedAt: DateTime(2026),
      readyAt: DateTime(2026),
    );
    final baby = CreatureInstance(
      id: 'c',
      userId: 'u',
      speciesId: speciesId,
      gender: CreatureGender.male,
      level: 1,
      stage: 0,
      statBase: const {},
      statSlope: const {},
    );
    await _play(
      t,
      FxScene(
        duration: const Duration(milliseconds: 5600),
        onDone: () {},
        builder: (context, tt, size) => hatchSceneFor(tt, size, job, baby),
      ),
      6000,
    );
  });

  testWidgets('level-up plays through without an exception', (t) async {
    const up = LevelUpResult(
      creatureId: 'c',
      name: 'Blauling',
      imageUrl: null,
      fromLevel: 6,
      toLevel: 7,
      statGains: {
        CreatureStat.hp: 4,
        CreatureStat.attack: 3,
        CreatureStat.defense: 2,
        CreatureStat.speed: 2,
      },
      stats: {CreatureStat.hp: 150, CreatureStat.attack: 41},
      powerBefore: 438,
      powerAfter: 461,
    );
    await _play(
      t,
      FxScene(
        duration: const Duration(milliseconds: 4600),
        onDone: () {},
        builder: (context, tt, size) => levelUpSceneFor(tt, size, up),
      ),
      5000,
    );
  });

  testWidgets('evolution plays through without an exception', (t) async {
    await _play(
      t,
      FxScene(
        duration: const Duration(milliseconds: 7200),
        onDone: () {},
        builder: (context, tt, size) =>
            evolutionSceneFor(tt, size, null, null, 'Blauling Rex'),
      ),
      7600,
    );
  });

  for (final isNew in [true, false]) {
    testWidgets('catch success plays through (new: $isNew)', (t) async {
      final wild = Combatant(
        id: 'w',
        speciesId: 'unknown_species',
        name: 'Feuerling',
        element: CreatureElement.fire,
        rarity: CreatureRarity.common,
        isPlayerSide: false,
        level: 3,
        stats: const {CreatureStat.hp: 30},
        abilities: const [],
      );
      await _play(
        t,
        FxScene(
          duration: const Duration(milliseconds: 6600),
          onDone: () {},
          builder: (context, tt, size) => catchSceneFor(tt, size, wild, isNew),
        ),
        7000,
      );
    });
  }

  testWidgets('subtle page turn pushes and pops without an exception', (
    t,
  ) async {
    final nav = GlobalKey<NavigatorState>();
    await t.pumpWidget(
      MaterialApp(
        navigatorKey: nav,
        theme: ThemeData(pageTransitionsTheme: kSubtleTurnTransitions),
        home: const Scaffold(body: Text('A')),
      ),
    );
    nav.currentState!.push(
      MaterialPageRoute<void>(
        builder: (_) => const Scaffold(body: Text('B')),
      ),
    );
    for (var i = 0; i < 6; i++) {
      await t.pump(const Duration(milliseconds: 80));
      expect(t.takeException(), isNull);
    }
    expect(find.text('B'), findsOneWidget);
    nav.currentState!.pop();
    for (var i = 0; i < 6; i++) {
      await t.pump(const Duration(milliseconds: 80));
      expect(t.takeException(), isNull);
    }
    expect(find.text('A'), findsOneWidget);
    expect(find.text('B'), findsNothing);
  });

  testWidgets('building pop plays only on the done transition', (t) async {
    Widget host(bool done) => _host(
      Center(
        child: SizedBox(
          width: 200,
          height: 160,
          child: BuildPopFx(
            done: done,
            child: const ColoredBox(color: Colors.brown),
          ),
        ),
      ),
    );
    await t.pumpWidget(host(false));
    await t.pump(const Duration(milliseconds: 200));
    expect(t.takeException(), isNull);
    await t.pumpWidget(host(true));
    for (var i = 0; i < 18; i++) {
      await t.pump(const Duration(milliseconds: 100));
      expect(t.takeException(), isNull, reason: 'at ${i * 100} ms');
    }
    // already finished on mount: no animation, no exception
    await t.pumpWidget(_host(const SizedBox()));
    await t.pumpWidget(host(true));
    await t.pump(const Duration(milliseconds: 100));
    expect(t.takeException(), isNull);
  });
}
