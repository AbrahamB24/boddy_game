import 'dart:math' as math;

import 'package:flutter/material.dart';


// ─────────────────────────────────────────────────────────────────────────────
// FX KIT (user 2026-12-01: the animation mock-ups, ported)
//
// One timeline, a handful of painters. Every big moment (egg hatches, level-up,
// evolution, catch, building done, …) is a pure overlay: it owns ONE controller,
// reads a 0..1 time `t`, and draws its pieces from [fxSeg] windows — the same
// way [FightIntro] does. None of them touches game state, so a skipped or
// interrupted effect can never leave anything half-applied.
//
//  * [fxSeg]      – progress of `t` between two moments, optionally curved.
//  * [FxBurst]    – a spray of dots or shards from one point.
//  * [FxRing]     – an expanding (optionally squashed) ring.
//  * [FxPainter]  – draws any number of bursts and rings for time `t`.
//  * [FxScene]    – the controller + tap-to-skip + hold-for-a-beat wrapper.
//  * [showFx]     – puts a scene over the whole screen and completes when done.
//  * [fxPop]/[fxHop]/[fxWobble] – the squash-and-stretch curves of the mock-ups.
//
// The effects honour `MediaQuery.disableAnimations`: the scene then runs to its
// end instantly, so whatever it was announcing is still announced (as the final
// frame) without any motion.
// ─────────────────────────────────────────────────────────────────────────────

const Color kFxGold = Color(0xFFFFD36B);
const Color kFxShell = Color(0xFFF1E0B8);

/// 0..1 progress of [t] between [a] and [b], shaped by [curve].
double fxSeg(double t, double a, double b, [Curve curve = Curves.linear]) =>
    curve.transform(((t - a) / (b - a)).clamp(0.0, 1.0));

/// Pop-in with overshoot: 0 → 1.25×0.8 → 0.92×1.1 → 1 (mock-up `pop`).
/// Returns (scaleX, scaleY) for progress [p] in 0..1.
Offset fxPop(double p) {
  if (p <= 0) return Offset.zero;
  if (p >= 1) return const Offset(1, 1);
  if (p < .45) {
    final k = p / .45;
    return Offset(1.25 * k, .8 * k);
  }
  if (p < .7) {
    final k = (p - .45) / .25;
    return Offset(1.25 + (.92 - 1.25) * k, .8 + (1.1 - .8) * k);
  }
  final k = (p - .7) / .3;
  return Offset(.92 + .08 * k, 1.1 - .1 * k);
}

/// A hop with squash on take-off and landing: returns (dy as a fraction of
/// [height], scaleX, scaleY) for progress [p].
({double dy, double sx, double sy}) fxHop(double p, {double height = 1}) {
  if (p <= 0 || p >= 1) return (dy: 0, sx: 1, sy: 1);
  if (p < .18) {
    final k = p / .18;
    return (dy: 0, sx: 1 + .15 * k, sy: 1 - .2 * k);
  }
  if (p < .5) {
    final k = (p - .18) / .32;
    return (dy: -height * Curves.easeOut.transform(k), sx: 1.15 - .23 * k, sy: .8 + .32 * k);
  }
  if (p < .82) {
    final k = (p - .5) / .32;
    return (dy: -height * (1 - Curves.easeIn.transform(k)), sx: .92 + .2 * k, sy: 1.12 - .26 * k);
  }
  final k = (p - .82) / .18;
  return (dy: 0, sx: 1.12 - .12 * k, sy: .86 + .14 * k);
}

/// Side-to-side rocking of an egg, [n] swings growing from [amp] radians.
double fxWobble(double p, {int n = 6, double amp = .07}) {
  if (p <= 0 || p >= 1) return 0;
  final k = p * n;
  final i = k.floor();
  return math.sin((k - i) * math.pi * 2) * amp * (1 + i * .35);
}

/// A spray of [n] particles from [at] (fractions of the scene), alive between
/// [t0] and [t1].
class FxBurst {
  final double t0, t1;
  final Offset at;
  final double dist; // fraction of the scene height
  final double size; // fraction of the scene height
  final double rise; // extra upward drift, fraction of height (negative = up)
  final bool shard; // triangles instead of dots
  final bool cube; // spinning voxel cubes instead of dots
  final List<_Particle> _ps;

  FxBurst({
    required this.t0,
    required this.t1,
    required this.at,
    int n = 20,
    this.dist = .3,
    this.size = .018,
    this.rise = 0,
    this.shard = false,
    this.cube = false,
    List<Color> colors = const [kFxGold],
    int seed = 1,
  }) : _ps = _make(n, dist, size, colors, seed);

  static List<_Particle> _make(
    int n,
    double dist,
    double size,
    List<Color> colors,
    int seed,
  ) {
    final r = math.Random(seed);
    return List.generate(
      n,
      (i) => _Particle(
        angle: r.nextDouble() * math.pi * 2,
        dist: dist * (.45 + r.nextDouble() * .55),
        size: size * (.6 + r.nextDouble() * .8),
        spin: r.nextDouble() * 9,
        life: .7 + r.nextDouble() * .5,
        color: colors[i % colors.length],
      ),
    );
  }
}

class _Particle {
  final double angle, dist, size, spin, life;
  final Color color;
  const _Particle({
    required this.angle,
    required this.dist,
    required this.size,
    required this.spin,
    required this.life,
    required this.color,
  });
}

/// An expanding ring.
class FxRing {
  final double t0, t1;
  final Offset at;
  final Color color;
  final double radius; // final radius, fraction of the scene height
  final double flat; // 1 = circle, .3 = squashed to read as lying on the floor
  final double width;
  const FxRing({
    required this.t0,
    required this.t1,
    required this.at,
    this.color = Colors.white,
    this.radius = .3,
    this.flat = 1,
    this.width = .008,
  });
}

class FxPainter extends CustomPainter {
  final double t;
  final List<FxBurst> bursts;
  final List<FxRing> rings;

  const FxPainter(this.t, {this.bursts = const [], this.rings = const []});

  @override
  void paint(Canvas canvas, Size size) {
    final h = size.height;
    for (final r in rings) {
      final p = fxSeg(t, r.t0, r.t1);
      if (p <= 0 || p >= 1) continue;
      final e = Curves.easeOutCubic.transform(p);
      final c = Offset(r.at.dx * size.width, r.at.dy * h);
      final rad = r.radius * h * e;
      canvas.save();
      canvas.translate(c.dx, c.dy);
      canvas.scale(1, r.flat);
      final paint = Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = math.max(1.5, r.width * h * (1 - p * .6))
        ..color = r.color.withValues(alpha: (1 - p).clamp(0.0, 1.0))
        ..maskFilter = MaskFilter.blur(BlurStyle.normal, r.width * h * .8);
      canvas.drawCircle(Offset.zero, rad, paint);
      canvas.restore();
    }
    for (final b in bursts) {
      final p = fxSeg(t, b.t0, b.t1);
      if (p <= 0 || p >= 1) continue;
      final o = Offset(b.at.dx * size.width, b.at.dy * h);
      for (final q in b._ps) {
        final k = (p / q.life).clamp(0.0, 1.0);
        if (k >= 1) continue;
        final e = 1 - math.pow(1 - k, 3).toDouble();
        final pos =
            o +
            Offset(
              math.cos(q.angle) * q.dist * h * 1.5 * e,
              (math.sin(q.angle) * q.dist + b.rise) * h * e,
            );
        final s = q.size * h * (1 - .7 * k);
        final paint = Paint()..color = q.color.withValues(alpha: 1 - k);
        if (b.shard) {
          canvas.save();
          canvas.translate(pos.dx, pos.dy);
          canvas.rotate(q.spin * k * 2);
          canvas.drawPath(
            Path()
              ..moveTo(0, -s)
              ..lineTo(s * .9, s * .8)
              ..lineTo(-s * .9, s * .8)
              ..close(),
            paint,
          );
          canvas.restore();
        } else {
          // A voxel: a lit square with a darker lower edge, tumbling.
          canvas.save();
          canvas.translate(pos.dx, pos.dy);
          canvas.rotate(q.spin * k * .6);
          final r = Rect.fromCenter(center: Offset.zero, width: s, height: s);
          canvas.drawRect(r, paint);
          canvas.drawRect(
            Rect.fromLTWH(r.left, r.center.dy, r.width, r.height / 2),
            Paint()..color = Colors.black.withValues(alpha: .18 * (1 - k)),
          );
          canvas.restore();
        }
      }
    }
  }

  @override
  bool shouldRepaint(FxPainter old) => old.t != t;
}

/// A full-scene flash: white (or [color]) that peaks at [peak] and fades out
/// over the window [t0]..[t1].
double fxFlash(double t, double t0, double t1, {double peak = 1}) {
  final p = fxSeg(t, t0, t1);
  if (p <= 0 || p >= 1) return 0;
  return peak * (p < .15 ? p / .15 : 1 - (p - .15) / .85);
}

/// A camera shake: a decaying jitter offset for window [t0]..[t1], amplitude
/// [amp] logical pixels. Deterministic in [t].
Offset fxShake(double t, double t0, double t1, double amp) {
  final p = fxSeg(t, t0, t1);
  if (p <= 0 || p >= 1) return Offset.zero;
  final d = 1 - p;
  return Offset(
    math.sin(p * 61) * amp * d,
    math.cos(p * 47 + 1) * amp * d,
  );
}

class FxScene extends StatefulWidget {
  final Duration duration;

  /// Extra time the last frame stays up before [onDone] (a tap ends it sooner).
  final Duration hold;
  final Widget Function(BuildContext context, double t, Size size) builder;
  final VoidCallback onDone;

  /// Tap jumps to the end (and then closes).
  final bool skippable;

  /// The last frame stays until the player taps (a "Continue" scene).
  final bool waitForTap;

  const FxScene({
    super.key,
    required this.duration,
    required this.builder,
    required this.onDone,
    this.hold = Duration.zero,
    this.skippable = true,
    this.waitForTap = false,
  });

  @override
  State<FxScene> createState() => _FxSceneState();
}

class _FxSceneState extends State<FxScene> with SingleTickerProviderStateMixin {
  late final AnimationController _c;
  bool _done = false;
  bool _started = false;

  @override
  void initState() {
    super.initState();
    _c = AnimationController(vsync: this, duration: widget.duration)
      ..addStatusListener((s) {
        if (s == AnimationStatus.completed) _afterEnd();
      });
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_started) return;
    _started = true;
    if (MediaQuery.maybeDisableAnimationsOf(context) ?? false) {
      _c.value = 1;
    } else {
      _c.forward();
    }
  }

  Future<void> _afterEnd() async {
    if (widget.waitForTap) return;
    if (widget.hold > Duration.zero) {
      await Future<void>.delayed(widget.hold);
    }
    _finish();
  }

  void _finish() {
    if (_done || !mounted) return;
    _done = true;
    widget.onDone();
  }

  void _tap() {
    if (!widget.skippable) return;
    if (_c.value < 1) {
      // First tap: jump to the final frame; it then holds (or closes).
      _c.value = 1;
      if (widget.hold <= Duration.zero && !widget.waitForTap) _finish();
    } else {
      _finish();
    }
  }

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => GestureDetector(
    behavior: HitTestBehavior.opaque,
    onTap: _tap,
    child: LayoutBuilder(
      builder: (context, box) => AnimatedBuilder(
        animation: _c,
        builder: (context, _) => ClipRect(
          child: widget.builder(context, _c.value, box.biggest),
        ),
      ),
    ),
  );
}

/// The route name every [showFx] scene carries.
const String kFxRouteName = 'fx-scene';

/// Puts [builder]'s scene over the whole screen; completes when it is done.
Future<void> showFx(
  BuildContext context, {
  required Duration duration,
  required Widget Function(BuildContext context, double t, Size size) builder,
  Duration hold = Duration.zero,
  bool skippable = true,
  bool waitForTap = false,
  Color barrier = const Color(0xCC000000),
}) {
  return showGeneralDialog<void>(
    context: context,
    barrierDismissible: false,
    barrierColor: barrier,
    // Named so [AudioRouteObserver] leaves it silent: a scene brings its own
    // sound (hatch, evolve, level-up); the dialog whoosh under it made one
    // moment two sounds.
    routeSettings: const RouteSettings(name: kFxRouteName),
    transitionDuration: const Duration(milliseconds: 120),
    transitionBuilder: (context, anim, _, child) =>
        FadeTransition(opacity: anim, child: child),
    pageBuilder: (ctx, _, _) => Material(
      type: MaterialType.transparency,
      child: FxScene(
        duration: duration,
        hold: hold,
        skippable: skippable,
        waitForTap: waitForTap,
        onDone: () => Navigator.of(ctx).pop(),
        builder: builder,
      ),
    ),
  );
}

/// Positions [child] centred on [at] (fractions of [size]) — the mock-ups'
/// `left/top + translate(-50%,-50%)`.
Widget fxAt(Size size, Offset at, Widget child, {double dx = 0, double dy = 0}) =>
    Positioned(
      left: at.dx * size.width + dx,
      top: at.dy * size.height + dy,
      child: FractionalTranslation(
        translation: const Offset(-.5, -.5),
        child: child,
      ),
    );

/// A big outlined headline in the style of [FightIntro]'s VS.
TextStyle fxTitle(double size, Color color) => TextStyle(
  fontSize: size,
  color: color,
  fontWeight: FontWeight.w900,
  letterSpacing: size * .02,
  shadows: [
    Shadow(color: const Color(0xFF3C2410), offset: Offset(0, size * .06)),
    Shadow(color: const Color(0xFF3C2410), offset: Offset(size * .04, size * .04)),
    Shadow(color: const Color(0xFF3C2410), offset: Offset(-size * .04, size * .04)),
  ],
);
