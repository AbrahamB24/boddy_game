import 'package:flutter/material.dart' hide Text;

import '../ui/game_text.dart';
import '../ui/pressable.dart';
import 'ui_kit.dart';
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
        color: UiPalette.warn,
        borderRadius: vr(9),
      ),
      // Dark ink on the coral (UX pass 2026-11-25): white on #FF8A5C measured
      // ~2.3:1 at 10 px; ink reads ~7:1.
      child: Text(
        count > 99 ? '99+' : '$count',
        style: const TextStyle(
          color: UiPalette.ink,
          fontSize: 11,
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

  /// Fixed height; null = as tall as its content (plus [padding]);
  /// double.infinity = fills the height it is given.
  final double? height;
  final double fontSize;
  final EdgeInsetsGeometry padding;

  /// Fills the width it is given.
  final bool expand;

  /// The destructive variant (a confirm that deletes or resets).
  final bool danger;

  /// A glyph before the label, and a quieter second line under it (a cost, a
  /// duration).
  final IconData? icon;
  final String? sub;

  /// Draws [sub] in the warning colour (a cost you cannot pay).
  final bool subWarn;

  const GoldButton(
    this.label, {
    super.key,
    this.onTap,
    this.height = 38, // touch target (UX pass 2026-11-26, was 30)
    this.fontSize = 12,
    this.padding = const EdgeInsets.symmetric(horizontal: 14),
    this.expand = false,
    this.danger = false,
    this.icon,
    this.sub,
    this.subWarn = false,
  });

  @override
  Widget build(BuildContext context) {
    final ink = danger ? UiPalette.ink : goldButtonInk(active: onTap != null);
    return Pressable(
      onTap: onTap,
      child: Container(
        width: expand ? double.infinity : null,
        height: height,
        padding: height == null
            ? padding.add(const EdgeInsets.symmetric(vertical: 8))
            : padding,
        alignment: Alignment.center,
        decoration: danger
            ? voxelButtonDecoration(fill: onTap != null ? UiPalette.warn : null)
            : goldButton(active: onTap != null),
        child: FittedBox(
          fit: BoxFit.scaleDown,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  if (icon != null) ...[
                    PixelIcon(icon, size: fontSize + 3, color: ink),
                    const SizedBox(width: 4),
                  ],
                  Text(
                    label,
                    maxLines: 1,
                    textAlign: TextAlign.center,
                    style: TextStyle(
                      color: ink,
                      fontSize: fontSize,
                      height: sub == null ? null : 1.1,
                      fontWeight: FontWeight.w400,
                    ),
                  ),
                ],
              ),
              if (sub != null)
                Text(
                  sub!,
                  maxLines: 1,
                  textAlign: TextAlign.center,
                  style: TextStyle(
                    color: subWarn ? UiPalette.warn : ink.withValues(alpha: 0.8),
                    fontSize: 12,
                    height: 1.1,
                    fontWeight: FontWeight.w400,
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }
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
    this.height = 38, // touch target (UX pass 2026-11-26, was 30)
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
            PixelIcon(icon, size: fontSize + 3, color: UiPalette.text),
            const SizedBox(width: 6),
          ],
          Text(
            label,
            maxLines: 1,
            style: TextStyle(
              color: UiPalette.text,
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

  /// A chosen toggle (a pane that is open): [selectedTab] plate, not gold.
  final bool selected;

  /// The destructive variant (delete a row): the warning plate, dark glyph.
  final bool danger;

  const GlyphButton(
    this.icon, {
    super.key,
    this.onTap,
    this.tooltip,
    this.size = 38, // touch target (UX pass 2026-11-26, was 30)
    this.badge = 0,
    this.gold = false,
    this.selected = false,
    this.danger = false,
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
            decoration: danger
                ? voxelButtonDecoration(fill: onTap != null ? UiPalette.warn : null)
                : gold
                ? goldButton()
                : selected
                ? selectedTab()
                : menuButton(),
            child: PixelIcon(
              icon,
              size: size * 0.56,
              // Dark ink on gold, as on GoldButton: white on gold measured
              // ~1.9:1 (UX pass 2026-11-25).
              color: gold || danger
                  ? goldButtonInk(active: onTap != null)
                  : selected
                  ? selectedTabInk
                  : UiPalette.text,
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

/// THE CANCEL MARK of a running job (a mating, an incubation): a bare X with no
/// plate behind it, the same on every page (user 2026-12-06). It stands for
/// "stop this", not for "close a window", so it is quiet until it is needed.
class CancelGlyph extends StatelessWidget {
  final VoidCallback? onTap;
  final String label;
  final double size;

  const CancelGlyph({
    super.key,
    required this.onTap,
    this.label = 'Cancel',
    this.size = 28,
  });

  @override
  Widget build(BuildContext context) => Semantics(
    label: label,
    button: true,
    child: Pressable(
      behavior: HitTestBehavior.opaque,
      onTap: onTap,
      child: SizedBox(
        width: size,
        height: size,
        child: Center(
          child: PixelIcon(
            Icons.close,
            size: size * 0.62,
            color: onTap == null ? UiPalette.textFaint : UiPalette.textSoft,
          ),
        ),
      ),
    ),
  );
}
