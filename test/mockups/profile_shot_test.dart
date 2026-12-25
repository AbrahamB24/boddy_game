import 'package:flutter/material.dart' show Icons, Size;
import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/arena/arena_service.dart';
import 'package:boddygame/features/creatures/models/combatant.dart';
import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/creatures/models/species_def.dart';
import 'package:boddygame/features/creatures/services/pvp_combatant_snapshot.dart';
import 'package:boddygame/features/settlement/profile_overview.dart';
import 'package:boddygame/features/settlement/profile_screen.dart';
import 'package:boddygame/features/social/models/pvp_match.dart';

import 'shot.dart';
import 'shot_sized.dart';

// The REAL profile, drawn from seeded figures (MOCKUP_OUT=<dir> for PNGs).

SpeciesDef _species(String id, CreatureElement e) => SpeciesDef(
  id: id,
  name: id,
  element: e,
  rarity: CreatureRarity.common,
  stats: {
    for (final s in CreatureStat.values)
      s: const StatCurve(stageBase: [20, 24, 28], growth: 1),
  },
  stages: [
    for (var i = 0; i < 3; i++)
      SpeciesStage(
        name: '$id $i',
        imageUrl: 'https://x.supabase.co/storage/v1/object/public/creature-images/${id}_$i.png',
      ),
  ],
);

Combatant _ghost(int i) => combatantFromSnapshot({
  'id': 'g$i',
  'instanceId': null,
  'speciesId': 'tidelord',
  'gender': 'male',
  'stage': 1,
  'name': 'tidelord',
  'imageUrl': null,
  'backImageUrl': null,
  'element': CreatureElement.values[i % 3].name,
  'rarity': 'common',
  'level': 12,
  'stats': {for (final s in CreatureStat.values) s.name: 50},
  'abilityIds': <String>[],
  'hp': 70,
}, isPlayerSide: false);

void main() {
  setUp(() => kSpeciesDefs['tidelord'] = _species('tidelord', CreatureElement.water));

  testWidgets('profile pages', (t) async {
    final figures = ProfileFigures(
      arena: ArenaStatus(
        season: 0,
        endsAt: DateTime.now().add(const Duration(days: 19, hours: 4)),
        rating: 1043,
        best: 1061,
        wins: 7,
        losses: 3,
        defWins: 4,
        defLosses: 2,
        rank: 3,
        attemptsLeft: 5,
        unseen: 0,
        rewardReady: false,
        hasDefense: true,
      ),
      defense: [for (var i = 0; i < 5; i++) _ghost(i)],
      pvp: const PvpStats(userId: 'me', rating: 1020, wins: 5, losses: 2),
      battlesCleared: 17,
      stars: 31,
      survivalFloor: 8,
      bestiarySeen: 22,
      bestiaryTotal: 90,
      monsters: 24,
      buildings: 41,
      guildName: 'Night Owls',
    );
    await shoot(t, 'profile_overview', ProfileScreen(figures: figures));
    await shoot(t, 'profile_new', const ProfileScreen(figures: ProfileFigures()));
    await shootSized(t, 'profile_phone', ProfileScreen(figures: figures), const Size(640, 320));
    await shoot(t, 'profile_settings', ProfileScreen(figures: figures, startOnSettings: true));
  });

  test('a milestone reads its tier, target and progress', () {
    const m = Milestone('X', Icons.abc, 17, [5, 15, 30], 'u');
    expect(m.reached, 2);
    expect(m.target, 30);
    expect(m.fraction, closeTo((17 - 15) / 15, 1e-9));
    expect(const Milestone('X', Icons.abc, 99, [5, 15, 30], 'u').done, isTrue);
    expect(const Milestone('X', Icons.abc, 0, [5, 15, 30], 'u').fraction, 0);
  });
}
