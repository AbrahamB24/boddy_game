import 'dart:math' as math;

import 'package:flutter/material.dart';

/// THE VOXEL UI KIT — a screen drawn the way a block model is built.
///
/// Everything here is made of the same few moves: squares with their corners
/// cut off one block deep, a lit top-left edge and a shaded bottom-right edge
/// on every piece, a hard dark outline, a hard offset shadow (never a blur),
/// bars cut into whole blocks, icons drawn on a coarse pixel grid and a pixel
/// face for the text. The creature art next to it is rendered from the same
/// kind of blocks (tool/blender/monster_voxel.py), so the page and the monster
/// read as one object.
///
/// Used by the monster detail screen for species that have voxel art; nothing
/// else in the app depends on it.
abstract final class Voxel {
  static const String font = 'Jersey15';

  /// One "block" of UI, in logical pixels. Corners, outlines and bevels are
  /// multiples of it.
  static const double unit = 2;

  static const Color outline = Color(0xFF081F24);

  /// The lit top/left rim every block wears: Petrol's pale silver-teal,
  /// see-through so it stays close to the plate (user 2026-11-10, palette no. 10
  /// "Petrol" of the UI colour mock-up; the accent/gold is amber now).
  static const Color rim = Color(0x80CAAE8D);

  /// THE one fill of the UI: [base] lit from the top, shaded at the bottom — the
  /// loading screen's blue gradient, whatever the base colour. Every panel,
  /// tile and button takes its fill from here so they read as one family.
  static LinearGradient shaded(Color base, {double up = 0.16, double down = 0.3}) =>
      LinearGradient(
        begin: Alignment.topCenter,
        end: Alignment.bottomCenter,
        colors: [
          Color.lerp(base, Colors.white, up)!,
          base,
          Color.lerp(base, Colors.black, down)!,
        ],
        stops: const [0.0, 0.5, 1.0],
      );

  /// A text style in the pixel face. [weight] 700 uses the bold cut.
  static TextStyle text({
    double size = 11,
    Color color = Colors.white,
    bool bold = false,
    double spacing = 0,
  }) => TextStyle(
    fontFamily: font,
    fontSize: size,
    color: color,
    fontWeight: bold ? FontWeight.w400 : FontWeight.w400,
    letterSpacing: spacing,
    height: 1.15,
  );

  /// The element colour pushed to a flat block palette: [i] 0 = deepest, 4 =
  /// lightest. Same hue, stepped lightness — no gradients.
  static Color tone(Color base, int i) => switch (i) {
    0 => Color.lerp(base, Colors.black, 0.62)!,
    1 => Color.lerp(base, Colors.black, 0.42)!,
    2 => Color.lerp(base, Colors.black, 0.22)!,
    3 => base,
    _ => Color.lerp(base, Colors.white, 0.45)!,
  };
}

/// The corner radius for anything that still needs a [BorderRadius] (a clip, an
/// InkWell, a BoxDecoration): a pixel or two instead of a curve, so even the
/// places that cannot take a [VoxelShape] read as square blocks. Drop-in for
/// BorderRadius.circular(r).
BorderRadius vr(double r) => BorderRadius.circular(r >= 18 ? 4 : (r >= 8 ? 3 : 2));

/// [BoxDecoration]'s arguments, drawn as a [VoxelShape]: the same fill,
/// outline and shadow with block corners instead of smooth ones. For every
/// rectangular box; circles stay [BoxDecoration].
ShapeDecoration blockBox({
  Color? color,
  Gradient? gradient,
  DecorationImage? image,
  BorderRadiusGeometry? borderRadius,
  BoxBorder? border,
  List<BoxShadow>? boxShadow,
}) {
  final side = border is Border ? border.top : null;
  final round = borderRadius is BorderRadius ? borderRadius.topLeft.x : 0.0;
  return ShapeDecoration(
    color: color,
    gradient: gradient,
    image: image,
    shadows: boxShadow,
    shape: VoxelShape(
      notch: round >= 3 ? 2 : 1,
      bevel: false,
      shade: false,
      edge: side?.color ?? const Color(0x00000000),
      lines: (side?.width ?? 0) / Voxel.unit,
    ),
  );
}

/// A rectangle whose corners are cut in whole blocks (a stair of [notch]
/// blocks), with a bevel and an outline drawn in [paint].
///
/// It is a [ShapeBorder], so it drops in wherever the app used
/// `Ui.facet(...)`: `ShapeDecoration(color: …, shape: VoxelShape())` fills
/// the stepped outline and this class adds the block edges on top.
class VoxelShape extends OutlinedBorder {
  /// Corner steps. 1 = a single cut pixel, 2 = a two-step stair.
  final int notch;

  /// Draw the lit/shaded bevel strips.
  final bool bevel;

  /// A different outline colour (e.g. a selected state); null = [Voxel.outline].
  final Color? edge;

  /// Outline thickness in blocks.
  final double lines;

  /// Colour of the lit top/left strips; null = the default faint white.
  final Color? light;

  /// Lay the kit's light-to-shade gradient over the fill (lit at the top,
  /// shaded at the bottom), whatever colour the fill is. This is what makes
  /// every panel, tile and button of the app wear the same finish.
  final bool shade;

  /// Anti-aliased outline: for shapes that get ROTATED (trading cards), where
  /// the hard pixel edge would stair-step along the slanted line.
  final bool smooth;

  const VoxelShape({
    this.smooth = false,
    this.notch = 2,
    this.bevel = true,
    this.edge,
    this.lines = 1,
    this.light,
    this.shade = true,
  });

  double get _n => notch * Voxel.unit;

  @override
  // Layout-neutral on purpose: the outline is painted INSIDE the box, so a
  // swap from a round corner to a block corner never moves content.
  EdgeInsetsGeometry get dimensions => EdgeInsets.zero;

  @override
  ShapeBorder scale(double t) =>
      VoxelShape(
        notch: notch,
        bevel: bevel,
        edge: edge,
        lines: lines,
        light: light,
        shade: shade,
        smooth: smooth,
      );

  // The outline is part of the shape (see [paint]); a Material side is
  // accepted and ignored.
  @override
  OutlinedBorder copyWith({BorderSide? side}) => this;

  Path _stair(Rect r, double inset) {
    final n = _n;
    final x0 = r.left + inset, x1 = r.right - inset;
    final y0 = r.top + inset, y1 = r.bottom - inset;
    final steps = notch;
    final s = Voxel.unit;
    final p = Path()..moveTo(x0, y0 + n);
    // top-left stair
    for (var i = 0; i < steps; i++) {
      p
        ..lineTo(x0 + i * s, y0 + n - i * s)
        ..lineTo(x0 + i * s, y0 + n - (i + 1) * s)
        ..lineTo(x0 + (i + 1) * s, y0 + n - (i + 1) * s);
    }
    p.lineTo(x0 + n, y0);
    p.lineTo(x1 - n, y0);
    for (var i = 0; i < steps; i++) {
      p
        ..lineTo(x1 - n + (i + 1) * s, y0 + i * s)
        ..lineTo(x1 - n + (i + 1) * s, y0 + (i + 1) * s);
    }
    p.lineTo(x1, y0 + n);
    p.lineTo(x1, y1 - n);
    for (var i = 0; i < steps; i++) {
      p
        ..lineTo(x1 - i * s, y1 - n + (i + 1) * s)
        ..lineTo(x1 - (i + 1) * s, y1 - n + (i + 1) * s);
    }
    p.lineTo(x1 - n, y1);
    p.lineTo(x0 + n, y1);
    for (var i = 0; i < steps; i++) {
      p
        ..lineTo(x0 + n - (i + 1) * s, y1 - i * s)
        ..lineTo(x0 + n - (i + 1) * s, y1 - (i + 1) * s);
    }
    p.lineTo(x0, y1 - n);
    p.close();
    return p;
  }

  @override
  Path getInnerPath(Rect rect, {TextDirection? textDirection}) =>
      _stair(rect, lines * Voxel.unit);

  @override
  Path getOuterPath(Rect rect, {TextDirection? textDirection}) =>
      _stair(rect, 0);

  @override
  void paint(Canvas canvas, Rect rect, {TextDirection? textDirection}) {
    final w = lines * Voxel.unit;
    final inner = _stair(rect, w);
    // The outline is the RING between the outer stair and the inner one, cut
    // with saveLayer + BlendMode.clear (not Path.combine(difference): that
    // silently returns the whole outer path on this Flutter web build). The
    // old stroke along the middle line left the fill's outermost corner
    // pixels uncovered, so a gold button's yellow showed past the dark rim at
    // the top-right and bottom-right (user 2026-11-30).
    canvas.saveLayer(rect.inflate(1), Paint());
    // One pixel PAST the fill's own outline: the fill is anti-aliased, and at
    // a fractional scale its soft edge (gold on a gold button) used to show as
    // a thin yellow line outside the dark rim on the right and bottom.
    canvas.drawPath(
      _stair(rect, 0),
      Paint()
        ..color = edge ?? Voxel.outline
        ..isAntiAlias = smooth,
    );
    canvas.drawPath(
      inner,
      Paint()
        ..blendMode = BlendMode.clear
        ..isAntiAlias = smooth,
    );
    canvas.restore();
    if (!bevel && !shade) return;
    final b = Voxel.unit * 2;
    final clip = inner;
    canvas.save();
    canvas.clipPath(clip);
    final r = rect.deflate(w);
    if (shade && rect.height > 6) {
      canvas.drawRect(
        r,
        Paint()
          ..shader = const LinearGradient(
            begin: Alignment.topCenter,
            end: Alignment.bottomCenter,
            colors: [Color(0x26FFFFFF), Color(0x00FFFFFF), Color(0x00000000), Color(0x38000000)],
            stops: [0.0, 0.4, 0.55, 1.0],
          ).createShader(r),
      );
    }
    if (!bevel) {
      canvas.restore();
      return;
    }
    // lit top and left strips, shaded bottom and right strips
    final lit = Paint()..color = light ?? const Color(0x2EFFFFFF);
    final dark = Paint()..color = const Color(0x38000000);
    canvas.drawRect(Rect.fromLTWH(r.left, r.top, r.width, b), lit);
    canvas.drawRect(Rect.fromLTWH(r.left, r.top, b, r.height), lit);
    canvas.drawRect(Rect.fromLTWH(r.left, r.bottom - b, r.width, b), dark);
    canvas.drawRect(Rect.fromLTWH(r.right - b, r.top, b, r.height), dark);
    canvas.restore();
  }

  @override
  bool operator ==(Object other) =>
      other is VoxelShape &&
      other.notch == notch &&
      other.bevel == bevel &&
      other.edge == edge &&
      other.light == light &&
      other.shade == shade &&
      other.smooth == smooth &&
      other.lines == lines;

  @override
  int get hashCode =>
      Object.hash(notch, bevel, edge, lines, light, shade, smooth);
}

/// The hard offset shadow a block casts: one solid slab, no blur.
List<BoxShadow> voxelDrop({double depth = 3, Color? color}) => [
  BoxShadow(
    color: color ?? const Color(0x73000000),
    offset: Offset(depth, depth),
    blurRadius: 0,
  ),
];

/// A bar cut into whole blocks: filled blocks lit and bevelled, empty blocks a
/// dark socket. The last partly-filled block shows as a half block.
class VoxelBar extends StatelessWidget {
  final double value;
  final Color color;
  final double height;

  /// Target block width; the bar picks a whole number of blocks to fit.
  final double block;

  /// On a dark plate the empty sockets are lighter than the plate; on paper
  /// they are darker.
  final bool onDark;

  /// A second, paler level drawn BEHIND the lit blocks (battle HP: the damage
  /// just taken lingering, or the heal about to be filled). Null = none.
  final double? ghost;
  final Color ghostColor;

  /// 0..1: how far the lit blocks are washed toward white (a heal's shimmer,
  /// the low-health pulse).
  final double flash;

  const VoxelBar({
    super.key,
    required this.value,
    required this.color,
    this.height = 12,
    this.block = 9,
    this.onDark = false,
    this.ghost,
    this.ghostColor = const Color(0xFFFFE0D0),
    this.flash = 0,
    this.animate = true,
    this.alignStart = false,
  });

  /// Starts flush at the left edge (the few leftover pixels go to the right)
  /// so the bar lines up with the text above it, instead of being centred.
  final bool alignStart;

  /// Eases to a new [value]; off for bars that are fed every frame.
  final bool animate;

  @override
  Widget build(BuildContext context) {
    final dpr = MediaQuery.devicePixelRatioOf(context);
    Widget bar(double v) => SizedBox(
      height: height,
      width: double.infinity,
      child: CustomPaint(
        painter: _VoxelBarPainter(
          v.clamp(0.0, 1.0),
          color,
          block,
          onDark,
          dpr,
          ghost?.clamp(0.0, 1.0),
          ghostColor,
          flash.clamp(0.0, 1.0),
          alignStart,
        ),
      ),
    );
    // Bars with their own ghost/flash (battle) animate themselves; the rest
    // ease to a new value instead of jumping (motion kit, 2026-12-06).
    if (!animate ||
        ghost != null ||
        flash > 0 ||
        (MediaQuery.maybeDisableAnimationsOf(context) ?? false)) {
      return bar(value);
    }
    return TweenAnimationBuilder<double>(
      tween: Tween(end: value),
      duration: const Duration(milliseconds: 380),
      curve: Curves.easeOutCubic,
      builder: (_, v, _) => bar(v),
    );
  }
}

class _VoxelBarPainter extends CustomPainter {
  final double v;
  final Color color;
  final double block;
  final bool onDark;
  final double dpr;
  final double? ghost;
  final Color ghostColor;
  final double flash;
  _VoxelBarPainter(
    this.v,
    this.color,
    this.block,
    this.onDark,
    this.dpr, [
    this.ghost,
    this.ghostColor = const Color(0xFFFFE0D0),
    this.flash = 0,
    this.alignStart = false,
  ]);
  final bool alignStart;

  @override
  void paint(Canvas canvas, Size logical) {
    // Work in DEVICE pixels: whole logical pixels are fractional device pixels
    // on a 1.25x / 1.5x / 2.625x screen, and without anti-aliasing that made
    // some gaps 2 px and some 3 px (user 2026-11-17: "die Abstände zwischen den
    // kleinen Balken sind nicht gleich").
    canvas.save();
    canvas.scale(1 / dpr);
    final size = Size(
      (logical.width * dpr).roundToDouble(),
      (logical.height * dpr).roundToDouble(),
    );
    _paintPx(canvas, size);
    canvas.restore();
  }

  void _paintPx(Canvas canvas, Size size) {
    final n = math.max(3, (size.width / (block * dpr)).floor());
    final gap = math.max(1.0, (2 * dpr).roundToDouble());
    // WHOLE-pixel blocks: a fractional width rounded per block gave 6 px and
    // 7 px blocks side by side, so a lit block never sat squarely on its socket
    // (user 2026-11-17). The few leftover pixels become a margin each side.
    final w = math.max(1.0, ((size.width - gap * (n - 1)) / n).floorToDouble());
    final margin = alignStart
        ? 0.0
        : ((size.width - (w * n + gap * (n - 1))) / 2).floorToDouble();
    final filled = v * n;
    // Every edge snapped to a whole pixel and drawn without anti-aliasing, so
    // a lit block sits exactly on its socket (user 2026-11-13: "die beiden
    // balken decken sich nicht").
    final h = size.height.roundToDouble();
    final topStrip = (h * 0.28).roundToDouble();
    final botStrip = (h * 0.22).roundToDouble();
    final p = Paint()..isAntiAlias = false;
    for (var i = 0; i < n; i++) {
      final left = margin + i * (w + gap);
      final right = left + w;
      final bw = right - left;
      canvas.drawRect(
        Rect.fromLTWH(left, 0, bw, h),
        p..color = onDark ? const Color(0x33FFFFFF) : const Color(0x522B1810),
      );
      canvas.drawRect(
        Rect.fromLTWH(left, 0, bw, 1),
        p..color = const Color(0x40000000),
      );
      final f = (filled - i).clamp(0.0, 1.0);
      double wOf(double x) =>
          x <= 0 ? 0 : (x >= 0.5 ? bw : (bw / 2).roundToDouble());
      final fw = wOf(f);
      // The ghost: a paler level behind the lit blocks.
      if (ghost != null) {
        final gw = wOf((ghost! * n - i).clamp(0.0, 1.0));
        if (gw > fw) {
          canvas.drawRect(
            Rect.fromLTWH(left + fw, 0, gw - fw, h),
            p..color = ghostColor,
          );
          canvas.drawRect(
            Rect.fromLTWH(left + fw, 0, gw - fw, topStrip),
            p..color = Color.lerp(ghostColor, Colors.white, 0.5)!,
          );
        }
      }
      if (f <= 0) continue;
      final lit = flash > 0
          ? Color.lerp(color, Colors.white, flash * 0.7)!
          : color;
      canvas.drawRect(Rect.fromLTWH(left, 0, fw, h), p..color = lit);
      // lit top strip, shaded bottom strip
      canvas.drawRect(
        Rect.fromLTWH(left, 0, fw, topStrip),
        p..color = Color.lerp(lit, Colors.white, 0.45)!,
      );
      canvas.drawRect(
        Rect.fromLTWH(left, h - botStrip, fw, botStrip),
        p..color = Color.lerp(lit, Colors.black, 0.35)!,
      );
    }
  }

  @override
  bool shouldRepaint(_VoxelBarPainter o) =>
      o.v != v ||
      o.color != color ||
      o.block != block ||
      o.onDark != onDark ||
      o.dpr != dpr ||
      o.ghost != ghost ||
      o.ghostColor != ghostColor ||
      o.alignStart != alignStart ||
      o.flash != flash;
}

class VoxelBackdrop extends StatelessWidget {
  final Color color;

  /// How much the edges darken: 1 = the monster page's full vignette, 0 = none.
  /// A menu only shows a thin frame of it, so it takes a gentler one.
  final double vignette;
  /// How far the tiles are pushed toward black (0.46 = the screens' dark wall;
  /// less = livelier, for a card that wants the colour itself to show).
  final double darken;

  /// Edge length of one tile in logical px.
  final double cell;
  const VoxelBackdrop({
    super.key,
    required this.color,
    this.vignette = 1,
    this.darken = 0.46,
    this.cell = 26,
  });

  @override
  Widget build(BuildContext context) => CustomPaint(
    painter: _BackdropPainter(color, vignette, darken, cell),
    size: Size.infinite,
  );
}

class _BackdropPainter extends CustomPainter {
  final Color color;
  final double vignette;
  final double darken;
  final double cell;
  _BackdropPainter(this.color, this.vignette, this.darken, this.cell);

  @override
  void paint(Canvas canvas, Size size) {
    final cols = (size.width / cell).ceil();
    final rows = (size.height / cell).ceil();
    for (var y = 0; y < rows; y++) {
      for (var x = 0; x < cols; x++) {
        // a stable hash: no randomness between frames
        final h = ((x * 73856093) ^ (y * 19349663)) & 0xFFFF;
        final jitter = (h % 5) / 4.0; // 0..1 in 5 steps
        final edge = math.min(
          math.min(x, cols - 1 - x) / 4.0,
          math.min(y, rows - 1 - y) / 3.0,
        ).clamp(0.0, 1.0);
        final base = Color.lerp(color, Colors.black, darken - 0.10 * jitter)!;
        final c = Color.lerp(Colors.black, base, 1 - vignette * 0.45 * (1 - edge))!;
        canvas.drawRect(
          Rect.fromLTWH(x * cell, y * cell, cell, cell),
          Paint()..color = c,
        );
        // the lit top-left edge of each block
        canvas.drawRect(
          Rect.fromLTWH(x * cell, y * cell, cell, 2),
          Paint()..color = const Color(0x14FFFFFF),
        );
        canvas.drawRect(
          Rect.fromLTWH(x * cell, y * cell, 2, cell),
          Paint()..color = const Color(0x0DFFFFFF),
        );
      }
    }
  }

  @override
  bool shouldRepaint(_BackdropPainter o) =>
      o.color != color ||
      o.vignette != vignette ||
      o.darken != darken ||
      o.cell != cell;
}

/// The text scale of the voxel UI: a pixel face is small for its size, and the
/// 8-10 px captions of the old layout (column heads, "Locked", "LENGTH") fall
/// apart in it. Everything steps up by a fifth, and nothing is drawn below
/// [floor] logical pixels, however small the code asked for.
class VoxelTextScaler extends TextScaler {
  const VoxelTextScaler({this.factor = 1.12, this.floor = 13});

  final double factor;
  final double floor;

  @override
  double scale(double fontSize) {
    final up = fontSize * factor;
    return up < floor ? floor : up;
  }

  @override
  double get textScaleFactor => factor;

  @override
  bool operator ==(Object other) =>
      other is VoxelTextScaler && other.factor == factor && other.floor == floor;

  @override
  int get hashCode => Object.hash(factor, floor);
}
