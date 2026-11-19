import 'dart:math' as math;

import 'package:flutter/material.dart' hide Text;

import '../ui/pressable.dart';
import 'foe_theme.dart';
import 'voxel_kit.dart';
import '../../features/settlement/widgets/voxel_hud.dart' show VoxelHud;
import '../ui/game_text.dart';

/// The app-wide chunky "strategy HUD" look (2026-09-18 redesign, following
/// Forge of Empires / Clash of Clans / Rise of Kingdoms: ribbon banners,
/// gem-badge resource pills, bevelled 3D buttons, gold rivets) — the shapes
/// every screen now builds its chrome from, alongside [FoE]'s own colour
/// tokens (which this reuses rather than replaces; see the doc comment on
/// each Strategy.* colour below for which FoE token it stands in for).
///
/// This supersedes `management_theme.dart`'s own scoping decision ("nothing
/// here is meant to leak into any other screen") — the whole app shares one
/// look now, not just the Management screen that first prototyped it.
class Strategy {
  Strategy._();

  /// True gold-yellow — the currency/premium accent every reference game
  /// uses for its gold resource and "collect" highlight. Not one of FoE's
  /// existing tokens (its own `FoE.gold` is actually a cyan-blue, kept for
  /// historical reasons — see that file's own doc comment); this is a new,
  /// deliberate addition in the same warm family as [FoE.danger]/coral.
  static const Color gold = Color(0xFFEBB752);
  static const Color goldDeep = Color(0xFFA0762A);

  /// The "active/positive" accent. Named `cyan` from the blue theme; since
  /// 2026-09-22 ("Alle blauen Reste im UI ersetzen") it is the kit's gold, and the
  /// name is kept only so no caller changes.
  static const Color cyan = FoE.gold;
  static const Color cyanDeep = Color(0xFFA0762A);

  /// Danger/alert — [FoE.danger], unchanged.
  static const Color coral = FoE.danger;
  static const Color coralDeep = Color(0xFF7A2E15);

  /// A locked/disabled fill — distinct from every action colour so a
  /// disabled chunky button reads as "can't", not as a dimmed version of
  /// whatever it would otherwise do.
  static const Color locked = Color(0xFF44686F);
  static const Color lockedDeep = Color(0xFF274A4F);

  /// Card surfaces — [FoE.cream]/[FoE.tan], unchanged (the light card every
  /// resource/creature tile sits on against the navy chrome).
  static const Color cream = FoE.cream;
  static const Color tan = FoE.tan;

  /// The dark navy outline/rim every chunky shape casts its hard shadow in —
  /// deliberately darker than [FoE.bg] itself so the shadow reads as a real
  /// drop rather than a slightly-darker fill.
  static const Color outline = Color(0xFF0B252A);
}

/// [c], darkened toward black by [amount] — the bevel/shadow colour a fill
/// casts when no caller-supplied "deep" shade is given.
Color strategyDarken(Color c, [double amount = 0.42]) =>
    Color.lerp(c, Colors.black, amount)!;

/// White ink on a saturated fill, dark ink on a pale one — so text on a
/// chunky shape stays readable no matter which action colour fills it,
/// without every call site picking its own ink by hand.
Color strategyTextOn(Color fill) =>
    ThemeData.estimateBrightnessForColor(fill) == Brightness.light
    ? Strategy.outline
    : Colors.white;

/// The flat 3D-bevelled fill every chunky shape wears: a top-lit gradient, a
/// hard (unblurred) offset shadow in its own "deep" shade standing in for
/// the bevel's dark rim, and an optional outline. [ChunkyButton] adds the
/// glossy highlight sheen on top of this; a caller that only wants the
/// surface (a card, a tile) without the sheen uses this directly.
BoxDecoration chunkyDecoration({
  required Color fill,
  Color? deep,
  double radius = 14,
  double borderWidth = 0,
  Color? borderColor,
  double shadowOffset = 4,
}) => BoxDecoration(
  // VOXEL (2026-11-03): a two-pixel dark outline and a hard slab of shadow;
  // the fill is the kit's one lit-top-to-shaded-bottom gradient (2026-11-09).
  gradient: Voxel.shaded(fill, up: 0.18, down: 0.24),
  borderRadius: vr(radius),
  border: borderWidth > 0
      ? Border.all(color: borderColor ?? Voxel.outline, width: borderWidth)
      : null,
  boxShadow: [
    // The outline is a spread ring OUTSIDE the box, so it costs no layout.
    const BoxShadow(color: Voxel.outline, spreadRadius: 2, blurRadius: 0),
    BoxShadow(
      color: deep ?? strategyDarken(fill),
      offset: Offset(0, shadowOffset),
      blurRadius: 0,
    ),
  ],
);

/// THE MAIN MENU'S BUTTON, as a decoration (user 2026-11-10: every button in
/// the app wears the look of the main screen's buttons): a stepped plate with
/// the kit's outline, a lit top-left rim, the light-to-shade finish and a hard
/// offset slab of shadow. [fill] null = the loading screen's blue gradient the
/// main buttons use; a colour gives a flat plate (the amber "active" cells).
/// Layout-neutral — the outline is painted inside the box.
ShapeDecoration voxelButtonDecoration({
  Color? fill,
  int notch = 2,
  double depth = 2,
}) => ShapeDecoration(
  color: fill,
  gradient: fill == null ? VoxelHud.gradient : null,
  shape: VoxelShape(notch: notch, light: VoxelHud.rim, shade: true),
  shadows: voxelDrop(depth: depth),
);

/// A bevelled 3D button — the screen's one pressable shape, coloured per
/// action. Disabled falls back to [Strategy.locked] rather than a dimmed
/// opacity of whatever colour it would otherwise be, so "can't" always
/// reads as its own state. Wraps [Pressable] for the press-travel feel
/// every button in the app already shares — this does not reinvent that.
class ChunkyButton extends StatelessWidget {
  final Widget child;
  final VoidCallback? onTap;
  final Color fill;
  final Color? deep;
  final double radius;
  final EdgeInsetsGeometry padding;
  final double shadowOffset;
  final double borderWidth;
  final bool expand;

  /// Wear the main menu's blue gradient instead of a flat [fill] — the quiet,
  /// neutral button.
  final bool menuBlue;

  const ChunkyButton({
    super.key,
    required this.child,
    required this.onTap,
    this.fill = Strategy.cyan,
    this.deep,
    this.radius = 14,
    this.padding = const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
    this.shadowOffset = 4,
    this.borderWidth = 0,
    this.expand = false,
    this.menuBlue = false,
  });

  @override
  Widget build(BuildContext context) {
    final enabled = onTap != null;
    return Pressable(
      onTap: onTap,
      child: Opacity(
        opacity: enabled ? 1 : 0.6,
        child: Container(
          width: expand ? double.infinity : null,
          clipBehavior: Clip.antiAlias,
          // The same plate as the main menu's buttons; disabled is the locked
          // grey. ([deep], [shadowOffset], [borderWidth] are kept for callers
          // but the kit now owns the outline and the shadow.)
          decoration: voxelButtonDecoration(
            fill: !enabled ? Strategy.locked : (menuBlue ? null : fill),
            notch: radius >= 12 ? 2 : 1,
          ),
          child: Padding(
            padding: padding,
            child: Center(child: child),
          ),
        ),
      ),
    );
  }
}

class _RibbonClipper extends CustomClipper<Path> {
  /// Fraction of WIDTH the flat top/bottom edges are inset from each side
  /// before the shape points to the true edge at mid-height.
  final double pointInset;

  /// Fraction of HEIGHT the top/bottom edges are inset from the full box —
  /// 0 for the outer trim (spans the full height), >0 for the inner fill
  /// (leaves the trim visible as a ring).
  final double verticalInset;

  const _RibbonClipper({required this.pointInset}) : verticalInset = 0;

  @override
  Path getClip(Size size) {
    final left = size.width * pointInset;
    final right = size.width * (1 - pointInset);
    final top = size.height * verticalInset;
    final bottom = size.height * (1 - verticalInset);
    final midY = (top + bottom) / 2;
    return Path()
      ..moveTo(left, top)
      ..lineTo(right, top)
      ..lineTo(size.width, midY)
      ..lineTo(right, bottom)
      ..lineTo(left, bottom)
      ..lineTo(0, midY)
      ..close();
  }

  @override
  bool shouldReclip(covariant _RibbonClipper oldClipper) =>
      oldClipper.pointInset != pointInset ||
      oldClipper.verticalInset != verticalInset;
}

/// A small filled pill for a count or a countdown — the slot readout, a
/// stock number, "READY".
class PillBadge extends StatelessWidget {
  final String text;
  final Color color;
  final Color? textColor;

  const PillBadge({
    super.key,
    required this.text,
    this.color = Strategy.outline,
    this.textColor,
  });

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
    decoration: BoxDecoration(
      color: color,
      borderRadius: vr(20),
      border: Border.all(color: Strategy.outline, width: 2),
    ),
    child: Text(
      text,
      style: TextStyle(
        color: textColor ?? strategyTextOn(color),
        fontWeight: FontWeight.w400,
        fontSize: 12,
      ),
    ),
  );
}

/// A circular countdown dial — a mobile strategy game times things with a
/// filling ring far more often than a linear bar (a clock, not a loading
/// screen); it also costs less width than a bar+label stack, which is what
/// lets several of these sit side by side.
class RadialTimer extends StatelessWidget {
  final double value;
  final String emoji;
  final bool ready;
  final double size;

  const RadialTimer({
    super.key,
    required this.value,
    required this.emoji,
    this.ready = false,
    this.size = 56,
  });

  @override
  Widget build(BuildContext context) {
    final v = value.isNaN ? 0.0 : value.clamp(0.0, 1.0);
    return SizedBox(
      width: size,
      height: size,
      child: TweenAnimationBuilder<double>(
        tween: Tween(begin: 0, end: v),
        duration: const Duration(milliseconds: 350),
        curve: Curves.easeOut,
        builder: (context, val, _) => CustomPaint(
          painter: _RadialPainter(
            value: val,
            trackColor: Strategy.outline.withValues(alpha: 0.15),
            fillColor: ready ? Strategy.gold : Strategy.cyan,
          ),
          child: Center(
            child: Text(emoji, style: TextStyle(fontSize: size * 0.4)),
          ),
        ),
      ),
    );
  }
}

class _RadialPainter extends CustomPainter {
  final double value;
  final Color trackColor;
  final Color fillColor;

  _RadialPainter({
    required this.value,
    required this.trackColor,
    required this.fillColor,
  });

  static const double _start = -math.pi / 2;
  static const double _full = math.pi * 2;

  @override
  void paint(Canvas canvas, Size size) {
    final stroke = size.width * 0.14;
    final rect = Rect.fromLTWH(
      stroke / 2,
      stroke / 2,
      size.width - stroke,
      size.height - stroke,
    );
    canvas.drawArc(
      rect,
      0,
      _full,
      false,
      Paint()
        ..color = trackColor
        ..style = PaintingStyle.stroke
        ..strokeWidth = stroke
        ..strokeCap = StrokeCap.round,
    );
    if (value > 0) {
      canvas.drawArc(
        rect,
        _start,
        _full * value,
        false,
        Paint()
          ..color = fillColor
          ..style = PaintingStyle.stroke
          ..strokeWidth = stroke
          ..strokeCap = StrokeCap.round,
      );
    }
    canvas.drawCircle(
      rect.center,
      rect.width / 2 + stroke / 2,
      Paint()
        ..color = Strategy.outline
        ..style = PaintingStyle.stroke
        ..strokeWidth = 2,
    );
  }

  @override
  bool shouldRepaint(covariant _RadialPainter oldDelegate) =>
      oldDelegate.value != value || oldDelegate.fillColor != fillColor;
}
