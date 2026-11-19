import 'package:flutter/material.dart' hide Text;

import '../ui/game_text.dart';
import '../ui/pressable.dart';
import 'cream_kit.dart';
import 'strategy_theme.dart' show voxelButtonDecoration;
import 'voxel_icons.dart';
import 'voxel_kit.dart' show vr;

// The button family of the whole app (was Social* in social_kit.dart):
//  * [GoldButton]  - the one primary action,
//  * [TileButton]  - the secondary action next to it,
//  * [GlyphButton] - a round glyph button for small row actions,
//  * [CountBadge]  - the red number that says "this is waiting for you".

/// The red number that says "this is waiting for you". Renders nothing at 0.
class CountBadge extends StatelessWidget {
  final int count;

  const CountBadge(this.count, {super.key});

  @override
  Widget build(BuildContext context) {
    if (count <= 0) return const SizedBox.shrink();
    return Container(
      constraints: const BoxConstraints(minWidth: 17),
      height: 17,
      padding: const EdgeInsets.symmetric(horizontal: 5),
      alignment: Alignment.center,
      decoration: BoxDecoration(
        color: CreamPalette.warn,
        borderRadius: vr(9),
      ),
      child: Text(
        '$count',
        style: const TextStyle(
          color: Colors.white,
          fontSize: 10,
          fontWeight: FontWeight.w400,
          height: 1.1,
        ),
      ),
    );
  }
}

/// A gold pill button — the one look for the action that matters.
class GoldButton extends StatelessWidget {
  final String label;
  final VoidCallback? onTap;
  final double height;
  final double fontSize;
  final EdgeInsetsGeometry padding;

  /// Fills the width it is given.
  final bool expand;

  /// The destructive variant (a confirm that deletes or resets).
  final bool danger;

  const GoldButton(
    this.label, {
    super.key,
    this.onTap,
    this.height = 30,
    this.fontSize = 12,
    this.padding = const EdgeInsets.symmetric(horizontal: 14),
    this.expand = false,
    this.danger = false,
  });

  @override
  Widget build(BuildContext context) => Pressable(
    onTap: onTap,
    child: Container(
      width: expand ? double.infinity : null,
      height: height,
      padding: padding,
      alignment: Alignment.center,
      decoration: danger
          ? voxelButtonDecoration(fill: onTap != null ? CreamPalette.warn : null)
          : goldButton(active: onTap != null),
      child: Text(
        label,
        maxLines: 1,
        style: TextStyle(
          color: danger ? CreamPalette.ink : goldButtonInk(active: onTap != null),
          fontSize: fontSize,
          fontWeight: FontWeight.w400,
        ),
      ),
    ),
  );
}

/// A raised tile button — the secondary action next to a gold one.
class TileButton extends StatelessWidget {
  final String label;
  final IconData? icon;
  final VoidCallback? onTap;
  final double height;
  final double fontSize;
  final int badge;
  final bool expand;

  const TileButton(
    this.label, {
    super.key,
    this.icon,
    this.onTap,
    this.height = 30,
    this.fontSize = 12,
    this.badge = 0,
    this.expand = false,
  });

  @override
  Widget build(BuildContext context) => Pressable(
    onTap: onTap,
    child: Container(
      width: expand ? double.infinity : null,
      alignment: expand ? Alignment.center : null,
      height: height,
      padding: const EdgeInsets.symmetric(horizontal: 12),
      decoration: menuButton(locked: onTap == null),
      child: Row(
        mainAxisSize: expand ? MainAxisSize.max : MainAxisSize.min,
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          if (icon != null) ...[
            PixelIcon(icon, size: fontSize + 3, color: CreamPalette.text),
            const SizedBox(width: 6),
          ],
          Text(
            label,
            maxLines: 1,
            style: TextStyle(
              color: CreamPalette.text,
              fontSize: fontSize,
              fontWeight: FontWeight.w400,
            ),
          ),
          if (badge > 0) ...[const SizedBox(width: 6), CountBadge(badge)],
        ],
      ),
    ),
  );
}

/// A round raised button holding a glyph — the small actions on a row. A
/// [badge] rides on its corner.
class GlyphButton extends StatelessWidget {
  final IconData icon;
  final VoidCallback? onTap;
  final String? tooltip;
  final double size;
  final int badge;
  final bool gold;

  const GlyphButton(
    this.icon, {
    super.key,
    this.onTap,
    this.tooltip,
    this.size = 30,
    this.badge = 0,
    this.gold = false,
  });

  @override
  Widget build(BuildContext context) {
    Widget button = Pressable(
      onTap: onTap,
      child: Stack(
        clipBehavior: Clip.none,
        children: [
          Container(
            width: size,
            height: size,
            alignment: Alignment.center,
            decoration: gold ? goldButton() : menuButton(),
            child: PixelIcon(
              icon,
              size: size * 0.56,
              color: gold ? CreamPalette.text : CreamPalette.text,
            ),
          ),
          if (badge > 0)
            Positioned(right: -6, top: -6, child: CountBadge(badge)),
        ],
      ),
    );
    if (tooltip != null) button = Tooltip(message: tooltip!, child: button);
    return button;
  }
}
