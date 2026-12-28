import 'package:boddygame/features/arena/arena_pane.dart';
import 'package:boddygame/features/arena/arena_service.dart';
import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/guild/guild_boss.dart';
import 'package:boddygame/features/guild/guild_crest.dart';
import 'package:boddygame/features/guild/guild_help.dart';
import 'package:boddygame/features/guild/guild_models.dart';
import 'package:boddygame/features/guild/guild_quests.dart';
import 'package:boddygame/features/guild/guild_screen.dart';
import 'package:boddygame/features/guild/guild_studs.dart';
import 'package:boddygame/features/guild/guild_tower.dart';
import 'package:boddygame/features/social/social_controller.dart';

/// Seeded data for the Arena tab and the Guild pages, so the responsive smoke
/// test can draw them without a server (UI pass 2026-12-25).

class SmokeSocialController extends SocialController {
  @override
  String get myId => 'me';
  @override
  Future<void> load() async {}
  @override
  Future<void> refreshThreads() async {}
  @override
  Future<void> refreshPvp() async {}
}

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
    _ghost(i, ['tidelord', 'blazeling', 'frostpup'][i % 3], CreatureElement.values[i % 3], 12 + i),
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

ArenaSeed smokeArenaSeed({bool empty = false}) {
  if (empty) return ArenaSeed(status: _status(defense: false, reward: true));
  final now = DateTime.now();
  return ArenaSeed(
    status: _status(),
    defense: _team(5),
    opponents: [
      ArenaOpponent(userId: 'a', name: 'Sir Reginald Featherstonehaugh III', rating: 1051, power: 840, snapshot: _team(6), seed: 0, level: 1),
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
}

final _now = DateTime.now();

Guild _guild({int members = 37}) => Guild(
  id: 'g1',
  name: 'The Nightowls of the Long Evening',
  description: 'Calm evenings, tower runs at 9pm',
  crest: const GuildCrest(shape: 0, pattern: 4, symbol: 1, c1: 5, c2: 2, c3: 2),
  isOpen: false,
  leaderId: 'edda',
  level: 4,
  points: 620,
  memberCount: members,
);

GuildMember _m(String id, String name, GuildRole r, int days) => GuildMember(
  userId: id,
  name: name,
  role: r,
  joinedAt: _now.subtract(Duration(days: days)),
);

/// Leader view, so the Requests and Manage tabs exist too.
GuildSeed smokeGuildSeed(String tab) => GuildSeed(
  myId: 'edda',
  guild: _guild(),
  members: [
    _m('edda', 'Edda', GuildRole.leader, 120),
    _m('mira', 'Mira', GuildRole.officer, 95),
    _m('tobi', 'Tobi', GuildRole.officer, 70),
    _m('me', 'Sir Reginald Featherstonehaugh III', GuildRole.member, 40),
    _m('kas', 'Kasimir', GuildRole.member, 30),
    _m('fenja', 'Fenja', GuildRole.member, 4),
  ],
  tab: tab,
  requests: [
    GuildRequest(userId: 'bex', name: 'Bex', createdAt: _now.subtract(const Duration(hours: 2))),
    GuildRequest(userId: 'an', name: 'Anouk', createdAt: _now.subtract(const Duration(days: 1))),
  ],
  daily: const [
    GuildDailyQuest(kind: 'helps', goal: 3, progress: 2, reward: 2, paid: false),
    GuildDailyQuest(kind: 'wins', goal: 2, progress: 2, reward: 2, paid: true),
    GuildDailyQuest(kind: 'tower', goal: 1, progress: 0, reward: 1, paid: false),
  ],
  quests: const [
    GuildQuest(kind: 'helps', goal: 40, progress: 27, rewarded: false),
    GuildQuest(kind: 'wins', goal: 5, progress: 5, rewarded: true),
  ],
  chat: [
    GuildMessage(id: '1', senderId: 'edda', body: 'Boss resets tonight, three tries each!', createdAt: _now),
    GuildMessage(id: '2', senderId: 'tobi', body: 'On it. Anyone want a quick tower run?', createdAt: _now),
    GuildMessage(id: '3', senderId: 'mira', body: 'Count me in, give me 5 minutes', createdAt: _now),
  ],
  tower: const TowerState(floor: 14, best: 17, weekFloors: 14, marks: 7, nextMarkSecs: 2040),
  towerBoard: const [
    TowerRow('Mira', 31, 31),
    TowerRow('Tobi', 26, 26),
    TowerRow('Kasimir', 19, 19),
    TowerRow('Edda', 14, 14),
  ],
  boss: GuildBossState(
    speciesId: 'blazeling',
    level: 18,
    maxHp: 1000,
    damage: 380,
    defeated: false,
    myDamage: 96,
    attemptsLeft: 2,
    endsAt: _now.add(const Duration(days: 3, hours: 4)),
  ),
  bossBoard: const [
    BossDamageRow('Mira', 212),
    BossDamageRow('Tobi', 188),
    BossDamageRow('Edda', 140),
  ],
  ranking: [
    RankedGuild(rank: 1, id: 'a', name: 'Red Hearth', crest: const GuildCrest(shape: 2, pattern: 5, symbol: 5, c1: 0, c2: 2), level: 7, points: 4410, members: 50),
    RankedGuild(rank: 2, id: 'b', name: 'Tidecallers', crest: const GuildCrest(shape: 3, pattern: 2, symbol: 7, c1: 6, c2: 8), level: 6, points: 3980, members: 44),
    RankedGuild(rank: 3, id: 'g1', name: 'The Nightowls of the Long Evening', crest: const GuildCrest(), level: 4, points: 620, members: 37),
  ],
  browse: [
    _guild(),
    Guild(id: 'x', name: 'Red Hearth', description: 'Breeders. Top 3 for six weeks', crest: const GuildCrest(shape: 2, pattern: 5, symbol: 5, c1: 0, c2: 2), isOpen: true, leaderId: 'q', level: 7, points: 100, memberCount: 50),
  ],
);

GuildSeed smokeNoGuildSeed() =>
    GuildSeed(myId: 'me', browse: smokeGuildSeed('overview').browse);

const smokeCreateGuildSeed = GuildSeed(myId: 'me', creating: true);

/// The guild's shared boards the pages read from singletons.
void seedGuildSingletons() {
  GuildHelp.instance.open = [
    GuildHelpRequest(id: '1', requesterName: 'Kasimir', kind: GuildHelpKind.build, label: 'Quarry to Level 3', helps: 2, expiresAt: _now.add(const Duration(hours: 2))),
    GuildHelpRequest(id: '3', requesterName: 'Mira', kind: GuildHelpKind.heal, label: 'Healing Hut · 3 monsters', helps: 1, expiresAt: _now.add(const Duration(minutes: 40))),
  ];
  GuildStuds.instance.board = [
    StudListing(id: 's1', ownerId: 'tobi', ownerName: 'Tobi', creatureId: 'c1', speciesId: 'x', name: 'Cinder', gender: CreatureGender.male, level: 22, rarity: CreatureRarity.rare, base: const {}, slope: const {}, readyAt: _now, fee: 120),
  ];
  GuildStuds.instance.limit = 3;
  GuildStuds.instance.used = 1;
}
