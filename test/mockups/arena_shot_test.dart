import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/arena/arena_pane.dart';
import 'package:boddygame/features/arena/arena_service.dart';
import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/creatures/models/species_def.dart';
import 'package:boddygame/features/social/social_controller.dart';
import 'package:boddygame/features/social/social_screen.dart';

import 'shot.dart';

// The REAL Arena tab, drawn from seeded data (MOCKUP_OUT=<dir> to write PNGs).

class _Fake extends SocialController {
  @override
  String get myId => 'me';
  @override
  Future<void> load() async {}
  @override
  Future<void> refreshThreads() async {}
  @override
  Future<void> refreshPvp() async {}
}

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
        imageUrl:
            'https://x.supabase.co/storage/v1/object/public/creature-images/${id}_$i.png',
      ),
  ],
);

Map<String, dynamic> _ghost(int i, String id, CreatureElement e, int lv) => {
  'id': 'ghost_$i',
  'instanceId': null,
  'speciesId': id,
  'gender': 'male',
  'stage': 1,
  'name': id,
  'imageUrl': null,
  'backImageUrl': null,
  'element': e.name,
  'rarity': 'common',
  'level': lv,
  'stats': {for (final s in CreatureStat.values) s.name: 40 + lv},
  'abilityIds': <String>[],
  'hp': 60 + lv,
};

List<Map<String, dynamic>> _team(int n) => [
  for (var i = 0; i < n; i++)
    _ghost(i, ['tidelord', 'blazeling', 'droplet'][i % 3], CreatureElement.values[i % 3], 12 + i),
];

ArenaStatus _status({bool reward = false, bool defense = true, int rating = 1043}) =>
    ArenaStatus(
      season: 0,
      endsAt: DateTime.now().add(const Duration(days: 19, hours: 5)),
      rating: rating,
      best: 1061,
      wins: 7,
      losses: 3,
      defWins: 4,
      defLosses: 2,
      rank: 3,
      attemptsLeft: 5,
      unseen: 0,
      rewardReady: reward,
      hasDefense: defense,
    );

void main() {
  setUp(() {
    kSpeciesDefs['tidelord'] = _species('tidelord', CreatureElement.water);
    kSpeciesDefs['blazeling'] = _species('blazeling', CreatureElement.fire);
    kSpeciesDefs['droplet'] = _species('droplet', CreatureElement.water);
  });

  testWidgets('arena pages', (t) async {
    final now = DateTime.now();
    final seed = ArenaSeed(
      status: _status(),
      defense: _team(5),
      opponents: [
        ArenaOpponent(userId: 'a', name: 'Mira', rating: 1051, power: 840, snapshot: _team(6), seed: 0, level: 1),
        ArenaOpponent(userId: 'b', name: 'Kasimir', rating: 1012, power: 610, snapshot: _team(3), seed: 0, level: 1),
        const ArenaOpponent(userId: null, name: 'Wanderer', rating: 1043, power: 0, snapshot: null, seed: 5, level: 10),
      ],
      history: [
        ArenaLogEntry(attackerId: 'x', defenderId: 'me', attackerName: 'Tobi', defenderName: 'Boddy', attackerWon: true, delta: 14, seen: false, at: now.subtract(const Duration(minutes: 40))),
        ArenaLogEntry(attackerId: 'me', defenderId: 'a', attackerName: 'Boddy', defenderName: 'Mira', attackerWon: true, delta: 13, seen: true, at: now.subtract(const Duration(hours: 5))),
        ArenaLogEntry(attackerId: 'me', defenderId: null, attackerName: 'Boddy', defenderName: 'Wanderer', attackerWon: false, delta: -12, seen: true, at: now.subtract(const Duration(days: 1))),
        ArenaLogEntry(attackerId: 'y', defenderId: 'me', attackerName: 'Fenja', defenderName: 'Boddy', attackerWon: false, delta: 9, seen: true, at: now.subtract(const Duration(days: 2))),
      ],
      board: const [
        ArenaBoardRow('a', 'Mira', 1301, 30, 9, 1),
        ArenaBoardRow('b', 'Kasimir', 1190, 14, 7, 2),
        ArenaBoardRow('me', 'Boddy', 1043, 11, 5, 3),
        ArenaBoardRow('c', 'Fenja', 1002, 6, 6, 4),
      ],
    );
    await shoot(t, 'arena_top', SocialScreen(controller: _Fake()..loading = false, startPane: 'arena', arenaSeed: seed));
    await shoot(
      t,
      'arena_empty',
      SocialScreen(
        controller: _Fake()..loading = false,
        startPane: 'arena',
        arenaSeed: ArenaSeed(status: _status(defense: false, reward: true)),
      ),
    );
  });
}
