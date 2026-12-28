import 'package:flutter/material.dart' hide Text;

import '../../core/theme/kit_buttons.dart';
import '../../core/theme/kit_inputs.dart';
import '../../core/theme/ui_kit.dart';
import '../../core/theme/voxel_icons.dart';
import '../../core/ui/snack.dart';
import '../creatures/battle_prep_screen.dart';
import '../creatures/battle_screen.dart';
import '../creatures/models/creature_instance.dart';
import '../creatures/services/combat_engine.dart' show CombatOutcome;
import '../creatures/services/pvp_combatant_snapshot.dart'
    show combatantFromSnapshot;
import '../creatures/widgets/creature_family.dart';
import '../guild/guild_kit.dart';
import '../social/social_controller.dart';
import '../social/widgets/social_kit.dart';
import 'arena_service.dart';

/// Everything the page shows, for a test to hand in.
class ArenaSeed {
  final ArenaStatus status;
  final List<Map<String, dynamic>> defense;
  final List<ArenaOpponent> opponents;
  final List<ArenaLogEntry> history;
  final List<ArenaBoardRow> board;

  const ArenaSeed({
    required this.status,
    this.defense = const [],
    this.opponents = const [],
    this.history = const [],
    this.board = const [],
  });
}

/// The Arena tab of the Social screen: my season (league, rating, rank, time
/// left), my defence team, three opponents to attack, who attacked me, and the
/// season's top ten. See arena_service.dart for how it works.
class ArenaPane extends StatefulWidget {
  final SocialController ctrl;

  /// Only tests pass one: the page's data, so it draws without a server.
  @visibleForTesting
  final ArenaSeed? seed;

  const ArenaPane({super.key, required this.ctrl, this.seed});

  @override
  State<ArenaPane> createState() => _ArenaPaneState();
}

class _ArenaPaneState extends State<ArenaPane> {
  ArenaStatus? _status;
  List<Map<String, dynamic>> _defense = const [];
  List<ArenaOpponent> _opponents = const [];
  List<ArenaLogEntry> _history = const [];
  List<ArenaBoardRow> _board = const [];
  bool _loading = true;
  bool _busy = false;

  String get _myId => widget.ctrl.myId;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final seed = widget.seed;
    if (seed != null) {
      _status = seed.status;
      _defense = seed.defense;
      _opponents = seed.opponents;
      _history = seed.history;
      _board = seed.board;
      _loading = false;
      return;
    }
    final status = await ArenaService.status();
    final results = await Future.wait<Object>([
      ArenaService.myDefense(),
      ArenaService.opponents(status?.rating ?? 1000),
      ArenaService.history(),
      ArenaService.board(),
    ]);
    if (!mounted) return;
    setState(() {
      _status = status;
      _defense = results[0] as List<Map<String, dynamic>>;
      _opponents = results[1] as List<ArenaOpponent>;
      _history = results[2] as List<ArenaLogEntry>;
      _board = results[3] as List<ArenaBoardRow>;
      _loading = false;
    });
    // The attacks are read now — the tab's badge goes quiet.
    if (status != null && status.unseen > 0) {
      await ArenaService.markSeen();
    }
    widget.ctrl.setArenaAttention(status?.rewardReady == true ? 1 : 0);
  }

  Future<void> _setDefense() async {
    final team = await Navigator.push<List<CreatureInstance>>(
      context,
      MaterialPageRoute(
        builder: (_) => const BattlePrepScreen(
          title: 'Arena defence',
          enemies: [],
          partySize: kArenaTeamSize,
          rewards: [],
          showEnemyPreview: false,
          confirmLabel: 'Defend with these',
        ),
      ),
    );
    if (team == null || team.isEmpty || !mounted) return;
    setState(() => _busy = true);
    try {
      await ArenaService.setDefense(team);
      if (mounted) context.snack('Defence set. Others can fight it now.');
      await _load();
    } on ArenaError catch (e) {
      if (mounted) context.snack(e.message, error: true);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _attack(ArenaOpponent o) async {
    final team = await Navigator.push<List<CreatureInstance>>(
      context,
      MaterialPageRoute(
        builder: (_) => BattlePrepScreen(
          title: 'Arena — ${o.name}',
          enemies: o.team(),
          partySize: kArenaTeamSize,
          rewards: const [],
          confirmLabel: 'Attack',
        ),
      ),
    );
    if (team == null || team.isEmpty || !mounted) return;

    setState(() => _busy = true);
    ArenaFight fight;
    try {
      fight = await ArenaService.begin(o);
    } on ArenaError catch (e) {
      if (mounted) {
        setState(() => _busy = false);
        context.snack(e.message, error: true);
      }
      return;
    }
    if (!mounted) return;
    setState(() => _busy = false);

    final result = await Navigator.push<Object>(
      context,
      MaterialPageRoute(
        builder: (_) => BattleScreen(
          team: team,
          enemies: o.team(),
          title: 'Arena — ${o.name}',
          // A rating fight pays rating, not levels.
          xpFactor: 0,
        ),
      ),
    );
    final won = result == CombatOutcome.victory;
    if (won) {
      await ArenaService.reportWin(fight.logId);
    } else {
      await ArenaService.reportLoss(fight.logId);
    }
    if (!mounted) return;
    context.snack(
      won
          ? 'Victory against ${o.name}: +${fight.winGain} rating.'
          : 'Defeat against ${o.name}: −${fight.lossCost} rating.',
      error: !won,
    );
    await _load();
  }

  Future<void> _claim() async {
    setState(() => _busy = true);
    final r = await ArenaService.claim();
    if (!mounted) return;
    setState(() => _busy = false);
    context.snack(
      r.gold > 0
          ? 'Season reward: ${r.gold} gold (best league ${kArenaLeagues[r.league]}).'
          : 'Nothing to collect.',
    );
    await _load();
  }

  String _left(DateTime end) {
    final d = end.difference(DateTime.now());
    if (d.isNegative) return 'ending';
    if (d.inDays >= 1) return '${d.inDays} d ${d.inHours % 24} h left';
    return '${d.inHours} h left';
  }

  String _ago(DateTime t) {
    final d = DateTime.now().difference(t);
    if (d.inMinutes < 1) return 'now';
    if (d.inHours < 1) return '${d.inMinutes} min ago';
    if (d.inDays < 1) return '${d.inHours} h ago';
    return '${d.inDays} d ago';
  }

  @override
  Widget build(BuildContext context) {
    final s = _status;
    if (_loading) return const Center(child: KitSpinner());
    if (s == null) {
      return Padding(
        padding: const EdgeInsets.all(16),
        child: socialHint(
          'The Arena is not available yet — it needs the latest server update.',
        ),
      );
    }
    // The pane shares the screen with the conversation list: on a small phone
    // it gets ~250 px, so the hero and the opponent rows stack/shrink below
    // [_narrowBelow].
    return LayoutBuilder(builder: (context, box) {
      _narrow = box.maxWidth < _narrowBelow;
      return _page(s);
    });
  }

  static const double _narrowBelow = 520;
  bool _narrow = false;

  Widget _page(ArenaStatus s) {
    return ListView(
      padding: EdgeInsets.fromLTRB(_narrow ? 10 : 14, 12, _narrow ? 10 : 14, 14),
      children: [
        _hero(s),
        const SizedBox(height: 10),
        if (s.rewardReady) ...[_rewardBanner(), const SizedBox(height: 10)],
        // Without a defence, setting one is THE action (and unlocks attacking);
        // with one, attacking is what people come for and the defence is a
        // thing you change now and then.
        if (!s.hasDefense) ...[_defenseCard(s), const SizedBox(height: 12)],
        socialSection(
          'Opponents',
          trailing: gt(
            '${s.attemptsLeft} / $kArenaAttemptsPerDay attacks today',
            size: 10.5,
            dim: true,
          ),
        ),
        for (final o in _opponents) _opponentRow(s, o),
        if (s.hasDefense) ...[const SizedBox(height: 4), _defenseCard(s)],
        const SizedBox(height: 12),
        socialSection('Recent fights'),
        if (_history.isEmpty)
          socialHint(
            'Nothing yet. Fights against you show up here, even while you are away.',
          ),
        for (final h in _history.take(10)) _historyRow(h),
        const SizedBox(height: 12),
        socialSection('Season ${s.season + 1} — top 10'),
        if (_board.isEmpty) socialHint('No ranked players yet.'),
        for (final b in _board.take(10)) _boardRow(b),
      ],
    );
  }

  Widget _hero(ArenaStatus s) {
    final lg = arenaLeagueIndex(s.rating);
    final next = lg + 1 < kArenaLeagues.length ? kArenaLeagueFloor[lg + 1] : null;
    final info = <Widget>[
      gt(
        'Attack ${s.wins}W ${s.losses}L · Defence ${s.defWins}W ${s.defLosses}L',
        size: 11.5,
      ),
      gt(
        next == null
            ? 'Top league — ${kArenaLeagueGold[lg]} gold at season end.'
            : '${next - s.rating} to ${kArenaLeagues[lg + 1]} · '
                  '${kArenaLeagueGold[lg]} gold at season end.',
        size: 10.5,
        dim: true,
      ),
    ];
    if (_narrow) {
      return flexTile(
        pad: const EdgeInsets.fromLTRB(10, 8, 10, 8),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                const GameIcon('trophy', size: 36),
                const SizedBox(width: 8),
                Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    microLabel('${kArenaLeagues[lg]} league'),
                    goldText('${s.rating}', size: 26),
                  ],
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Align(
                    alignment: Alignment.centerRight,
                    child: FittedBox(
                      fit: BoxFit.scaleDown,
                      child: goldChip('#${s.rank} this season'),
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 6),
            gt(_left(s.endsAt), size: 11, dim: true),
            ...info,
          ],
        ),
      );
    }
    return flexTile(
      pad: const EdgeInsets.fromLTRB(14, 10, 14, 10),
      child: Row(
        children: [
          const GameIcon('trophy', size: 48),
          const SizedBox(width: 12),
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              microLabel('${kArenaLeagues[lg]} league'),
              goldText('${s.rating}', size: 30),
            ],
          ),
          const SizedBox(width: 18),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Row(
                  children: [
                    goldChip('#${s.rank} this season'),
                    const Spacer(),
                    gt(_left(s.endsAt), size: 11, dim: true),
                  ],
                ),
                const SizedBox(height: 6),
                ...info,
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _rewardBanner() => socialRow(
    warm: true,
    height: 54,
    child: Row(
      children: [
        const GameIcon('coin', size: 30),
        const SizedBox(width: 10),
        Expanded(child: gt('A season has ended — your reward is ready.')),
        GoldButton('Collect', height: 34, onTap: _busy ? null : _claim),
      ],
    ),
  );

  Widget _defenseCard(ArenaStatus s) {
    final ghosts = [
      for (final j in _defense) combatantFromSnapshot(j, isPlayerSide: false),
    ];
    return flexTile(
      pad: const EdgeInsets.fromLTRB(14, 10, 14, 10),
      child: Row(
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                microLabel('Your defence'),
                const SizedBox(height: 4),
                if (ghosts.isEmpty)
                  gt(
                    'No defence set. Others cannot fight you, so you cannot '
                    'earn rating while you are away.',
                    size: 11.5,
                    dim: true,
                    lines: 3,
                  )
                else
                  SizedBox(
                    height: 44,
                    child: Row(
                      children: [
                        for (final g in ghosts)
                          Padding(
                            padding: const EdgeInsets.only(right: 8),
                            child: SockelAvatar.combatant(
                              g,
                              size: 38,
                              hpColor: null,
                            ),
                          ),
                      ],
                    ),
                  ),
              ],
            ),
          ),
          const SizedBox(width: 10),
          GoldButton(
            ghosts.isEmpty ? 'Set defence' : 'Change',
            height: 36,
            onTap: _busy ? null : _setDefense,
          ),
        ],
      ),
    );
  }

  Widget _opponentRow(ArenaStatus s, ArenaOpponent o) {
    final stakes = arenaStakes(s.rating, o.rating);
    final ghosts = o.team().take(4).toList();
    if (_narrow) {
      return Padding(
        padding: const EdgeInsets.only(bottom: 8),
        child: socialRow(
          height: 58,
          child: Row(
            children: [
              SocialAvatar(o.name, size: 30),
              const SizedBox(width: 8),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    gt(o.name, size: 12.5, lines: 1),
                    gt(
                      '${o.rating} · +${stakes.win} / −${stakes.loss}',
                      size: 10.5,
                      dim: true,
                      lines: 1,
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 6),
              GoldButton(
                'Attack',
                height: 34,
                onTap: (_busy || !s.hasDefense || s.attemptsLeft <= 0)
                    ? null
                    : () => _attack(o),
              ),
            ],
          ),
        ),
      );
    }
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: socialRow(
        height: 58,
        child: Row(
          children: [
            SocialAvatar(o.name, size: 34),
            const SizedBox(width: 10),
            SizedBox(
              width: 120,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  gt(o.name, size: 12.5, lines: 1),
                  gt(
                    o.isWanderer
                        ? '${o.rating} · wanderer Lv ${o.level}'
                        : '${o.rating} · power ${o.power}',
                    size: 10.5,
                    dim: true,
                    lines: 1,
                  ),
                ],
              ),
            ),
            Expanded(
              child: Row(
                children: [
                  for (final g in ghosts)
                    Padding(
                      padding: const EdgeInsets.only(right: 4),
                      child: SockelAvatar.combatant(g, size: 30),
                    ),
                ],
              ),
            ),
            gt('+${stakes.win} / −${stakes.loss}', size: 10.5, dim: true),
            const SizedBox(width: 8),
            GoldButton(
              'Attack',
              height: 34,
              onTap: (_busy || !s.hasDefense || s.attemptsLeft <= 0)
                  ? null
                  : () => _attack(o),
            ),
          ],
        ),
      ),
    );
  }

  Widget _historyRow(ArenaLogEntry h) {
    final iAttacked = h.attackerId == _myId;
    final iWon = iAttacked ? h.attackerWon : !h.attackerWon;
    final other = iAttacked ? h.defenderName : h.attackerName;
    // What it did to ME: an attacker's own delta; a defender's side is not
    // shown as a number (it is half of it, and not worth a second formula).
    final text = iAttacked
        ? (iWon ? 'You beat $other' : '$other held you off')
        : (iWon ? 'You held off $other' : '$other beat your defence');
    return Padding(
      padding: const EdgeInsets.only(bottom: 5),
      child: socialRow(
        height: 38,
        lit: !iAttacked && !h.seen,
        child: Row(
          children: [
            PixelIcon(
              iWon ? Icons.emoji_events_outlined : Icons.shield_outlined,
              size: 16,
              color: iWon ? UiPalette.better : UiPalette.warn,
            ),
            const SizedBox(width: 8),
            Expanded(child: gt(text, size: 12, lines: 1)),
            if (iAttacked)
              gt(
                '${h.delta >= 0 ? '+' : '−'}${h.delta.abs()}',
                size: 11.5,
                color: iWon ? UiPalette.better : UiPalette.warn,
              ),
            const SizedBox(width: 8),
            gt(_ago(h.at), size: 10, dim: true),
          ],
        ),
      ),
    );
  }

  Widget _boardRow(ArenaBoardRow b) {
    final me = b.userId == _myId;
    return Padding(
      padding: const EdgeInsets.only(bottom: 5),
      child: socialRow(
        lit: me,
        height: 36,
        child: Row(
          children: [
            SizedBox(width: 26, child: gt('${b.rank}', size: 12.5, dim: true)),
            SocialAvatar(b.name, size: 24),
            const SizedBox(width: 8),
            Expanded(child: gt(me ? '${b.name} (you)' : b.name, size: 12, lines: 1)),
            gt(kArenaLeagues[arenaLeagueIndex(b.rating)], size: 10, dim: true),
            const SizedBox(width: 10),
            goldText('${b.rating}', size: 12),
          ],
        ),
      ),
    );
  }
}
