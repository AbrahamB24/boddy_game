import 'package:flutter/material.dart' hide Text;
import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/social/models/activity.dart';
import 'package:boddygame/features/social/models/friend.dart';
import 'package:boddygame/features/social/models/message.dart';
import 'package:boddygame/features/social/models/pvp_match.dart';
import 'package:boddygame/features/social/social_controller.dart';
import 'package:boddygame/features/social/social_screen.dart';

import 'shot.dart';

// The REAL SocialScreen, drawn from a seeded controller.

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

final _now = DateTime.now();

_Fake _ctrl() {
  final c = _Fake();
  c.loading = false;
  const people = {
    'mira': 'Mira',
    'tobi': 'Tobi',
    'kas': 'Kasimir',
    'fenja': 'Fenja',
    'lorin': 'Lorin',
    'bex': 'Bex',
    'me': 'Boddy',
  };
  c.names = {...people};
  c.friendships = [
    for (final id in ['mira', 'tobi', 'kas', 'fenja', 'lorin'])
      Friendship(id: 'f$id', requesterId: 'me', addresseeId: id, status: FriendshipStatus.accepted, createdAt: _now),
    Friendship(id: 'fbex', requesterId: 'bex', addresseeId: 'me', status: FriendshipStatus.pending, createdAt: _now),
  ];
  ChatMessage m(String body, String from, int minutes) => ChatMessage(
    id: '$body$from',
    senderId: from,
    recipientId: from == 'me' ? 'mira' : 'me',
    body: body,
    createdAt: _now.subtract(Duration(minutes: minutes)),
  );
  c.threads = {
    'mira': MessageThreadSummary(otherUserId: 'mira', otherUsername: 'Mira', lastMessage: m('Rematch tonight? I trained the owl.', 'mira', 3), unreadCount: 2),
    'tobi': MessageThreadSummary(otherUserId: 'tobi', otherUsername: 'Tobi', lastMessage: m('Gift sent — the egg is in your bag', 'tobi', 90), unreadCount: 0),
    'kas': MessageThreadSummary(otherUserId: 'kas', otherUsername: 'Kasimir', lastMessage: m('gg, that was close!', 'kas', 1500), unreadCount: 0),
  };
  c.leaderboard = const [
    PvpStats(userId: 'mira', rating: 1301, wins: 30, losses: 9),
    PvpStats(userId: 'tobi', rating: 1230, wins: 22, losses: 11),
    PvpStats(userId: 'kas', rating: 1190, wins: 14, losses: 7),
    PvpStats(userId: 'me', rating: 1184, wins: 12, losses: 5),
    PvpStats(userId: 'fenja', rating: 1102, wins: 6, losses: 6),
    PvpStats(userId: 'lorin', rating: 1040, wins: 3, losses: 8),
  ];
  c.stats = {for (final s in c.leaderboard) s.userId: s};
  c.feed = [
    FriendActivity(id: '1', userId: 'mira', kind: ActivityKind.battleWon, payload: const {}, createdAt: _now.subtract(const Duration(minutes: 12))),
    FriendActivity(id: '2', userId: 'tobi', kind: ActivityKind.levelUp, payload: const {'level': 20}, createdAt: _now.subtract(const Duration(hours: 1))),
    FriendActivity(id: '3', userId: 'fenja', kind: ActivityKind.friendAdded, payload: const {}, createdAt: _now.subtract(const Duration(days: 1))),
  ];
  return c;
}

void main() {
  testWidgets('real social pages', (t) async {
    final msgs = [
      ChatMessage(id: '1', senderId: 'mira', recipientId: 'me', body: 'Rematch tonight? I trained the owl.', createdAt: _now.subtract(const Duration(minutes: 5))),
      ChatMessage(id: '2', senderId: 'me', recipientId: 'mira', body: 'Sure — 3 vs 3?', createdAt: _now.subtract(const Duration(minutes: 3))),
      ChatMessage(id: '3', senderId: 'mira', recipientId: 'me', body: 'Bring a water type, owls hate it', createdAt: _now.subtract(const Duration(minutes: 1))),
    ];
    await shoot(t, 'real_s_chat', SocialScreen(controller: _ctrl(), chatSeed: msgs));
    await shoot(t, 'real_s_ranking', SocialScreen(controller: _ctrl(), startPane: 'ranking'));
    await shoot(t, 'real_s_friends', SocialScreen(controller: _ctrl(), startPane: 'friends'));
    await shoot(t, 'real_s_pvp', SocialScreen(controller: _ctrl(), startOnPvp: true));
  });
}
