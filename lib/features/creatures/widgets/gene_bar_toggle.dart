import 'package:flutter/material.dart' hide Text;
import '../../../core/theme/ui_theme.dart';
import '../../../core/ui/pressable.dart';
import '../../../core/theme/voxel_icons.dart';
import '../../../core/ui/game_text.dart';

/// Dark ink for what sits on the lit (selected) segment — never light on gold.
const Color _onLit = Color(0xFF2B1A0E);

/// The track of a segmented switch: ONE outline around the whole group, the
/// segments inside it set apart by a gap. (Before, every segment drew its own
/// dark voxel outline, even unselected, and the outlines touched — the buttons
/// looked fused. User 2026-12-06.)
Widget _segTrack(Color inkFaint, List<Widget> segments) => Container(
  height: 26,
  padding: const EdgeInsets.all(2),
  decoration: ShapeDecoration(
    color: const Color(0x33000000),
    shape: Ui.facet(
      radius: 11,
      side: BorderSide(color: inkFaint.withValues(alpha: 0.45)),
    ),
  ),
  child: Row(
    mainAxisSize: MainAxisSize.min,
    children: [
      for (var i = 0; i < segments.length; i++) ...[
        if (i > 0) const SizedBox(width: 4),
        segments[i],
      ],
    ],
  ),
);

/// One segment: the selected one is a lit plate in the accent colour (edge in
/// the same colour, so no dark outline), the others are bare — no plate, no
/// outline — so what is chosen is the only thing that stands out.
Widget _segCell({
  required bool active,
  required Color accent,
  required VoidCallback onTap,
  required EdgeInsets padding,
  required Widget child,
}) => Pressable(
  behavior: HitTestBehavior.opaque,
  onTap: onTap,
  child: Container(
    height: double.infinity,
    padding: padding,
    alignment: Alignment.center,
    decoration: active
        ? ShapeDecoration(
            color: accent,
            shape: Ui.facet(radius: 9, side: BorderSide(color: accent)),
          )
        : null,
    child: child,
  ),
);

/// WHAT THE BARS MEASURE — a two-segment switch over any stat table (user
/// 2026-07-27: "lvl 1 und das Icon sollen klickbar sein. Wenn ich das level up
/// icon anklicke, dann sollen die Balken für dies erscheinen").
///
/// The two captions were labels: "lvl 1" over the starting value and the
/// level-up glyph over the growth per level. Only the first had bars, so the
/// growth column was fourteen numbers to compare by reading — exactly the job
/// the bars exist to save you.
///
/// Now they are the control. It is drawn as a SEGMENTED CONTROL — a bordered
/// track with the live half filled — because a caption that merely changes
/// colour when tapped never looks tappable before the first tap.
///
/// The numbers do not move: both genes stay printed on every row. Only which
/// one the bars are drawn from changes.
class GeneBarToggle extends StatelessWidget {
  /// False = bars show the level-1 value, true = the growth per level.
  final bool showGrowth;
  final ValueChanged<bool> onChanged;

  /// The surface's palette — parchment on the breeding and Hatchery pages,
  /// Ui's dark ink on the monster detail screen.
  final Color ink;
  final Color inkFaint;
  final Color accent;

  const GeneBarToggle({
    super.key,
    required this.showGrowth,
    required this.onChanged,
    required this.ink,
    required this.inkFaint,
    required this.accent,
  });

  @override
  Widget build(BuildContext context) => _segTrack(inkFaint, [
    _segCell(
      active: !showGrowth,
      accent: accent,
      onTap: () => onChanged(false),
      padding: const EdgeInsets.symmetric(horizontal: 8),
      // AN ICON, not "lvl 1" (user 2026-07-27: "Nimm auch ein Icon für die
      // aktuellen stats anstelle von lvl 1") — a bar chart, which is
      // literally what this half draws.
      child: PixelIcon(
        Icons.bar_chart,
        size: 14,
        color: !showGrowth ? _onLit : inkFaint,
      ),
    ),
    _segCell(
      active: showGrowth,
      accent: accent,
      onTap: () => onChanged(true),
      padding: const EdgeInsets.symmetric(horizontal: 8),
      child: PixelIcon(
        Icons.upgrade,
        size: 13,
        color: showGrowth ? _onLit : inkFaint,
      ),
    ),
  ]);
}

/// WHICH LEVEL THE NUMBERS ARE WORKED OUT AT — the monster's current level
/// ("Now"), level 1 (its genes) or the maximum (what it grows into) (user
/// 2026-09-28: "aktuelles Level muss auch anwählbar sein"). The same segmented
/// look as [GeneBarToggle], with words, since levels are not a picture.
class LevelRefToggle extends StatelessWidget {
  /// 0 = now (its own level), 1 = level 1, 2 = the maximum.
  final int index;
  final ValueChanged<int> onChanged;
  final Color ink;
  final Color inkFaint;
  final Color accent;

  const LevelRefToggle({
    super.key,
    required this.index,
    required this.onChanged,
    required this.ink,
    required this.inkFaint,
    required this.accent,
    this.showNow = true,
  });

  /// False hides the "Now" segment (an unhatched egg has no current level).
  final bool showNow;

  static const List<String> labels = ['Now', 'Lv 1', 'Max'];

  /// Read order, left to right (user 2026-09-28: "Lv1 dann Now dann Max
  /// Level") — the callers still pass and receive the SEMANTIC index above
  /// (0 = now), only the segments' left-to-right position changed.
  static const List<int> _displayOrder = [1, 0, 2];

  @override
  Widget build(BuildContext context) => _segTrack(inkFaint, [
    for (final i in _displayOrder)
      if (showNow || i != 0)
        _segCell(
          active: i == index,
          accent: accent,
          onTap: () => onChanged(i),
          padding: const EdgeInsets.symmetric(horizontal: 10),
          child: Text(
            labels[i],
            style: Ui.label(size: 11).copyWith(
              color: i == index ? _onLit : inkFaint,
              fontWeight: FontWeight.w400,
            ),
          ),
        ),
  ]);
}
