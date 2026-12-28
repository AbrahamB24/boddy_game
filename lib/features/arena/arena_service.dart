import 'dart:math' as math;

import 'package:flutter/foundation.dart';

import '../../core/supabase/supabase_client.dart';
import '../creatures/models/combatant.dart';
import '../creatures/models/creature_enums.dart';
import '../creatures/models/creature_instance.dart';
import '../creatures/models/species_def.dart';
import '../creatures/services/creature_power.dart';
import '../creatures/services/creatures_controller.dart';
import '../creatures/services/pvp_combatant_snapshot.dart';
import '../settlement/settlement_controller.dart';

/// The Arena (migration 0093): asynchronous duels against other players'
/// DEFENCE TEAMS. A defence is a frozen snapshot of up to six of your monsters;
/// anyone may fight it any time (the AI plays it), and you read who did in the
/// log. The rating belongs to a season of 28 days; at its end the league pays
/// gold once.
///
/// Why this exists next to the live duels: those need both players online at
/// once and are friends-only, so with a small player base they mostly sit idle.
/// Here a fight is always available — and when there are fewer than three real
/// defenders near your rating, [ArenaService.opponents] tops the list up with
/// wanderers (generated teams) so the page is never empty.

/// How many monsters a defence (and an attack) may hold.
const int kArenaTeamSize = 6;

/// Attacks a day; the server counts them (0093), this is for the label.
const int kArenaAttemptsPerDay = 8;

/// The five leagues, lowest first. Thresholds match `arena_claim` in 0093.
// No "Gold" league: it would read as the currency ("57 to Gold · 200 gold").
const List<String> kArenaLeagues = [
  'Bronze',
  'Silver',
  'Jade',
  'Sapphire',
  'Diamond',
];
const List<int> kArenaLeagueFloor = [0, 1000, 1100, 1200, 1300];
const List<int> kArenaLeagueGold = [100, 200, 350, 500, 800];

int arenaLeagueIndex(int rating) {
  for (var i = kArenaLeagueFloor.length - 1; i > 0; i--) {
    if (rating >= kArenaLeagueFloor[i]) return i;
  }
  return 0;
}

/// Rating points per wanderer level above the attacker's own (balancing §15,
/// 2026-12-25). Without it a wanderer stood at the attacker's level whatever
/// the rating, and a six-monster team beat four of them 91–97 % of the time:
/// +86 rating a day from bots alone, Diamond in under four days without ever
/// meeting a player. With the rise the bots stop paying around the rating
/// where they win half of the fights (Bronze–Silver, measured) — the
/// leagues above take real defences.
const int kArenaWandererRatingPerLevel = 40;

/// The level of a wanderer for an attacker whose best monsters stand at
/// [baseLevel], at [rating]: one level more per [kArenaWandererRatingPerLevel]
/// above 1000, one less below (at most 4 under, 12 over).
int arenaWandererLevel(int baseLevel, int rating) {
  final off = ((rating - 1000) / kArenaWandererRatingPerLevel).round().clamp(
    -4,
    12,
  );
  return math.max(1, baseLevel + off);
}

/// How many monsters a wanderer fields: as many as the attacker can bring
/// (at most [kArenaTeamSize]). A fixed four was 3-vs-4 for a small collection
/// (30 % win at equal level) and 6-vs-4 for a full one (97 %).
int arenaWandererSize(int collectionSize) =>
    collectionSize.clamp(1, kArenaTeamSize);

/// The attacker's reference level: the mean of the [size] highest levels in
/// [levels] (1 for an empty collection).
int arenaBaseLevel(List<int> levels, int size) {
  if (levels.isEmpty) return 1;
  final top = ([...levels]..sort((a, b) => b.compareTo(a))).take(size);
  return (top.fold<int>(0, (s, l) => s + l) / top.length).round();
}

/// What a win would add and a loss would cost at these two ratings — the same
/// Elo step as `arena_begin` (K 24, at least 3), so the page can promise it.
({int win, int loss}) arenaStakes(int mine, int theirs) {
  final e = 1 / (1 + math.pow(10, (theirs - mine) / 400.0));
  return (
    win: math.max(3, (24 * (1 - e)).round()),
    loss: math.max(3, (24 * e).round()),
  );
}

class ArenaStatus {
  final int season;
  final DateTime endsAt;
  final int rating;
  final int best;
  final int wins;
  final int losses;
  final int defWins;
  final int defLosses;
  final int rank;
  final int attemptsLeft;
  final int unseen;
  final bool rewardReady;
  final bool hasDefense;

  const ArenaStatus({
    required this.season,
    required this.endsAt,
    required this.rating,
    required this.best,
    required this.wins,
    required this.losses,
    required this.defWins,
    required this.defLosses,
    required this.rank,
    required this.attemptsLeft,
    required this.unseen,
    required this.rewardReady,
    required this.hasDefense,
  });

  factory ArenaStatus.fromMap(Map<String, dynamic> m) => ArenaStatus(
    season: (m['season'] as num).toInt(),
    endsAt: DateTime.parse(m['ends_at'] as String).toLocal(),
    rating: (m['rating'] as num).toInt(),
    best: (m['best'] as num).toInt(),
    wins: (m['wins'] as num).toInt(),
    losses: (m['losses'] as num).toInt(),
    defWins: (m['def_wins'] as num).toInt(),
    defLosses: (m['def_losses'] as num).toInt(),
    rank: (m['rank'] as num).toInt(),
    attemptsLeft: (m['attempts_left'] as num).toInt(),
    unseen: (m['unseen'] as num).toInt(),
    rewardReady: m['reward_ready'] as bool,
    hasDefense: m['has_defense'] as bool,
  );

  /// What the Social tab's badge counts: attacks I have not read, plus the
  /// season reward waiting.
  int get attention => unseen + (rewardReady ? 1 : 0);
}

/// One opponent on the list: a real player's defence or a wanderer.
class ArenaOpponent {
  /// Null for a wanderer.
  final String? userId;
  final String name;
  final int rating;
  final int power;

  /// The frozen team as JSON (a player) — or null for a wanderer, whose team
  /// [_build] regenerates from [seed].
  final List<Map<String, dynamic>>? snapshot;
  final int seed;
  final int level;

  /// How many monsters a wanderer fields (see [arenaWandererSize]).
  final int size;

  const ArenaOpponent({
    required this.userId,
    required this.name,
    required this.rating,
    required this.power,
    required this.snapshot,
    required this.seed,
    required this.level,
    this.size = 4,
  });

  bool get isWanderer => userId == null;

  /// A FRESH team every call: a battle works on these very objects (HP, status,
  /// AP), so one fight must never see the leftovers of the last.
  List<Combatant> team() {
    final snap = snapshot;
    if (snap != null) {
      return [
        for (final j in snap) combatantFromSnapshot(j, isPlayerSide: false),
      ];
    }
    final rng = math.Random(seed);
    final pool = [
      for (final s in kSpeciesDefs.values)
        if (s.rarity != CreatureRarity.legendary) s,
    ]..sort((a, b) => a.id.compareTo(b.id));
    if (pool.isEmpty) return const [];
    // Built exactly like a player's defence (balance run 2026-12-25): a
    // collection monster with genes, the stat bumps of every evolution it has
    // passed and its starting kit, frozen through [ArenaService.snapshotDefense].
    // It used to be a wild (Combatant.fromSpecies) with the wild handicap
    // taken off — but a wild also has no evolution bumps, so from the first
    // evolution on a wanderer was weaker than the same monster in a
    // collection (6v6 at equal level Lv 10: 80 % for the attacker, against
    // 54 % for a real defence).
    final mons = <CreatureInstance>[];
    final used = <String>{};
    var guard = 0;
    while (mons.length < size && guard++ < 60) {
      final s = pool[rng.nextInt(pool.length)];
      if (!used.add(s.id)) continue;
      mons.add(
        wandererMonster(
          s,
          math.max(1, level + rng.nextInt(3) - 1),
          rng,
          id: 'wanderer_${mons.length}',
        ),
      );
    }
    return [
      for (final j in ArenaService.snapshotDefense(mons))
        combatantFromSnapshot(j, isPlayerSide: false),
    ];
  }
}

/// A generated collection monster for a wanderer: rolled genes, the stat
/// bumps of every evolution passed by [level], and the starting kit.
CreatureInstance wandererMonster(
  SpeciesDef s,
  int level,
  math.Random rng, {
  required String id,
}) {
  final stage = level >= s.evoLevel2 ? 2 : (level >= s.evoLevel1 ? 1 : 0);
  final c = CreatureInstance(
    id: id,
    userId: '',
    speciesId: s.id,
    gender: rng.nextBool() ? CreatureGender.male : CreatureGender.female,
    level: level,
    stage: stage,
    statBase: CreatureInstance.rollBaseGenes(s, rng),
    statSlope: CreatureInstance.rollSlopeGenes(s, rng),
  );
  for (var k = 0; k < stage; k++) {
    for (final stat in CreatureStat.values) {
      c.statBase[stat] =
          (c.statBase[stat] ?? 0) + s.statCurve(stat).evolutionBonus(k);
    }
  }
  c.backfillAbilities();
  return c;
}

class ArenaLogEntry {
  final String attackerId;
  final String? defenderId;
  final String attackerName;
  final String defenderName;
  final bool attackerWon;
  final int delta;
  final bool seen;
  final DateTime at;

  const ArenaLogEntry({
    required this.attackerId,
    required this.defenderId,
    required this.attackerName,
    required this.defenderName,
    required this.attackerWon,
    required this.delta,
    required this.seen,
    required this.at,
  });
}

class ArenaBoardRow {
  final String userId;
  final String name;
  final int rating;
  final int wins;
  final int losses;
  final int rank;

  const ArenaBoardRow(
    this.userId,
    this.name,
    this.rating,
    this.wins,
    this.losses,
    this.rank,
  );
}

/// A fight begun on the server: its id, and what it was worth.
class ArenaFight {
  final String logId;
  final int winGain;
  final int lossCost;
  const ArenaFight(this.logId, this.winGain, this.lossCost);
}

/// Server calls for the Arena. Every call that can fail for a reason the player
/// should read throws an [ArenaError] with that reason in plain words.
class ArenaError implements Exception {
  final String message;
  const ArenaError(this.message);
  @override
  String toString() => message;
}

class ArenaService {
  ArenaService._();

  static String get _myId => supabase.auth.currentUser!.id;

  static Future<ArenaStatus?> status() async {
    try {
      final rows = await supabase.rpc('arena_status') as List;
      if (rows.isEmpty) return null;
      return ArenaStatus.fromMap((rows.first as Map).cast<String, dynamic>());
    } catch (e) {
      debugPrint('[Arena] status failed: $e');
      return null;
    }
  }

  /// My stored defence team, as the JSON it was saved with (empty = none).
  static Future<List<Map<String, dynamic>>> myDefense() async {
    try {
      final row = await supabase
          .from('arena_defense')
          .select('team')
          .eq('user_id', _myId)
          .maybeSingle();
      if (row == null) return const [];
      return [
        for (final j in (row['team'] as List).cast<Map>())
          j.cast<String, dynamic>(),
      ];
    } catch (e) {
      debugPrint('[Arena] defense failed: $e');
      return const [];
    }
  }

  /// The snapshot of [team] a defence is made of: full health, nobody's
  /// instance id (an attacker must never be able to reach into the owner's
  /// collection through it).
  static List<Map<String, dynamic>> snapshotDefense(
    List<CreatureInstance> team,
  ) => [
    for (var i = 0; i < team.length; i++)
      () {
        final c = Combatant.fromInstance(team[i], isPlayerSide: false);
        return {
          ...combatantSnapshot(c),
          'id': 'ghost_$i',
          'instanceId': null,
          'hp': c.maxHp,
        };
      }(),
  ];

  static Future<void> setDefense(List<CreatureInstance> team) async {
    if (team.isEmpty) throw const ArenaError('Pick at least one monster.');
    final power = team.fold<int>(0, (s, c) => s + totalPower(c));
    try {
      await supabase.rpc(
        'arena_set_defense',
        params: {'p_team': snapshotDefense(team), 'p_power': power},
      );
    } catch (e) {
      debugPrint('[Arena] set defense failed: $e');
      throw const ArenaError('The defence could not be saved. Try again.');
    }
  }

  /// Up to three opponents near my rating; topped up with wanderers to three
  /// so there is always something to fight.
  static Future<List<ArenaOpponent>> opponents(int myRating) async {
    final out = <ArenaOpponent>[];
    try {
      final rows = await supabase.rpc('arena_opponents') as List;
      for (final r in rows.cast<Map<String, dynamic>>()) {
        out.add(
          ArenaOpponent(
            userId: r['user_id'] as String,
            name: r['name'] as String,
            rating: (r['rating'] as num).toInt(),
            power: (r['power'] as num).toInt(),
            snapshot: [
              for (final j in (r['team'] as List).cast<Map>())
                j.cast<String, dynamic>(),
            ],
            seed: 0,
            level: 1,
          ),
        );
      }
    } catch (e) {
      debugPrint('[Arena] opponents failed: $e');
    }
    // A wanderer fields as many monsters as I can bring, at the level of my
    // best ones plus the rise for my rating (see [arenaWandererLevel]); the
    // seed is the day and the slot, so the list holds still while the page
    // is open and changes tomorrow.
    final levels = [for (final c in CreaturesController().creatures) c.level];
    final size = arenaWandererSize(levels.length);
    final level = arenaWandererLevel(arenaBaseLevel(levels, size), myRating);
    final day = DateTime.now().difference(DateTime(2026)).inDays;
    var slot = 0;
    while (out.length < 3) {
      out.add(
        ArenaOpponent(
          userId: null,
          name: const ['Wanderer', 'Drifter', 'Rover'][slot % 3],
          // arena_begin books a wanderer at MY rating (p_defender null ->
          // rd = ra), so the list must show that too; a ±30 here promised
          // stakes the server never paid.
          rating: myRating,
          power: 0,
          snapshot: null,
          seed: day * 31 + slot * 7 + _myId.hashCode,
          level: level,
          size: size,
        ),
      );
      slot++;
    }
    return out;
  }

  static Future<ArenaFight> begin(ArenaOpponent o) async {
    try {
      final rows =
          await supabase.rpc('arena_begin', params: {'p_defender': o.userId})
              as List;
      final r = (rows.first as Map).cast<String, dynamic>();
      return ArenaFight(
        r['log_id'] as String,
        (r['win_gain'] as num).toInt(),
        (r['loss_cost'] as num).toInt(),
      );
    } catch (e) {
      final s = e.toString();
      if (s.contains('no_attempts')) {
        throw const ArenaError(
          'No attacks left today ($kArenaAttemptsPerDay a day).',
        );
      }
      if (s.contains('no_defense')) {
        throw const ArenaError('That player has taken the defence down.');
      }
      debugPrint('[Arena] begin failed: $e');
      throw const ArenaError('The fight could not be started. Try again.');
    }
  }

  /// A won fight is the only one that needs telling: the loss was booked when
  /// the fight began, so quitting counts as a defeat.
  static Future<void> reportWin(String logId) async {
    try {
      await supabase.rpc('arena_report_win', params: {'p_log': logId});
    } catch (e) {
      debugPrint('[Arena] report win failed: $e');
    }
  }

  static Future<void> reportLoss(String logId) async {
    try {
      await supabase.rpc('arena_report_loss', params: {'p_log': logId});
    } catch (_) {}
  }

  static Future<List<ArenaLogEntry>> history() async {
    try {
      final rows = await supabase.rpc('arena_history') as List;
      return [
        for (final r in rows.cast<Map<String, dynamic>>())
          ArenaLogEntry(
            attackerId: r['attacker_id'] as String,
            defenderId: r['defender_id'] as String?,
            attackerName: r['attacker_name'] as String,
            defenderName: r['defender_name'] as String,
            attackerWon: r['attacker_won'] as bool,
            delta: (r['delta'] as num).toInt(),
            seen: r['seen'] as bool,
            at: DateTime.parse(r['created_at'] as String).toLocal(),
          ),
      ];
    } catch (e) {
      debugPrint('[Arena] history failed: $e');
      return const [];
    }
  }

  static Future<void> markSeen() async {
    try {
      await supabase.rpc('arena_mark_seen');
    } catch (_) {}
  }

  static Future<List<ArenaBoardRow>> board() async {
    try {
      final rows = await supabase.rpc('arena_board') as List;
      return [
        for (final r in rows.cast<Map<String, dynamic>>())
          ArenaBoardRow(
            r['user_id'] as String,
            r['name'] as String,
            (r['rating'] as num).toInt(),
            (r['wins'] as num).toInt(),
            (r['losses'] as num).toInt(),
            (r['rank'] as num).toInt(),
          ),
      ];
    } catch (e) {
      debugPrint('[Arena] board failed: $e');
      return const [];
    }
  }

  /// Collects the gold of every finished season. Returns (gold, league index);
  /// gold 0 when nothing was due or the call failed.
  static Future<({int gold, int league})> claim() async {
    try {
      final rows = await supabase.rpc('arena_claim') as List;
      final r = (rows.first as Map).cast<String, dynamic>();
      final gold = (r['gold'] as num).toInt();
      final league = (r['league'] as num).toInt();
      if (gold > 0) {
        await SettlementController().grantResources({
          'gold': gold.toDouble(),
        }, refund: true);
      }
      return (gold: gold, league: league);
    } catch (e) {
      debugPrint('[Arena] claim failed: $e');
      return (gold: 0, league: 0);
    }
  }
}
