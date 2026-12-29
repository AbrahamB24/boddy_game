import 'package:flutter/material.dart' hide Text;
import '../../core/theme/kit_inputs.dart';
import '../../core/theme/kit_buttons.dart';

import '../../core/theme/ui_kit.dart';
import '../../core/theme/ui_theme.dart';
import 'models/friend.dart';
import 'ranking_pane.dart' show FriendActivityCard;
import 'social_actions.dart';
import 'social_controller.dart';
import 'widgets/social_kit.dart';
import '../../core/theme/voxel_kit.dart' show vr, blockBox;
import '../../core/ui/game_text.dart';

/// Where friends are made and unmade: search a username and add, answer the
/// requests you received, and the full friend list with every verb (chat,
/// visit, challenge, remove). Opened from the friend button above the chat
/// list; the chat list itself is the everyday way to reach a friend.
class FriendsPane extends StatefulWidget {
  final SocialController ctrl;

  /// Jumps to a friend's chat.
  final ValueChanged<SocialFriend> onOpenChat;

  const FriendsPane({super.key, required this.ctrl, required this.onOpenChat});

  @override
  State<FriendsPane> createState() => _FriendsPaneState();
}

class _FriendsPaneState extends State<FriendsPane> {
  final _searchCtrl = TextEditingController();
  List<FriendSearchResult> _results = [];
  bool _searching = false;

  SocialController get _ctrl => widget.ctrl;

  @override
  void dispose() {
    _searchCtrl.dispose();
    super.dispose();
  }

  Future<void> _search(String query) async {
    if (query.trim().length < 2) {
      setState(() => _results = []);
      return;
    }
    setState(() => _searching = true);
    try {
      final results = await _ctrl.search(query);
      if (!mounted) return;
      setState(() {
        _results = results;
        _searching = false;
      });
    } catch (_) {
      if (mounted) setState(() => _searching = false);
    }
  }

  Future<void> _add(String userId) async {
    await _ctrl.sendRequest(userId);
    await _search(_searchCtrl.text);
  }

  Future<void> _remove(SocialFriend f) async {
    if (await confirmRemoveFriend(context, f.name) && mounted) {
      await _ctrl.remove(f.friendship);
    }
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: _ctrl,
    builder: (context, _) => LayoutBuilder(builder: (context, box) {
      // A narrow pane (a 568-667 px phone) puts Activity UNDER the list: as a
      // side column it was ~90 px wide and broke its words letter by letter
      // (UI pass 2026-12-24).
      final narrow = box.maxWidth < 420;
      final incoming = _ctrl.incomingRequests;
      final outgoing = _ctrl.outgoingRequests;
      final friends = _ctrl.friends;
      final list = ListView(
        padding: const EdgeInsets.fromLTRB(0, 0, 0, 0),
        children: [
          _searchBox(),
          if (_searchCtrl.text.trim().length >= 2) ...[
            const SizedBox(height: 10),
            if (_searching)
              const Padding(
                padding: EdgeInsets.symmetric(vertical: 12),
                child: Center(
                  child: KitSpinner(),
                ),
              )
            else if (_results.isEmpty)
              socialHint('No player found with that name.')
            else
              for (final r in _results) _resultRow(r),
          ],
          if (incoming.isNotEmpty) ...[
            const SizedBox(height: 14),
            socialSection('Friend requests · ${incoming.length}'),
            for (final f in incoming) _incomingRow(f),
          ],
          const SizedBox(height: 14),
          socialSection('Friends · ${friends.length}'),
          if (friends.isEmpty && outgoing.isEmpty)
            socialHint('No friends yet — search for a username above.'),
          for (final f in friends) _friendRow(f),
          for (final f in outgoing) _outgoingRow(f),
          if (narrow) ...[
            const SizedBox(height: 14),
            SizedBox(height: 170, child: FriendActivityCard(ctrl: _ctrl)),
            const SizedBox(height: 8),
          ],
        ],
      );
      return Padding(
        padding: const EdgeInsets.fromLTRB(14, 12, 14, 0),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Expanded(flex: 3, child: list),
            if (!narrow) ...[
              const SizedBox(width: 14),
              Expanded(flex: 2, child: Padding(padding: const EdgeInsets.only(bottom: 4), child: FriendActivityCard(ctrl: _ctrl))),
            ],
          ],
        ),
      );
    }),
  );

  Widget _searchBox() => KitField(
    controller: _searchCtrl,
    hint: 'Search by username',
    onChanged: _search,
    height: 36,
    leading: Icons.search,
  );

  Widget _rowGap(Widget row) =>
      Padding(padding: const EdgeInsets.only(bottom: 8), child: row);

  Widget _name(String name, [String? sub]) => Expanded(
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        Text(
          name,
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

  Widget _tag(String text) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
    decoration: blockBox(
      borderRadius: vr(8),
      border: Border.all(color: UiPalette.tan.withValues(alpha: 0.55)),
    ),
    child: Text(text, style: Ui.dim(size: 10).copyWith(color: UiPalette.textFaint)),
  );

  Widget _resultRow(FriendSearchResult r) {
    final f = r.friendship;
    final Widget action;
    if (f == null) {
      action = TileButton(
        'Add',
        icon: Icons.person_add_alt,
        height: 32,
        onTap: () => _add(r.userId),
      );
    } else if (f.status == FriendshipStatus.accepted) {
      action = _tag('Friends');
    } else if (f.awaitingMyResponse(_ctrl.myId)) {
      action = _tag('Respond below');
    } else if (f.sentByMe(_ctrl.myId)) {
      action = _tag('Pending');
    } else {
      action = _tag(f.status.name);
    }
    return _rowGap(
      socialRow(
        child: Row(
          children: [
            SocialAvatar(r.username, size: 34),
            const SizedBox(width: 10),
            _name(r.username),
            action,
          ],
        ),
      ),
    );
  }

  Widget _incomingRow(Friendship f) {
    final name = _ctrl.nameOf(f.otherUserId(_ctrl.myId));
    return _rowGap(
      socialRow(
        warm: true,
        child: Row(
          children: [
            SocialAvatar(name, size: 34),
            const SizedBox(width: 10),
            _name(name, 'wants to be your friend'),
            GoldButton(
              'Accept',
              height: 32,
              onTap: () => _ctrl.accept(f),
            ),
            const SizedBox(width: 8),
            GlyphButton(
              Icons.close,
              size: 32,
              tooltip: 'Decline',
              onTap: () => _ctrl.decline(f),
            ),
          ],
        ),
      ),
    );
  }

  Widget _outgoingRow(Friendship f) {
    final name = _ctrl.nameOf(f.otherUserId(_ctrl.myId));
    return Opacity(
      opacity: 0.75,
      child: _rowGap(
        socialRow(
          child: Row(
            children: [
              SocialAvatar(name, size: 34),
              const SizedBox(width: 10),
              _name(name, 'Request sent'),
              _tag('Pending'),
              const SizedBox(width: 8),
              GlyphButton(
                Icons.close,
                size: 32,
                tooltip: 'Cancel request',
                onTap: () => _ctrl.remove(f),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _friendRow(SocialFriend f) {
    final stats = _ctrl.stats[f.userId];
    final unread = _ctrl.threads[f.userId]?.unreadCount ?? 0;
    return _rowGap(
      socialRow(
        height: 48,
        onTap: () => widget.onOpenChat(f),
        child: Row(
          children: [
            SocialAvatar(f.name, size: 34),
            const SizedBox(width: 10),
            _name(
              f.name,
              stats == null
                  ? null
                  : recordLine(stats.rating, stats.wins, stats.losses),
            ),
            GlyphButton(
              Icons.chat_bubble_outline,
              size: 32,
              badge: unread,
              tooltip: 'Chat',
              onTap: () => widget.onOpenChat(f),
            ),
            const SizedBox(width: 8),
            GlyphButton(
              Icons.home_outlined,
              size: 32,
              tooltip: 'Visit city',
              onTap: () async {
                if (await visitCity(context, _ctrl, f)) widget.onOpenChat(f);
              },
            ),
            const SizedBox(width: 8),
            GlyphButton(
              Icons.sports_martial_arts,
              size: 32,
              tooltip: 'Challenge',
              onTap: () => challengeFriend(context, _ctrl, f),
            ),
            const SizedBox(width: 8),
            GlyphButton(
              Icons.close,
              size: 32,
              tooltip: 'Remove friend',
              onTap: () => _remove(f),
            ),
          ],
        ),
      ),
    );
  }
}
