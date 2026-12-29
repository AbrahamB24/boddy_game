import 'package:flutter/material.dart' hide Text;

import '../../core/theme/ui_kit.dart';
import '../../core/theme/voxel_icons.dart';
import '../../core/theme/voxel_kit.dart' show VoxelBar, blockBox;
import '../arena/arena_service.dart';
import '../creatures/models/combatant.dart';
import '../guild/guild_kit.dart';
import '../social/models/pvp_match.dart';
import '../social/widgets/social_kit.dart';

/// Everything the profile's Overview shows, gathered once so the page itself
/// only draws (and a test can hand it in without a server).
class ProfileFigures {
  final ArenaStatus? arena;
  final List<Combatant> defense;
  final PvpStats? pvp;
  final int battlesCleared;
  final int stars;
  final int survivalFloor;
  final int bestiarySeen;
  final int bestiaryTotal;
  final int monsters;
  final int buildings;
  final String? guildName;

  const ProfileFigures({
    this.arena,
    this.defense = const [],
    this.pvp,
    this.battlesCleared = 0,
    this.stars = 0,
    this.survivalFloor = 0,
    this.bestiarySeen = 0,
    this.bestiaryTotal = 0,
    this.monsters = 0,
    this.buildings = 0,
    this.guildName,
  });

  /// Arena fights won, attacking or defending.
  int get arenaWins => (arena?.wins ?? 0) + (arena?.defWins ?? 0);
}

/// One goal with tiers: the page shows the tier you are working on.
class Milestone {
  final String title;
  final IconData icon;
  final int value;
  final List<int> tiers;

  /// What the current value reads as ("12 battles").
  final String unit;

  const Milestone(this.title, this.icon, this.value, this.tiers, this.unit);

  /// Tiers already reached.
  int get reached => tiers.where((t) => value >= t).length;

  bool get done => reached == tiers.length;

  /// The goal being worked towards (the last tier once all are reached).
  int get target => done ? tiers.last : tiers[reached];

  /// Progress within the current tier, 0..1.
  double get fraction {
    if (done) return 1;
    final from = reached == 0 ? 0 : tiers[reached - 1];
    return ((value - from) / (target - from)).clamp(0.0, 1.0);
  }
}

/// The ladders, from what the profile already knows — nothing is stored for
/// them, so they cannot go out of step with the real numbers.
List<Milestone> profileMilestones(ProfileFigures f) => [
  Milestone('Arena', Icons.shield_outlined, f.arenaWins, const [5, 20, 50, 100], 'wins'),
  Milestone('Campaign', Icons.flag_outlined, f.battlesCleared, const [5, 15, 30, 60], 'battles'),
  Milestone('Stars', Icons.star_outline, f.stars, const [10, 30, 60, 120], 'stars'),
  Milestone('Survival', Icons.local_fire_department_outlined, f.survivalFloor, const [5, 10, 20, 40], 'floors'),
  Milestone('Bestiary', Icons.menu_book_outlined, f.bestiarySeen, const [10, 30, 60, 100], 'seen'),
  Milestone('Monsters', Icons.pets_outlined, f.monsters, const [5, 15, 30, 60], 'owned'),
  Milestone('Buildings', Icons.home_work_outlined, f.buildings, const [5, 15, 30, 50], 'built'),
];

/// The profile's first page, built to be read in one look and without
/// scrolling in the 932×430 landscape frame:
///
///  1. three equal key tiles — the season (league, rating, rank, the way to
///     the next league), the Arena record, and duels + guild;
///  2. the seven goals in two columns, each a name, its count, the tiers
///     reached as pips and the progress to the next.
///
/// On a narrow pane (a phone) the tiles wrap to two rows and the goals to one
/// column, and the page scrolls.
class ProfileOverview extends StatelessWidget {
  final ProfileFigures figures;

  const ProfileOverview(this.figures, {super.key});

  static const double _tileH = 84;

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, box) {
      final wide = box.maxWidth >= 500;
      final f = figures;
      return ListView(
        padding: const EdgeInsets.fromLTRB(16, 0, 16, 12),
        children: [
          _tiles(f, wide),
          const SizedBox(height: 12),
          socialSection('Goals'),
          _goals(profileMilestones(f), wide),
        ],
      );
    },
  );

  Widget _tiles(ProfileFigures f, bool wide) {
    final season = _seasonTile(f);
    final arena = _arenaTile(f);
    final social = _socialTile(f);
    // At least [_tileH], taller when the text needs it (larger system text,
    // a long guild name) instead of overflowing (UI pass 2026-12-24).
    if (wide) {
      return ConstrainedBox(
        constraints: const BoxConstraints(minHeight: _tileH),
        child: IntrinsicHeight(
          child: Row(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Expanded(flex: 6, child: season),
            const SizedBox(width: 8),
            Expanded(flex: 3, child: arena),
            const SizedBox(width: 8),
            Expanded(flex: 3, child: social),
          ],
          ),
        ),
      );
    }
    return Column(
      children: [
        ConstrainedBox(
          constraints: const BoxConstraints(minHeight: _tileH),
          child: IntrinsicHeight(child: season),
        ),
        const SizedBox(height: 8),
        ConstrainedBox(
          constraints: const BoxConstraints(minHeight: _tileH),
          child: IntrinsicHeight(
            child: Row(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Expanded(child: arena),
              const SizedBox(width: 8),
              Expanded(child: social),
            ],
            ),
          ),
        ),
      ],
    );
  }

  /// A key tile: a small caps label over its content.
  Widget _tile(String label, Widget child, {Widget? trailing}) => Container(
    padding: const EdgeInsets.fromLTRB(12, 8, 12, 8),
    decoration: raisedTile(),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          children: [
            Expanded(child: microLabel(label)),
            if (trailing != null) trailing,
          ],
        ),
        const SizedBox(height: 4),
        Expanded(child: child),
      ],
    ),
  );

  String _left(DateTime end) {
    final d = end.difference(DateTime.now());
    if (d.isNegative) return 'ending';
    return d.inDays >= 1 ? '${d.inDays} d left' : '${d.inHours} h left';
  }

  Widget _seasonTile(ProfileFigures f) {
    final a = f.arena;
    if (a == null) {
      return _tile(
        'Season',
        Row(
          children: [
            const GameIcon('trophy', size: 34),
            const SizedBox(width: 10),
            Expanded(
              child: gt(
                'Not ranked yet. Fight in the Arena (Social) to join this season.',
                size: 11.5,
                dim: true,
                lines: 3,
              ),
            ),
          ],
        ),
      );
    }
    final lg = arenaLeagueIndex(a.rating);
    final next = lg + 1 < kArenaLeagues.length ? kArenaLeagueFloor[lg + 1] : null;
    final from = kArenaLeagueFloor[lg];
    return _tile(
      '${kArenaLeagues[lg]} league',
      trailing: gt('#${a.rank} · ${_left(a.endsAt)}', size: 10.5, dim: true),
      Row(
        children: [
          const GameIcon('trophy', size: 34),
          const SizedBox(width: 10),
          goldText('${a.rating}', size: 26),
          const SizedBox(width: 14),
          Expanded(
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                VoxelBar(
                  value: next == null ? 1 : ((a.rating - from) / (next - from)).clamp(0.0, 1.0),
                  height: 8,
                  block: 8,
                  color: UiPalette.gold,
                ),
                const SizedBox(height: 4),
                gt(
                  next == null
                      ? 'Top league · best ${a.best}'
                      : '${next - a.rating} to ${kArenaLeagues[lg + 1]} · best ${a.best}',
                  size: 10,
                  dim: true,
                  lines: 1,
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  /// Two labelled figures, one per line.
  Widget _pairs(List<(String, String)> rows) => Column(
    mainAxisAlignment: MainAxisAlignment.center,
    children: [
      for (final r in rows)
        Padding(
          padding: const EdgeInsets.symmetric(vertical: 1),
          child: Row(
            children: [
              Expanded(child: gt(r.$1, size: 11, dim: true, lines: 1)),
              goldText(r.$2, size: 13),
            ],
          ),
        ),
    ],
  );

  Widget _arenaTile(ProfileFigures f) {
    final a = f.arena;
    return _tile(
      'Arena record',
      _pairs([
        ('Attack', a == null ? '–' : '${a.wins}–${a.losses}'),
        ('Defence', a == null ? '–' : '${a.defWins}–${a.defLosses}'),
      ]),
    );
  }

  Widget _socialTile(ProfileFigures f) => _tile(
    'Duels · Guild',
    _pairs([
      ('Live duels', f.pvp == null ? '–' : '${f.pvp!.wins}–${f.pvp!.losses}'),
      ('Guild', f.guildName ?? 'none'),
    ]),
  );

  /// One goal: icon, name and count, the tiers reached as pips, and a bar to
  /// the next tier.
  Widget _goalCell(Milestone m) => socialRow(
    height: 46,
    padding: const EdgeInsets.symmetric(horizontal: 10),
    child: Row(
      children: [
        PixelIcon(
          m.icon,
          size: 18,
          color: m.done ? UiPalette.better : UiPalette.accent,
        ),
        const SizedBox(width: 10),
        Expanded(
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Row(
                children: [
                  Expanded(child: gt(m.title, size: 12.5, lines: 1)),
                  gt(
                    m.done ? '${m.value} ✓' : '${m.value} / ${m.target}',
                    size: 11,
                    color: m.done ? UiPalette.better : UiPalette.goldInk,
                  ),
                ],
              ),
              const SizedBox(height: 5),
              Row(
                children: [
                  for (var i = 0; i < m.tiers.length; i++)
                    Padding(
                      padding: const EdgeInsets.only(right: 3),
                      child: Container(
                        width: 8,
                        height: 8,
                        decoration: blockBox(
                          color: i < m.reached ? UiPalette.gold : UiPalette.well,
                          border: Border.all(
                            color: i < m.reached ? UiPalette.goldDeep : UiPalette.tanShadow,
                            width: 2,
                          ),
                        ),
                      ),
                    ),
                  const SizedBox(width: 6),
                  Expanded(
                    child: VoxelBar(
                      value: m.fraction,
                      height: 8,
                      block: 8,
                      color: m.done ? UiPalette.better : UiPalette.gold,
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      ],
    ),
  );

  Widget _goals(List<Milestone> ms, bool wide) {
    if (!wide) {
      return Column(
        children: [
          for (final m in ms)
            Padding(padding: const EdgeInsets.only(bottom: 6), child: _goalCell(m)),
        ],
      );
    }
    return Column(
      children: [
        for (var i = 0; i < ms.length; i += 2)
          Padding(
            padding: const EdgeInsets.only(bottom: 6),
            child: Row(
              children: [
                Expanded(child: _goalCell(ms[i])),
                const SizedBox(width: 8),
                Expanded(
                  child: i + 1 < ms.length ? _goalCell(ms[i + 1]) : const SizedBox(),
                ),
              ],
            ),
          ),
      ],
    );
  }
}
