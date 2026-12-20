import 'dart:async';
import '../../core/theme/kit_inputs.dart';
import '../../core/theme/kit_buttons.dart';

import 'package:flutter/material.dart' hide Text;

import '../../core/theme/ui_kit.dart';
import '../../core/theme/ui_theme.dart';
import 'models/pvp_match.dart';
import 'social_actions.dart';
import 'social_controller.dart';
import 'widgets/social_kit.dart';
import '../../core/ui/game_text.dart';
import '../../core/theme/voxel_icons.dart';
import '../../core/theme/voxel_kit.dart' show VoxelBar;
import '../guild/guild_kit.dart';

/// The PvP list: challenges waiting on you, and every match that is under way —
/// a challenge I sent nobody accepted yet, an accepted match whose lobby anyone
/// may enter at any time, a fight in progress. Each match row says where the
/// OTHER player is (not yet accepted, not in the lobby yet, waiting in the
/// lobby, ready) and offers the way in and the way out for good.
///
/// Challenging someone starts from their chat (or the friend list); this is
/// where it comes back.
class PvpPane extends StatefulWidget {
  final SocialController ctrl;

  const PvpPane({super.key, required this.ctrl});

  @override
  State<PvpPane> createState() => _PvpPaneState();
}

class _PvpPaneState extends State<PvpPane> {
  String? _busyMatchId;
  // "Waiting in the lobby" is a heartbeat that ages, so the stage is repainted
  // now and then even when no row changed.
  Timer? _ticker;

  SocialController get _ctrl => widget.ctrl;

  @override
  void initState() {
    super.initState();
    _ctrl.refreshPvp();
    _ticker = Timer.periodic(const Duration(seconds: 10), (_) {
      if (mounted) setState(() {});
    });
  }

  @override
  void dispose() {
    _ticker?.cancel();
    super.dispose();
  }

  Future<void> _accept(PvpMatch m) async {
    setState(() => _busyMatchId = m.id);
    try {
      await acceptChallenge(context, _ctrl, m);
    } finally {
      if (mounted) setState(() => _busyMatchId = null);
    }
  }

  Future<void> _leave(PvpMatch m) async {
    final name = _ctrl.nameOf(m.otherUserId(_ctrl.myId));
    if (await leaveMatchFlow(context, m, name)) await _ctrl.refreshPvp();
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: _ctrl,
    builder: (context, _) {
      final incoming = _ctrl.incoming;
      final matches = [..._ctrl.open, ..._ctrl.sent];
      return ListView(
        padding: const EdgeInsets.fromLTRB(14, 12, 14, 14),
        children: [
          _hero(),
          const SizedBox(height: 12),
          if (incoming.isEmpty && matches.isEmpty)
            socialHint('No pending challenges. Challenge a friend from their chat.'),
          if (incoming.isNotEmpty) ...[
            socialSection('Incoming challenges · ${incoming.length}'),
            for (final m in incoming) _incomingRow(m),
            const SizedBox(height: 10),
          ],
          if (matches.isNotEmpty) ...[
            socialSection('Matches · ${matches.length}'),
            for (final m in matches) _matchRow(m),
          ],
        ],
      );
    },
  );

  /// My rating: the number, the record, and where I stand among my friends.
  Widget _hero() {
    final board = _ctrl.leaderboard;
    final me = board.where((s) => s.userId == _ctrl.myId).firstOrNull;
    final rating = me?.rating ?? 1000;
    final wins = me?.wins ?? 0;
    final losses = me?.losses ?? 0;
    final games = wins + losses;
    final rank = me == null ? 0 : board.indexOf(me) + 1;
    return flexTile(
      pad: const EdgeInsets.fromLTRB(14, 10, 14, 10),
      child: Row(
        children: [
          const GameIcon('trophy', size: 48),
          const SizedBox(width: 12),
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              microLabel('Rating'),
              goldText('$rating', size: 30),
            ],
          ),
          const SizedBox(width: 18),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Row(
                  children: [
                    if (rank > 0) goldChip('#$rank of ${board.length} friends'),
                    const Spacer(),
                    gt('${wins}W · ${losses}L', size: 12),
                  ],
                ),
                const SizedBox(height: 8),
                VoxelBar(
                  value: games == 0 ? 0 : wins / games,
                  height: 9,
                  block: 8,
                  color: UiPalette.better,
                ),
                const SizedBox(height: 4),
                gt(
                  games == 0
                      ? 'No matches yet'
                      : '${(wins * 100 / games).round()} % wins',
                  size: 10.5,
                  dim: true,
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _gap(Widget row) =>
      Padding(padding: const EdgeInsets.only(bottom: 8), child: row);

  Widget _title(String title, [String? sub]) => Expanded(
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        Text(
          title,
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
          style: Ui.label(
            size: 13,
          ).copyWith(color: UiPalette.text, fontWeight: FontWeight.w400),
        ),
        if (sub != null)
          Text(
            sub,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: Ui.dim(size: 10.5).copyWith(color: UiPalette.textSoft),
          ),
      ],
    ),
  );

  Widget _incomingRow(PvpMatch m) {
    final name = _ctrl.nameOf(m.playerA);
    final busy = _busyMatchId == m.id;
    final stats = _ctrl.stats[m.playerA];
    return _gap(
      socialRow(
        warm: true,
        height: 54,
        child: Row(
          children: [
            SocialAvatar(name, size: 38),
            const SizedBox(width: 10),
            _title(
              '$name challenged you',
              stats == null
                  ? 'Rating unknown'
                  : 'Rating ${recordLine(stats.rating, stats.wins, stats.losses)}',
            ),
            if (busy)
              const SizedBox(
                width: 18,
                height: 18,
                child: KitSpinner(size: 18),
              )
            else ...[
              GoldButton('Accept', height: 34, onTap: () => _accept(m)),
              const SizedBox(width: 8),
              GlyphButton(
                Icons.close,
                size: 28,
                tooltip: 'Decline',
                onTap: () => _ctrl.declineChallenge(m),
              ),
            ],
          ],
        ),
      ),
    );
  }

  /// One match, from either state: the stage of the other player as the chip,
  /// Enter (any time — the lobby is a room, not an appointment) and, unless
  /// the fight is already running, the way out for good.
  Widget _matchRow(PvpMatch m) {
    final name = _ctrl.nameOf(m.otherUserId(_ctrl.myId));
    final stage = m.opponentStage(_ctrl.myId);
    final active = m.status == PvpMatchStatus.active;
    final pending = m.status == PvpMatchStatus.pending;
    return _gap(
      socialRow(
        onTap: () => openMatch(context, _ctrl, m),
        child: Row(
          children: [
            SocialAvatar(name, size: 30),
            const SizedBox(width: 10),
            _title('vs $name'),
            StageChip(stage),
            const SizedBox(width: 8),
            GoldButton(
              active
                  ? 'Resume'
                  : pending
                  ? 'Enter lobby'
                  : 'Enter',
              height: 34,
              onTap: () => openMatch(context, _ctrl, m),
            ),
            if (!active) ...[
              const SizedBox(width: 8),
              GlyphButton(
                Icons.close,
                size: 28,
                tooltip: pending ? 'Withdraw challenge' : 'Leave lobby',
                onTap: () => _leave(m),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
