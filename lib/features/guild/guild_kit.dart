import 'package:flutter/material.dart' hide Text;

import '../../core/theme/ui_kit.dart';
import '../../core/theme/ui_theme.dart';
import '../../core/theme/voxel_icons.dart';
import '../../core/theme/voxel_kit.dart' show vr;
import '../../core/ui/feel.dart';
import '../../core/ui/game_text.dart';
import '../../core/ui/pressable.dart';
import '../creatures/widgets/creature_sprite.dart';

// Small shared bricks of the Social and Guild screens (the 2026-12 redesign):
// text in the kit's three weights, status chips, pips, a reward tile in the
// look of the bag, and a monster picture. Nothing here has any logic.

/// A line of text in the kit's faces. [dim] = soft weight.
Widget gt(
  String s, {
  double size = 12.5,
  Color? color,
  bool dim = false,
  TextAlign? align,
  int? lines,
}) => Text(
  s,
  textAlign: align,
  maxLines: lines,
  overflow: lines == null ? null : TextOverflow.ellipsis,
  style: (dim ? Ui.dim(size: size) : Ui.label(size: size)).copyWith(
    color: color ?? (dim ? UiPalette.textSoft : UiPalette.text),
  ),
);

/// The pale gold of gold-as-writing (numbers, ratings).
Widget goldText(String s, {double size = 12, int? lines}) =>
    gt(s, size: size, color: UiPalette.goldInk, lines: lines);

/// A caps micro label.
Widget microLabel(String s) => gt(s.toUpperCase(), size: 10, color: UiPalette.accent);

Widget gChip(
  String text, {
  Color? ink,
  Color? edge,
  Color? fill,
  double size = 10,
}) => Container(
  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
  decoration: BoxDecoration(
    color: fill,
    borderRadius: vr(8),
    border: Border.all(color: edge ?? UiPalette.tan.withValues(alpha: 0.55)),
  ),
  child: Text(
    text,
    maxLines: 1,
    overflow: TextOverflow.ellipsis,
    style: Ui.dim(size: size).copyWith(color: ink ?? UiPalette.textSoft),
  ),
);

Widget goodChip(String text) => gChip(
  text,
  ink: UiPalette.better,
  edge: UiPalette.better,
  fill: UiPalette.better.withValues(alpha: 0.16),
);

Widget goldChip(String text) => gChip(
  text,
  ink: UiPalette.accent,
  edge: UiPalette.goldDeep,
  fill: UiPalette.gold.withValues(alpha: 0.4),
);

Widget warnChip(String text) => gChip(
  text,
  ink: UiPalette.warn,
  edge: UiPalette.warn,
  fill: UiPalette.warn.withValues(alpha: 0.14),
);

/// A row of small squares: marks, tries, helps. [on] of [total] are lit.
Widget pips(int on, int total, {double size = 11, Color? color}) => Row(
  mainAxisSize: MainAxisSize.min,
  children: [
    for (var i = 0; i < total; i++)
      Container(
        width: size,
        height: size,
        margin: const EdgeInsets.only(right: 3),
        decoration: BoxDecoration(
          color: i < on ? (color ?? UiPalette.gold) : UiPalette.well,
          border: Border.all(
            color: i < on
                ? UiPalette.goldDeep
                : UiPalette.tan.withValues(alpha: 0.5),
          ),
        ),
      ),
  ],
);

/// A reward or cost: picture, name, count — the look of a bag tile.
Widget rewardTile(
  String iconName,
  String name,
  String count, {
  double w = 78,
  double h = 66,
  bool lit = false,
}) => Container(
  width: w,
  height: h,
  padding: const EdgeInsets.fromLTRB(4, 4, 4, 3),
  decoration: raisedTile(lit: lit, radius: 9),
  child: FittedBox(
    fit: BoxFit.scaleDown,
    child: Column(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        GameIcon(iconName, size: h < 62 ? 22 : 26),
        const SizedBox(height: 1),
        gt(name, size: 10.5),
        gt(count, size: 10, color: UiPalette.textFaint),
      ],
    ),
  ),
);

/// A tile that follows its content's height.
Widget flexTile({
  required Widget child,
  bool lit = false,
  EdgeInsetsGeometry pad = const EdgeInsets.all(10),
}) => Container(padding: pad, decoration: raisedTile(lit: lit), child: child);

/// A monster picture from its sprite URL (null = an empty box).
Widget monsterPicture(String? url, double size) => SizedBox(
  width: size,
  height: size,
  child: url == null ? null : CreatureSprite(url: url, width: size, height: size),
);

/// A small "online"/status square.
Widget statusDot({Color? color}) => Container(
  width: 10,
  height: 10,
  decoration: BoxDecoration(
    color: color ?? UiPalette.better,
    border: Border.all(color: UiPalette.tanShadow, width: 2),
  ),
);

/// One navigation row of the guild's left rail.
class RailItem extends StatelessWidget {
  final String label;
  final String iconName;
  final bool selected;
  final int badge;
  final VoidCallback onTap;

  /// Icon only (a COMPACT page): the label becomes a tooltip and the badge a
  /// corner dot, so the rail shrinks to the width of a finger.
  final bool compact;

  const RailItem({
    super.key,
    required this.label,
    required this.iconName,
    required this.selected,
    required this.onTap,
    this.badge = 0,
    this.compact = false,
  });

  // A tab like KitTabs: the press travels down, and changing the page clicks
  // with the tab sound (it was a bare GestureDetector: silent and motionless).
  @override
  Widget build(BuildContext context) => Pressable(
    sound: false,
    onTap: () {
      if (!selected) Feel.sfx(Sfx.uiTab);
      onTap();
    },
    child: Container(
      height: compact ? UiTouch.minLow : 34,
      padding: EdgeInsets.symmetric(horizontal: compact ? 0 : 9),
      decoration: selected ? selectedTab() : null,
      child: compact
          ? Tooltip(
              message: label,
              child: Stack(
                alignment: Alignment.center,
                children: [
                  GameIcon(iconName, size: 20),
                  if (badge > 0)
                    Positioned(
                      right: 4,
                      top: 2,
                      child: _RailBadge(badge),
                    ),
                ],
              ),
            )
          : Row(
        children: [
          GameIcon(iconName, size: 18),
          const SizedBox(width: 8),
          Expanded(
            child: gt(
              label,
              size: 12.5,
              color: selected ? selectedTabInk : UiPalette.textSoft,
              lines: 1,
            ),
          ),
          if (badge > 0) _RailBadge(badge),
        ],
      ),
    ),
  );
}

class _RailBadge extends StatelessWidget {
  final int count;
  const _RailBadge(this.count);

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 1),
    decoration: BoxDecoration(color: UiPalette.warn, borderRadius: vr(6)),
    child: Text(
      count > 99 ? '99+' : '$count',
      style: Ui.label(size: 10).copyWith(color: UiPalette.ink),
    ),
  );
}
