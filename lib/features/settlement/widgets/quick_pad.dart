import 'package:flutter/material.dart' hide Text;

import '../../../core/theme/ui_kit.dart';
import '../../../core/theme/ui_art.dart';
import '../../../core/theme/voxel_kit.dart';
import '../../../core/theme/voxel_icons.dart';
import 'voxel_hud.dart';
import '../../../core/ui/game_text.dart';

/// One button on a [QuickRail].
class QuickPadItem {
  final IconData icon;

  /// Printed under the glyph and read out as the button's accessible name.
  final String label;

  final VoidCallback onTap;

  /// Drawn as a badge on the tile's corner when > 0 — unread events, claimable
  /// tasks, items in the bag.
  final int badge;

  /// Fills the tile amber. For the destination you are already looking at, or a
  /// state the player has to come back to.
  final bool active;

  /// When set, wraps this tile in a [KeyedSubtree] carrying the key — lets
  /// the guided tutorial's [IntroSpotlightOverlay] find and light up this
  /// exact tile (see [IntroSpotlightAnchors]).
  final Key? anchorKey;

  /// The button's own colour; null picks one by [label] (see [_accentFor]).
  final Color? accent;

  /// Drawn as the compass-and-globe button instead of a round iron one (the
  /// main tile of the bottom-left corner).
  final bool compass;

  const QuickPadItem(
    this.icon,
    this.label,
    this.onTap, {
    this.badge = 0,
    this.active = false,
    this.anchorKey,
    this.accent,
    this.compass = false,
  });
}

/// A ROW (or column) OF THE SETTLEMENT'S CONTROLS — round, colour-coded gem buttons:
/// each function has its own colour, amber when [QuickPadItem.active].
///
/// The main screen lays them out the way Forge of Empires does (user
/// 2026-09-19): the three places you go to constantly — Build, Monsters, Map —
/// as a HORIZONTAL row at the bottom right, and Social at the bottom left with
/// a [QuickDock] unfolding towards the right for everything else.
class QuickRail extends StatelessWidget {
  final List<QuickPadItem> items;
  final Axis axis;

  const QuickRail({
    super.key,
    required this.items,
    this.axis = Axis.horizontal,
  });

  static const double tile = 64;
  static const double gap = 10;

  @override
  Widget build(BuildContext context) => Flex(
    direction: axis,
    mainAxisSize: MainAxisSize.min,
    children: [
      for (var i = 0; i < items.length; i++) ...[
        if (i > 0)
          SizedBox(
            width: axis == Axis.horizontal ? gap : 0,
            height: axis == Axis.vertical ? gap : 0,
          ),
        _anchored(items[i]),
      ],
    ],
  );

  static Widget _anchored(QuickPadItem item) {
    final t = _QuickTile(item: item);
    final key = item.anchorKey;
    return key == null ? t : KeyedSubtree(key: key, child: t);
  }
}

/// How far a button's hard shadow (3 + 6 px offset, 8 blur) and its corner badge
/// hang outside it — the room the drawer keeps free so neither is clipped.
const double _kHang = 14;

/// A clip that keeps the sides but lets a child paint [_kHang] above and below.
class _VerticalRoom extends CustomClipper<Rect> {
  const _VerticalRoom();

  @override
  Rect getClip(Size size) =>
      Rect.fromLTRB(0, -_kHang, size.width, size.height + _kHang);

  @override
  bool shouldReclip(covariant CustomClipper<Rect> oldClipper) => false;
}

/// SOCIAL, AND A DOOR TO THE REST (user 2026-09-19): the main tile stands at
/// the left edge; beside it a slim fold button opens a row to the RIGHT with
/// every other button ([more]) and closes it again. While it is closed, what
/// waits behind it — new bag items, claimable tasks — is counted on the fold
/// button, so nothing goes unseen just because it is folded away.
class QuickDock extends StatefulWidget {
  final QuickPadItem main;
  final List<QuickPadItem> more;

  /// Standing at the RIGHT edge: the row unfolds to the left and the fold tab
  /// sits on the main tile's left (user 2026-12-05: a second drawer on the right).
  final bool mirrored;

  /// When given, the parent owns the open state (so the two drawers can close
  /// each other); otherwise the dock keeps it itself.
  final bool? open;
  final VoidCallback? onToggle;

  /// The widest the unfolded row may be, so it scrolls instead of overflowing.
  final double? maxRowWidth;

  const QuickDock({
    super.key,
    required this.main,
    required this.more,
    this.mirrored = false,
    this.open,
    this.onToggle,
    this.maxRowWidth,
  });

  @override
  State<QuickDock> createState() => _QuickDockState();
}

class _QuickDockState extends State<QuickDock> {
  bool _openLocal = false;
  bool get _open => widget.open ?? _openLocal;
  void _toggle() {
    if (widget.onToggle != null) {
      widget.onToggle!();
    } else {
      setState(() => _openLocal = !_openLocal);
    }
  }

  @override
  Widget build(BuildContext context) {
    final mirrored = widget.mirrored;
    final hidden = widget.more.fold<int>(0, (n, i) => n + i.badge);
    // No door when there's nothing behind it (2026-10-01: the tutorial's own
    // solo hand-off hands this dock just its one lit tile, `more: []` — a
    // chevron that unfolds into empty space invites a tap for nothing).
    if (widget.more.isEmpty) return QuickRail._anchored(widget.main);
    // BOTTOM-aligned (user 2026-11-04: the small icons must stand on the same
    // line as the ones on the right, not float at the big compass's middle);
    // the fold plate is centred on that one line of tiles.
    final children = <Widget>[
        QuickRail._anchored(widget.main),
        // Beside the compass, no longer tucked over its edge (user 2026-11-12:
        // "der Aufklappbutton sollte nicht den andern Button überlagern").
        const SizedBox(width: QuickRail.gap),
        _foldButton(hidden),
        // Clipped to the row's own WIDTH while it animates, but free above and
        // below (user 2026-09-28: "die Notification ist abgeschnitten und unten
        // der Schatten von den Icons"): the badge on a button's corner and its
        // hard shadow hang outside the row. The room is a CLIP allowance, not
        // padding — padding made the open row taller, and the buttons on the
        // left are centred on it, so they climbed (user, same day: "die Buttons
        // links wandern nach oben"). Nothing here may change the row's height.
        ClipRect(
          clipper: const _VerticalRoom(),
          child: AnimatedSize(
            duration: const Duration(milliseconds: 200),
            curve: Curves.easeOut,
            alignment: mirrored ? Alignment.centerRight : Alignment.centerLeft,
            // The row stays MOUNTED either way (user 2026-09-29: "beim
            // Zuklappen fehlt die Animation"): an `Align` with a widthFactor
            // keeps the row's own laid-out size honest (0 when closed) without
            // tearing it down, so AnimatedSize has something real to shrink.
            child: Align(
              alignment: mirrored ? Alignment.bottomRight : Alignment.bottomLeft,
              widthFactor: _open ? 1 : 0,
              heightFactor: 1,
              child: Padding(
                // Right: room for a badge that hangs past the last button.
                // Left: the same gap as between the compass and the fold tab.
                padding: EdgeInsets.only(
                  left: mirrored ? _kHang : QuickRail.gap,
                  right: mirrored ? QuickRail.gap : _kHang,
                ),
                child: widget.maxRowWidth == null
                    ? QuickRail(items: widget.more)
                    : ConstrainedBox(
                        constraints: BoxConstraints(
                          maxWidth: widget.maxRowWidth!,
                        ),
                        child: SingleChildScrollView(
                          scrollDirection: Axis.horizontal,
                          clipBehavior: Clip.none,
                          reverse: mirrored,
                          child: QuickRail(items: widget.more),
                        ),
                      ),
              ),
            ),
          ),
        ),
      ];
    return Row(
      crossAxisAlignment: CrossAxisAlignment.end,
      mainAxisSize: MainAxisSize.min,
      children: mirrored ? children.reversed.toList() : children,
    );
  }

  /// A small round tab beside the Social button: ▸ closed, ◂ open (amber). Much
  /// smaller than the buttons it opens (user 2026-09-22: "kleiner sein, weniger
  /// hoch") — it is a door, not a destination — and centred on their row.
  Widget _foldButton(int hidden) => Semantics(
    label: _open ? 'Fold away' : 'More buttons',
    button: true,
    child: SizedBox(
      width: 34,
      height: 34,
      child: Stack(
        clipBehavior: Clip.none,
        children: [
          Positioned.fill(
            child: VoxelCell(
              tile: true,
              onTap: _toggle,
              padding: EdgeInsets.zero,
              child: Center(
                child: PixelIcon(
                  (_open != widget.mirrored)
                      ? Icons.chevron_left
                      : Icons.chevron_right,
                  size: 16,
                  color: UiPalette.text,
                ),
              ),
            ),
          ),
          if (!_open && hidden > 0)
            Positioned(
              top: -8,
              right: widget.mirrored ? null : -8,
              left: widget.mirrored ? -8 : null,
              child: _badge(hidden),
            ),
        ],
      ),
    ),
  );
}

/// The count tag: the same square voxel tag as the bell's and the tasks' (user
/// 2026-11-30: the round, cream-rimmed one did not fit the UI).
Widget _badge(int count) => Container(
  constraints: const BoxConstraints(minWidth: 18),
  height: 18,
  padding: const EdgeInsets.symmetric(horizontal: 4),
  alignment: Alignment.center,
  decoration: ShapeDecoration(
    color: UiPalette.warn,
    shape: const VoxelShape(notch: 1),
  ),
  child: Text(
    count > 99 ? '99+' : '$count',
    style: Voxel.text(size: 13, color: UiPalette.ink),
  ),
);

/// A ROUND GEM BUTTON: the accent colour lit from the top left, a cream rim, a
/// glossy highlight across the top and a hard shadow underneath, the glyph big and
/// white (ink on the light amber ones). Icon only; the label is the accessible
/// name and the tooltip.
class _QuickTile extends StatelessWidget {
  final QuickPadItem item;

  const _QuickTile({required this.item});

  @override
  Widget build(BuildContext context) {
    final lit = item.active;
    const d = QuickRail.tile;
    // The compass tile is Manage, drawn as a globe (user 2026-11-08); the rest
    // wear their pixel glyph, or the flat icon where there is none.
    final pxName = UiArt.iconPxFor(item.compass ? 'Expedition' : item.label);
    // "Daily tasks" is too long for one fixed size on the plate.
    final shown = item.compass
        ? 'Expedition'
        : (item.label == 'Daily tasks' ? 'Tasks' : item.label);
    return Semantics(
      label: item.label,
      button: true,
      child: Tooltip(
        message: item.label,
        child: SizedBox(
          width: d,
          height: d,
          child: Stack(
            clipBehavior: Clip.none,
            children: [
              Positioned.fill(
                // VOXEL BLOCK (user 2026-11-08): a stepped plate, amber while it
                // is the place you are in, the pixel glyph over its label.
                child: VoxelCell(
                  tile: true,
                  onTap: item.onTap,
                  color: lit ? UiPalette.goldDeep : null,
                  // Room for the plate's lit rim at the sides and its dark foot
                  // at the bottom, so a label never runs into either (user
                  // 2026-11-12).
                  padding: const EdgeInsets.fromLTRB(7, 5, 7, 8),
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      Expanded(
                        child: Center(
                          child: pxName != null
                              ? VoxelHud.px(pxName, 36)
                              : PixelIcon(
                                  item.icon,
                                  size: 26,
                                  color: UiPalette.text,
                                ),
                        ),
                      ),
                      // ONE size for every label (user 2026-11-12): sized so the
                      // longest ("Expedition") fits the plate; no per-label
                      // shrinking, which made them all different.
                      Text(
                        shown,
                        maxLines: 1,
                        softWrap: false,
                        overflow: TextOverflow.visible,
                        style: Voxel.text(size: 10, color: UiPalette.text),
                      ),
                    ],
                  ),
                ),
              ),
              if (item.badge > 0)
                Positioned(top: -5, right: -5, child: _badge(item.badge)),
            ],
          ),
        ),
      ),
    );
  }
}
