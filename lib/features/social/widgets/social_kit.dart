import 'package:flutter/material.dart' hide Text;

import '../../../core/theme/ui_kit.dart';
import '../../../core/theme/ui_theme.dart';
import '../../../core/ui/pressable.dart';
import '../models/pvp_match.dart';
import '../../../core/theme/voxel_kit.dart' show vr;
import '../../../core/ui/game_text.dart';
import '../../avatar/avatar_service.dart';
import '../../avatar/player_portrait.dart';

/// The small parts every Social pane is built from, in the cream kit: a round
/// avatar (there are no profile pictures — the initial on a colour the name
/// picks), a red count badge, and the two button looks (gold, tile).

const List<Color> _avatarColors = [
  Color(0xFFE25822),
  Color(0xFF018ABE),
  Color(0xFF3BAE78),
  Color(0xFF8E5BB5),
  Color(0xFFD99A22),
  Color(0xFF6B5B95),
  Color(0xFFC2417A),
  Color(0xFF4F8A8B),
];

/// A player's avatar: the monster portrait they picked from their bestiary,
/// otherwise the first letter of [name] on a colour derived
/// from the name, so the same person always looks the same.
///
/// [SocialAvatar.letter] never looks anything up — for things that are not
/// players (a guild's emblem).
class SocialAvatar extends StatefulWidget {
  final String name;
  final double size;
  final bool _player;

  const SocialAvatar(this.name, {super.key, this.size = 34}) : _player = true;
  const SocialAvatar.letter(this.name, {super.key, this.size = 34})
    : _player = false;

  @override
  State<SocialAvatar> createState() => _SocialAvatarState();
}

class _SocialAvatarState extends State<SocialAvatar> {
  PortraitRef? _ref;

  @override
  void initState() {
    super.initState();
    if (widget._player) {
      AvatarService.instance.addListener(_changed);
      _lookUp();
    }
  }

  @override
  void didUpdateWidget(SocialAvatar old) {
    super.didUpdateWidget(old);
    if (widget._player && old.name != widget.name) {
      _ref = null;
      _lookUp();
    }
  }

  @override
  void dispose() {
    if (widget._player) AvatarService.instance.removeListener(_changed);
    super.dispose();
  }

  /// Takes what is already known; otherwise asks (batched, see [AvatarService]).
  void _lookUp() {
    final svc = AvatarService.instance;
    final hit = svc.peek(widget.name);
    if (hit.known) {
      _ref = hit.ref;
      return;
    }
    final asked = widget.name;
    svc.fetch(asked).then((ref) {
      if (mounted && widget.name == asked && ref != _ref) {
        setState(() => _ref = ref);
      }
    });
  }

  /// Someone saved a new portrait (mine, from the picker).
  void _changed() {
    final hit = AvatarService.instance.peek(widget.name);
    if (mounted && hit.known && hit.ref != _ref) {
      setState(() => _ref = hit.ref);
    }
  }

  @override
  Widget build(BuildContext context) {
    final name = widget.name;
    final size = widget.size;
    final ref = _ref;
    if (ref != null) {
      return Container(
        width: size,
        height: size,
        decoration: BoxDecoration(
          color: UiPalette.tan.withValues(alpha: 0.35),
          border: Border.all(color: UiPalette.tan, width: 1.5),
        ),
        child: PortraitView(ref: ref, size: size - 3),
      );
    }
    final seed = name.codeUnits.fold<int>(0, (a, b) => (a * 31 + b) & 0xFFFF);
    final color = _avatarColors[seed % _avatarColors.length];
    final letter = name.isEmpty ? '?' : name.characters.first.toUpperCase();
    return Container(
      width: size,
      height: size,
      alignment: Alignment.center,
      decoration: BoxDecoration(
        shape: BoxShape.rectangle,
        gradient: RadialGradient(
          center: const Alignment(-0.3, -0.45),
          colors: [Color.lerp(color, Colors.white, 0.3)!, color],
        ),
        border: Border.all(color: UiPalette.tan, width: 1.5),
      ),
      child: Text(
        letter,
        style: TextStyle(
          color: Colors.white,
          fontSize: size * 0.44,
          fontWeight: FontWeight.w400,
          shadows: const [
            Shadow(color: Color(0x59000000), offset: Offset(0, 1)),
          ],
        ),
      ),
    );
  }
}

/// A raised row tile — the shape of every list entry.
Widget socialRow({
  required Widget child,
  bool lit = false,
  bool warm = false,
  double height = 46,
  EdgeInsetsGeometry padding = const EdgeInsets.symmetric(horizontal: 10),
  VoidCallback? onTap,
}) {
  // [height] is the row's height at the reference text size; larger text
  // makes the row taller instead of overflowing it (UI pass 2026-12-24).
  final body = Container(
    constraints: BoxConstraints(minHeight: height),
    padding: padding,
    decoration: warm
        ? BoxDecoration(
            borderRadius: vr(12),
            gradient: LinearGradient(
              begin: Alignment.topCenter,
              end: Alignment.bottomCenter,
              colors: [
                UiPalette.gold.withValues(alpha: 0.42),
                UiPalette.gold.withValues(alpha: 0.3),
              ],
            ),
            boxShadow: const [
              BoxShadow(color: UiPalette.tanShadow, offset: Offset(0, 3)),
            ],
          )
        : raisedTile(lit: lit),
    child: child,
  );
  return onTap == null ? body : Pressable(onTap: onTap, child: body);
}

/// A small caps section label, with an optional trailing widget.
Widget socialSection(String text, {Widget? trailing}) => Padding(
  padding: const EdgeInsets.only(bottom: 8),
  child: Row(
    children: [
      Expanded(
        child: Text(
          text.toUpperCase(),
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
          style: TextStyle(
            fontSize: 10,
            fontWeight: FontWeight.w400,
            letterSpacing: 0.9,
            color: UiPalette.accent,
          ),
        ),
      ),
      // A wide trailing control yields on a narrow phone (UI pass 2026-12-24).
      if (trailing != null)
        Flexible(
          child: FittedBox(
            fit: BoxFit.scaleDown,
            alignment: Alignment.centerRight,
            child: trailing,
          ),
        ),
    ],
  ),
);

/// A muted line for an empty list.
Widget socialHint(String text) => Padding(
  padding: const EdgeInsets.symmetric(vertical: 10),
  child: Text(text, style: Ui.dim(size: 12).copyWith(color: UiPalette.textSoft)),
);

/// "Name · 1240 · 12W 5L" — the one way a player's record reads.
String recordLine(int rating, int wins, int losses) =>
    '$rating · ${wins}W ${losses}L';

/// Where the other player is in a match, as a small chip — the same words in
/// every list and in the lobby: "Not yet accepted", "Accepted — not in the
/// lobby", "Waiting in the lobby", "Ready". Gold when they are waiting on you
/// (in the lobby), green when they are ready, quiet before that.
class StageChip extends StatelessWidget {
  final PvpOpponentStage stage;

  const StageChip(this.stage, {super.key});

  @override
  Widget build(BuildContext context) {
    final waiting = stage == PvpOpponentStage.inLobby;
    final ready = stage == PvpOpponentStage.ready;
    final live = stage == PvpOpponentStage.inBattle;
    final Color fill = ready
        ? UiPalette.better.withValues(alpha: 0.18)
        : (waiting || live)
        ? UiPalette.gold.withValues(alpha: 0.4)
        : Colors.transparent;
    final Color edge = ready
        ? UiPalette.better
        : (waiting || live)
        ? UiPalette.goldDeep
        : UiPalette.tan.withValues(alpha: 0.55);
    final Color ink = ready
        ? UiPalette.better
        : (waiting || live)
        ? UiPalette.accent
        : UiPalette.textFaint;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
      decoration: BoxDecoration(
        color: fill,
        borderRadius: vr(8),
        border: Border.all(color: edge),
      ),
      child: Text(
        stage.label,
        maxLines: 1,
        style: Ui.dim(
          size: 10,
        ).copyWith(color: ink, fontWeight: FontWeight.w400),
      ),
    );
  }
}
