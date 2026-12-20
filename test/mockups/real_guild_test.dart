import 'package:flutter/material.dart' hide Text;
import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/guild/guild_boss.dart';
import 'package:boddygame/features/guild/guild_crest.dart';
import 'package:boddygame/features/guild/guild_help.dart';
import 'package:boddygame/features/guild/guild_models.dart';
import 'package:boddygame/features/guild/guild_quests.dart';
import 'package:boddygame/features/guild/guild_screen.dart';
import 'package:boddygame/features/guild/guild_studs.dart';
import 'package:boddygame/features/guild/guild_tower.dart';

import 'shot.dart';

// The REAL GuildScreen, drawn from seeded data, one picture per page.

final _now = DateTime.now();

Guild _guild({int members = 37}) => Guild(
  id: 'g1',
  name: 'Nightowls',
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

final _members = [
  _m('edda', 'Edda', GuildRole.leader, 120),
  _m('mira', 'Mira', GuildRole.officer, 95),
  _m('tobi', 'Tobi', GuildRole.officer, 70),
  _m('me', 'Boddy', GuildRole.member, 40),
  _m('kas', 'Kasimir', GuildRole.member, 30),
  _m('fenja', 'Fenja', GuildRole.member, 4),
];

GuildSeed _seed(String tab, {GuildRole? role}) => GuildSeed(
  myId: role == GuildRole.leader ? 'edda' : 'edda',
  guild: _guild(),
  members: _members,
  tab: tab,
  requests: [
    GuildRequest(userId: 'bex', name: 'Bex', createdAt: _now.subtract(const Duration(hours: 2))),
    GuildRequest(userId: 'an', name: 'Anouk', createdAt: _now.subtract(const Duration(days: 1))),
    GuildRequest(userId: 'ju', name: 'Juno', createdAt: _now.subtract(const Duration(days: 2))),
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
    GuildMessage(id: '4', senderId: 'edda', body: 'Great, see you there', createdAt: _now),
  ],
  tower: const TowerState(floor: 14, best: 17, weekFloors: 14, marks: 7, nextMarkSecs: 2040),
  towerBoard: const [
    TowerRow('Mira', 31, 31),
    TowerRow('Tobi', 26, 26),
    TowerRow('Kasimir', 19, 19),
    TowerRow('Edda', 14, 14),
    TowerRow('Fenja', 9, 9),
  ],
  boss: GuildBossState(
    speciesId: 'dragon',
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
    BossDamageRow('Kasimir', 71),
  ],
  ranking: [
    RankedGuild(rank: 1, id: 'a', name: 'Red Hearth', crest: const GuildCrest(shape: 2, pattern: 5, symbol: 5, c1: 0, c2: 2), level: 7, points: 4410, members: 50),
    RankedGuild(rank: 2, id: 'b', name: 'Tidecallers', crest: const GuildCrest(shape: 3, pattern: 2, symbol: 7, c1: 6, c2: 8), level: 6, points: 3980, members: 44),
    RankedGuild(rank: 3, id: 'c', name: 'Moss & Stone', crest: const GuildCrest(shape: 1, pattern: 7, symbol: 3, c1: 3, c2: 9), level: 6, points: 3120, members: 31),
    RankedGuild(rank: 4, id: 'g1', name: 'Nightowls', crest: const GuildCrest(), level: 4, points: 620, members: 37),
  ],
  browse: [
    _guild(),
    Guild(id: 'x', name: 'Red Hearth', description: 'Breeders. Top 3 for six weeks', crest: const GuildCrest(shape: 2, pattern: 5, symbol: 5, c1: 0, c2: 2), isOpen: true, leaderId: 'q', level: 7, points: 100, memberCount: 50),
    Guild(id: 'y', name: 'Moss & Stone', description: 'New and friendly — all welcome', crest: const GuildCrest(shape: 1, pattern: 7, symbol: 3, c1: 3, c2: 9), isOpen: false, leaderId: 'q', level: 2, points: 100, memberCount: 12),
  ],
);

void main() {
  testWidgets('real guild pages', (t) async {
    GuildHelp.instance.open = [
      GuildHelpRequest(id: '1', requesterName: 'Kasimir', kind: GuildHelpKind.build, label: 'Quarry to Level 3', helps: 2, expiresAt: _now.add(const Duration(hours: 2))),
      GuildHelpRequest(id: '2', requesterName: 'Tobi', kind: GuildHelpKind.breed, label: 'Breeding Flare + Gale', helps: 4, expiresAt: _now.add(const Duration(hours: 5))),
      GuildHelpRequest(id: '3', requesterName: 'Mira', kind: GuildHelpKind.heal, label: 'Healing Hut · 3 monsters', helps: 1, expiresAt: _now.add(const Duration(minutes: 40))),
    ];
    GuildStuds.instance.board = [
      StudListing(id: 's1', ownerId: 'tobi', ownerName: 'Tobi', creatureId: 'c1', speciesId: 'x', name: 'Cinder', gender: CreatureGender.male, level: 22, rarity: CreatureRarity.rare, base: const {}, slope: const {}, readyAt: _now, fee: 120),
      StudListing(id: 's2', ownerId: 'kas', ownerName: 'Kasimir', creatureId: 'c2', speciesId: 'x', name: 'Tidy', gender: CreatureGender.female, level: 19, rarity: CreatureRarity.common, base: const {}, slope: const {}, readyAt: _now.add(const Duration(hours: 2)), fee: 90),
    ];
    GuildStuds.instance.limit = 3;
    GuildStuds.instance.used = 1;
    for (final tab in ['overview', 'tower', 'members', 'chat', 'help', 'board', 'boss', 'ranking', 'requests', 'manage']) {
      await shoot(t, 'real_g_$tab', GuildScreen(seed: _seed(tab)));
    }
    await shoot(t, 'real_g_nogang', GuildScreen(seed: GuildSeed(myId: 'me', browse: _seed('overview').browse)));
    await shoot(t, 'real_g_found', const GuildScreen(seed: GuildSeed(myId: 'me', creating: true)));
  });
}
