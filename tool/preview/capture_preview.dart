import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:boddygame/core/theme/app_theme.dart';
import 'package:boddygame/core/ui/feel.dart';
import 'package:boddygame/features/creatures/capture_bar_screen.dart';
import 'package:boddygame/features/creatures/models/combatant.dart';
import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/creatures/models/species_def.dart';

/// Throwaway preview: opens the catch screen directly (no login, no hunt).
/// ?r=0..4 rarity (default 2), ?s=0..2 stage (default 1), ?bait=0..1 start %.
Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await Feel.load();
  final q = Uri.base.queryParameters;
  final rar = CreatureRarity.values[(int.tryParse(q['r'] ?? '2') ?? 2).clamp(0, 4)];
  final stage = (int.tryParse(q['s'] ?? '1') ?? 1).clamp(0, 2);
  final bait = double.tryParse(q['bait'] ?? '0.3') ?? 0.3;
  final species = SpeciesDef(
    id: 'infernoclaw',
    name: 'Fire Tiger',
    element: CreatureElement.fire,
    rarity: rar,
    stats: {
      for (final s in CreatureStat.values)
        s: const StatCurve(stageBase: [20, 24, 28], growth: 1),
    },
    stages: [
      for (var i = 0; i < 3; i++)
        SpeciesStage(name: 'Tiger $i', imageUrl: 'creature-images/infernoclaw_$i.png'),
    ],
  );
  kSpeciesDefs[species.id] = species;
  final wild = Combatant.fromSpecies(species, level: stage == 0 ? 3 : stage == 1 ? 20 : 40, id: 'wild0');
  final catcher = Combatant.fromSpecies(species, level: 10, id: 'me');
  runApp(MaterialApp(
    debugShowCheckedModeBanner: false,
    theme: buildParchmentTheme(),
    home: CaptureBarScreen(
      wild: wild,
      catcher: catcher,
      rng: math.Random(),
      deterministicCombat: false,
      itemStart: bait,
    ),
  ));
}
