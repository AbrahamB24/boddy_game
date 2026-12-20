import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../../core/supabase/supabase_client.dart';
import '../creatures/battle_prep_screen.dart';
import '../creatures/battle_screen.dart';
import '../creatures/models/combatant.dart';
import '../creatures/models/creature_enums.dart';
import '../creatures/models/creature_instance.dart';
import '../creatures/models/species_def.dart';
import '../creatures/models/xp_balance.dart' show kGuildTowerXpFactor;
import '../creatures/services/combat_engine.dart'
    show CombatEngine, CombatOutcome;
import '../creatures/services/overworld_path.dart'
    show enemyCountForBattle, kBossLevelBonus;
import '../settlement/settlement_controller.dart';
import 'guild_service.dart';

// The guild tower (migration 0075): an endless ladder of fights for guild
// members, paid for with guild MARKS (1 per fight; they come back 1 per hour,
// up to 12, and from the daily quests) instead of steps. Why it exists: the 20
// campaign fights run out fast and everything else needs walking.
//
// A floor is a pure function of its number — the same foes on every device —
// so nothing about the enemies is stored. The server only keeps how far each
// member has climbed and the marks (it spends the mark when a fight BEGINS, so
// closing the app mid-fight does not give a free retry).

/// Every so many floors is a boss: one stronger monster, three times the XP.
const int kTowerBossEvery = 10;

/// Level of floor 1. Two floors per level from there, so the tower walks away
/// from a team at the era's level cap on its own: floor 11 is level 10, floor
/// 21 is level 15. The cap stops everyone, and the next era lets them go on.
const int kTowerBaseLevel = 5;

/// Marks a fight costs.
const int kTowerFightMarks = 1;

/// Marks the passive income stops filling at (mirrors `_marks_sync`).
const int kMarksCap = 12;

bool isTowerBossFloor(int floor) => floor > 0 && floor % kTowerBossEvery == 0;

int towerEnemyLevel(int floor) {
  final f = floor < 1 ? 1 : floor;
  final base = kTowerBaseLevel + (f - 1) ~/ 2;
  return isTowerBossFloor(f) ? base + kBossLevelBonus : base;
}

/// The foes of [floor]. Reproducible: seeded by the floor number, drawn from
/// every non-legendary species. Never more than the player's own party minus
/// one (the campaign's rule: you always outnumber), nor than the field holds.
List<Combatant> buildTowerFloor(int floor, {int partyCap = 1}) {
  final pool =
      kSpeciesDefs.values
          .where((s) => s.rarity != CreatureRarity.legendary)
          .toList()
        ..sort((a, b) => a.id.compareTo(b.id));
  if (pool.isEmpty) return const [];
  final rng = math.Random(floor * 7919 + 13);
  final boss = isTowerBossFloor(floor);
  final count = boss
      ? 1
      : math
            .min(enemyCountForBattle(floor), (partyCap - 1).clamp(1, 6))
            .clamp(1, CombatEngine.kFieldSlots);
  final level = towerEnemyLevel(floor);
  return [
    for (var i = 0; i < count; i++)
      Combatant.fromSpecies(
        pool[rng.nextInt(pool.length)],
        level: level,
        id: 'tower_f${floor}_$i',
        isBoss: boss,
        rng: rng,
      ),
  ];
}

class TowerState {
  /// The next floor to fight.
  final int floor;

  /// The highest floor cleared so far (0 = none).
  final int best;

  /// Floors cleared this week.
  final int weekFloors;
  final int marks;

  /// Seconds until the next passive mark; 0 when the pot is full.
  final int nextMarkSecs;

  const TowerState({
    required this.floor,
    required this.best,
    required this.weekFloors,
    required this.marks,
    required this.nextMarkSecs,
  });
}

class TowerRow {
  final String name;
  final int weekFloors;
  final int floor;
  const TowerRow(this.name, this.weekFloors, this.floor);
}

class GuildTower {
  GuildTower._();

  static Future<TowerState?> state() async {
    try {
      final rows = await supabase.rpc('guild_tower_state') as List;
      if (rows.isEmpty) return null;
      final r = (rows.first as Map).cast<String, dynamic>();
      return TowerState(
        floor: (r['floor'] as num).toInt(),
        best: (r['best'] as num).toInt(),
        weekFloors: (r['week_floors'] as num).toInt(),
        marks: (r['marks'] as num).toInt(),
        nextMarkSecs: (r['next_mark_secs'] as num).toInt(),
      );
    } catch (e) {
      debugPrint('[GuildTower] load failed: $e');
      return null;
    }
  }

  static Future<List<TowerRow>> board() async {
    try {
      final rows = await supabase.rpc('guild_tower_board') as List;
      return [
        for (final r in rows.cast<Map<String, dynamic>>())
          TowerRow(
            r['name'] as String,
            (r['week_floors'] as num).toInt(),
            (r['floor'] as num).toInt(),
          ),
      ];
    } catch (_) {
      return const [];
    }
  }

  /// Gold and marks for the weeks that are over (paid once). The marks are
  /// added by the database; the gold is granted here. Returns (gold, marks).
  static Future<({int gold, int marks})> claim() async {
    try {
      final rows = await supabase.rpc('guild_tower_claim') as List;
      if (rows.isEmpty) return (gold: 0, marks: 0);
      final r = (rows.first as Map).cast<String, dynamic>();
      final gold = (r['gold'] as num).toInt();
      final marks = (r['marks'] as num).toInt();
      if (gold > 0) {
        await SettlementController().grantResources({
          'gold': gold.toDouble(),
        }, refund: true);
      }
      return (gold: gold, marks: marks);
    } catch (e) {
      debugPrint('[GuildTower] claim failed: $e');
      return (gold: 0, marks: 0);
    }
  }

  /// The whole fight: pick a team, spend the mark, fight, report. Returns a
  /// short result line, or null when the player backed out before it began.
  static Future<String?> fight(BuildContext context, TowerState s) async {
    final party = SettlementController().partyCap;
    final foes = buildTowerFloor(s.floor, partyCap: party);
    if (foes.isEmpty) return 'No monsters live in the tower yet.';
    final title = 'Guild tower — floor ${s.floor}';
    final team = await Navigator.push<List<CreatureInstance>>(
      context,
      MaterialPageRoute(
        builder: (_) => BattlePrepScreen(
          title: title,
          enemies: foes,
          partySize: party,
          rewards: const [],
          isBoss: isTowerBossFloor(s.floor),
          confirmLabel: 'Climb',
        ),
      ),
    );
    if (team == null || team.isEmpty || !context.mounted) return null;

    try {
      await supabase.rpc('guild_tower_begin');
    } catch (e) {
      if (e.toString().contains('no_marks')) {
        return 'You need a guild mark for every fight.';
      }
      return guildErrorText(e);
    }

    if (!context.mounted) return null;
    final result = await Navigator.push<Object>(
      context,
      MaterialPageRoute(
        builder: (_) => BattleScreen(
          team: team,
          enemies: foes,
          title: title,
          xpFactor: kGuildTowerXpFactor,
        ),
      ),
    );
    final won = result == CombatOutcome.victory;
    try {
      await supabase.rpc('guild_tower_end', params: {'p_won': won});
    } catch (e) {
      debugPrint('[GuildTower] end failed: $e');
      return 'The result could not be sent — the mark is spent.';
    }
    return won
        ? 'Floor ${s.floor} cleared!'
        : 'Floor ${s.floor} still stands. Try again.';
  }
}
