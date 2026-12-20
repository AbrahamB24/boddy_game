import 'package:flutter/material.dart' hide Text;

import '../../core/theme/ui_kit.dart';
import '../../core/theme/voxel_icons.dart';
import '../guild/guild_kit.dart';
import 'models/activity.dart';
import 'models/pvp_match.dart';
import 'social_controller.dart';
import 'widgets/social_kit.dart';

/// The friends leaderboard (you among them): a podium for the top three, the
/// rest in rows below, your own row lit. The activity feed lives with the
/// friend list ([FriendActivityCard]).
class RankingPane extends StatelessWidget {
  final SocialController ctrl;

  const RankingPane({super.key, required this.ctrl});

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: ctrl,
    builder: (context, _) => _board(),
  );

  Widget _board() {
    final rows = ctrl.leaderboard;
    if (rows.length <= 1) {
      return Padding(
        padding: const EdgeInsets.fromLTRB(16, 14, 16, 14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            socialSection('Friends ranking'),
            socialHint('Add friends to see how your PvP rating compares.'),
          ],
        ),
      );
    }
    final podiumRows = rows.length >= 3 ? rows.take(3).toList() : <PvpStats>[];
    final rest = rows.skip(podiumRows.length).toList();
    return ListView(
      padding: const EdgeInsets.fromLTRB(14, 12, 14, 12),
      children: [
        socialSection('Friends ranking'),
        if (podiumRows.isNotEmpty)
          SizedBox(
            height: 166,
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.end,
              children: [
                _podium(2, podiumRows[1]),
                const SizedBox(width: 10),
                _podium(1, podiumRows[0]),
                const SizedBox(width: 10),
                _podium(3, podiumRows[2]),
              ],
            ),
          ),
        if (podiumRows.isNotEmpty) const SizedBox(height: 8),
        for (var i = 0; i < rest.length; i++)
          _rankRow(podiumRows.length + i + 1, rest[i]),
      ],
    );
  }

  String _nameOf(PvpStats s) =>
      s.userId == ctrl.myId ? 'You' : ctrl.nameOf(s.userId);

  Widget _podium(int place, PvpStats s) {
    final h = {1: 46.0, 2: 34.0, 3: 26.0}[place]!;
    final col = {
      1: UiPalette.gold,
      2: UiPalette.accent,
      3: UiPalette.warn,
    }[place]!;
    return Expanded(
      child: Column(
        mainAxisAlignment: MainAxisAlignment.end,
        children: [
          if (place == 1) const GameIcon('crown', size: 20),
          SocialAvatar(_nameOf(s), size: place == 1 ? 48 : 40),
          const SizedBox(height: 4),
          gt(_nameOf(s), size: 12.5, lines: 1),
          goldText('${s.rating}', size: 11),
          const SizedBox(height: 4),
          Container(
            height: h,
            alignment: Alignment.center,
            decoration: raisedTile(lit: place == 1),
            child: gt('$place', size: 22, color: col),
          ),
        ],
      ),
    );
  }

  Widget _rankRow(int rank, PvpStats s) {
    final isMe = s.userId == ctrl.myId;
    final name = _nameOf(s);
    return Padding(
      padding: const EdgeInsets.only(bottom: 5),
      child: socialRow(
        lit: isMe,
        height: 40,
        child: Row(
          children: [
            SizedBox(width: 28, child: gt('$rank', size: 13, dim: true)),
            SocialAvatar(name, size: 28),
            const SizedBox(width: 10),
            Expanded(child: gt(isMe ? '$name (you)' : name, size: 12.5, lines: 1)),
            goldText('${s.rating}', size: 12.5),
            const SizedBox(width: 8),
            SizedBox(
              width: 56,
              child: gt(
                '${s.wins}W ${s.losses}L',
                size: 10,
                dim: true,
                align: TextAlign.right,
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// What friends have been up to: a win, a friend added, a level — a card on the
/// right of the friend list.
class FriendActivityCard extends StatelessWidget {
  final SocialController ctrl;

  const FriendActivityCard({super.key, required this.ctrl});

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(12),
    decoration: raisedTile(radius: 9),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        socialSection('Activity'),
        Expanded(
          child: ctrl.feed.isEmpty
              ? socialHint(
                  'Nothing yet — a win, a friend added, a new level will show up here.',
                )
              : ListView(
                  children: [for (final a in ctrl.feed) _feedRow(a)],
                ),
        ),
      ],
    ),
  );

  Widget _feedRow(FriendActivity a) {
    final name = a.userId == ctrl.myId ? 'You' : ctrl.nameOf(a.userId);
    return Padding(
      padding: const EdgeInsets.only(bottom: 9),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          PixelIcon(_iconFor(a.kind), size: 16, color: UiPalette.accent),
          const SizedBox(width: 8),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                gt(a.describe(name), size: 11.5, lines: 3),
                gt(_ago(a.createdAt), size: 9.5, color: UiPalette.textFaint),
              ],
            ),
          ),
        ],
      ),
    );
  }

  static IconData _iconFor(ActivityKind? kind) => switch (kind) {
    ActivityKind.friendAdded => Icons.people_alt_outlined,
    ActivityKind.battleWon => Icons.emoji_events_outlined,
    ActivityKind.buildingUpgraded => Icons.construction,
    ActivityKind.levelUp => Icons.trending_up,
    null => Icons.circle_notifications_outlined,
  };

  static String _ago(DateTime t) {
    final d = DateTime.now().difference(t);
    if (d.inMinutes < 1) return 'now';
    if (d.inHours < 1) return '${d.inMinutes} min ago';
    if (d.inDays < 1) return '${d.inHours} h ago';
    return '${d.inDays} d ago';
  }
}
