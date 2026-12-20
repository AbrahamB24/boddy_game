import 'dart:async';
import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../../../core/theme/voxel_kit.dart' show VoxelBar;
import '../models/status_effects.dart';

// ─────────────────────────────────────────────────────────────────────────────
// BATTLE FX (user 2026-12-06: "der Kampf könnte noch Animationen brauchen")
//
// Pure presentation, nothing here touches the fight:
//
//  * [BattleHpBar]       – the plate's health bar: glides, trails a ghost (the
//                          damage just taken / the heal about to land), washes
//                          white while healing, pulses when nearly dead.
//  * [BattleFxSpec] + [BattleFxOverlay] – a one-shot effect drawn over ONE
//                          monster's own sprite box (heal, buff, debuff, hit,
//                          cleanse, K.O. poof, swap-in, status pop).
//  * [StatusAmbientPainter] – the small living effect of a running status.
//  * [BattleFlightFx]    – something flying from one monster to another (a
//                          spell orb, a drain stream), in screen coordinates.
//  * [CountingHp]        – a number that counts to its new value.
//
// Each effect owns one controller, reads a 0..1 time and draws itself; none of
// them can leave anything half-applied if it is interrupted.
// ─────────────────────────────────────────────────────────────────────────────

double _seg(double t, double a, double b, [Curve curve = Curves.linear]) =>
    curve.transform(((t - a) / (b - a)).clamp(0.0, 1.0));

/// Deterministic 0..1 noise for particle [i] of effect [seed].
double _h(int seed, int i) {
  final x = math.sin(seed * 12.9898 + i * 78.233) * 43758.5453;
  return x - x.floorToDouble();
}

// ═════════════════════════════════════════════════════════════════════════════
// HP BAR
// ═════════════════════════════════════════════════════════════════════════════

/// The battle plate's health bar.
///
/// DAMAGE: the lit blocks drop quickly to the new level while a pale red ghost
/// stays where they were, then slides down after them — you read how much was
/// lost at a glance. HEAL: a pale green ghost marks the NEW level at once and
/// the lit blocks fill up to it slowly, washed with white as they go.
/// Below a quarter of the health the blocks pulse.
class BattleHpBar extends StatefulWidget {
  final int hp;
  final int maxHp;

  /// Whose bar this is. When it changes (another monster took this slot) the
  /// bar snaps to the new level instead of animating a "hit".
  final Object? identity;
  final double height;
  final double block;
  final bool onDark;

  /// Maps a health fraction to the bead colour (green / gold / red).
  final Color Function(double frac) colorOf;

  const BattleHpBar({
    super.key,
    required this.hp,
    required this.maxHp,
    required this.colorOf,
    this.identity,
    this.height = 9,
    this.block = 7,
    this.onDark = true,
  });

  @override
  State<BattleHpBar> createState() => _BattleHpBarState();
}

class _BattleHpBarState extends State<BattleHpBar>
    with TickerProviderStateMixin {
  late final AnimationController _c = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 1100),
  );
  AnimationController? _pulse;

  late double _from;
  late double _to;
  late double _ghostFrom;
  bool _heal = false;

  double _frac(int hp) =>
      widget.maxHp <= 0 ? 0.0 : (hp / widget.maxHp).clamp(0.0, 1.0);

  @override
  void initState() {
    super.initState();
    _from = _to = _ghostFrom = _frac(widget.hp);
    _c.value = 1;
    _syncPulse();
  }

  double get _main {
    final t = _c.value;
    if (_from == _to) return _to;
    final p = _heal
        ? _seg(t, 0.12, 1.0, Curves.easeInOut)
        : _seg(t, 0.0, 0.28, Curves.easeOut);
    return _from + (_to - _from) * p;
  }

  double? get _ghost {
    final t = _c.value;
    if (_from == _to) return null;
    if (_heal) return t < 0.97 ? _to : null;
    final p = _seg(t, 0.38, 1.0, Curves.easeIn);
    final g = _ghostFrom + (_to - _ghostFrom) * p;
    return g > _to ? g : null;
  }

  @override
  void didUpdateWidget(BattleHpBar old) {
    super.didUpdateWidget(old);
    final next = _frac(widget.hp);
    if (old.identity != widget.identity) {
      _from = _to = _ghostFrom = next;
      _heal = false;
      _c.value = 1;
    } else if ((next - _to).abs() > 1e-6) {
      final now = _main;
      final g = _ghost;
      _from = now;
      _to = next;
      _heal = next > now;
      _ghostFrom = math.max(now, g ?? now);
      if (MediaQuery.maybeDisableAnimationsOf(context) ?? false) {
        _c.value = 1;
      } else {
        _c.forward(from: 0);
      }
    }
    _syncPulse();
  }

  void _syncPulse() {
    final low = _to > 0 && _to < 0.25;
    if (low && _pulse == null) {
      _pulse = AnimationController(
        vsync: this,
        duration: const Duration(milliseconds: 900),
      )..repeat(reverse: true);
    } else if (!low && _pulse != null) {
      _pulse!.dispose();
      _pulse = null;
    }
  }

  @override
  void dispose() {
    _c.dispose();
    _pulse?.dispose();
    super.dispose();
  }

  /// Smooth green → gold → red instead of a hard switch at the thresholds.
  Color _color(double f) {
    final red = widget.colorOf(0.1);
    final gold = widget.colorOf(0.45);
    final green = widget.colorOf(0.9);
    if (f <= 0.25) return red;
    if (f < 0.35) return Color.lerp(red, gold, (f - 0.25) / 0.10)!;
    if (f <= 0.55) return gold;
    if (f < 0.65) return Color.lerp(gold, green, (f - 0.55) / 0.10)!;
    return green;
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: Listenable.merge([_c, if (_pulse != null) _pulse!]),
      builder: (context, _) {
        final main = _main;
        final t = _c.value;
        var flash = 0.0;
        if (_from != _to) {
          flash = _heal
              ? math.sin(math.pi * _seg(t, 0.1, 1.0)) * 0.9
              : (t < 0.14 ? 1 - t / 0.14 : 0.0) * 0.8;
        }
        if (_pulse != null) flash = math.max(flash, _pulse!.value * 0.45);
        return VoxelBar(
          value: main,
          color: _color(main),
          height: widget.height,
          block: widget.block,
          onDark: widget.onDark,
          ghost: _ghost,
          ghostColor: _heal ? const Color(0xFFB9F2A8) : const Color(0xFFFFD2C4),
          flash: flash,
        );
      },
    );
  }
}

/// "62" counting to "87" (and back) instead of jumping.
class CountingHp extends StatelessWidget {
  final int value;
  final String suffix;
  final TextStyle? style;
  const CountingHp({
    super.key,
    required this.value,
    this.suffix = '',
    this.style,
  });

  @override
  Widget build(BuildContext context) => TweenAnimationBuilder<double>(
    tween: Tween<double>(end: value.toDouble()),
    duration: const Duration(milliseconds: 650),
    curve: Curves.easeOut,
    builder: (context, v, _) => Text('${v.round()}$suffix', style: style),
  );
}

// ═════════════════════════════════════════════════════════════════════════════
// ONE-SHOT EFFECTS OVER ONE MONSTER
// ═════════════════════════════════════════════════════════════════════════════

enum BattleFxKind {
  heal,
  buff,
  debuff,
  hit,
  hitSuper,
  hitCrit,
  hitResist,
  cleanse,
  ko,
  swap,
  statusPop,
}

class BattleFxSpec {
  final int id;
  final BattleFxKind kind;
  final Color color;
  final Duration delay;
  final MainStatusKind? status;

  const BattleFxSpec({
    required this.id,
    required this.kind,
    this.color = Colors.white,
    this.delay = Duration.zero,
    this.status,
  });

  Duration get duration => switch (kind) {
    BattleFxKind.heal => const Duration(milliseconds: 1200),
    BattleFxKind.buff ||
    BattleFxKind.debuff => const Duration(milliseconds: 950),
    BattleFxKind.hit ||
    BattleFxKind.hitResist => const Duration(milliseconds: 460),
    BattleFxKind.hitSuper => const Duration(milliseconds: 620),
    BattleFxKind.hitCrit => const Duration(milliseconds: 760),
    BattleFxKind.cleanse => const Duration(milliseconds: 900),
    BattleFxKind.ko => const Duration(milliseconds: 800),
    BattleFxKind.swap => const Duration(milliseconds: 750),
    BattleFxKind.statusPop => const Duration(milliseconds: 1000),
  };
}

/// Plays [spec] once, drawn in the box of the sprite it sits in (the monster
/// stands in the lower ~60 % of it, centred), then calls [onDone].
class BattleFxOverlay extends StatefulWidget {
  final BattleFxSpec spec;
  final VoidCallback onDone;
  const BattleFxOverlay({super.key, required this.spec, required this.onDone});

  @override
  State<BattleFxOverlay> createState() => _BattleFxOverlayState();
}

class _BattleFxOverlayState extends State<BattleFxOverlay>
    with SingleTickerProviderStateMixin {
  late final AnimationController _c;
  bool _started = false;
  bool _gone = false;

  @override
  void initState() {
    super.initState();
    _c = AnimationController(vsync: this, duration: widget.spec.duration)
      ..addStatusListener((s) {
        if (s == AnimationStatus.completed && !_gone) {
          _gone = true;
          widget.onDone();
        }
      });
    if (widget.spec.delay == Duration.zero) {
      _started = true;
      _c.forward();
    } else {
      _timer = Timer(widget.spec.delay, () {
        if (!mounted) return;
        setState(() => _started = true);
        _c.forward();
      });
    }
  }

  Timer? _timer;

  @override
  void dispose() {
    _timer?.cancel();
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (!_started) return const SizedBox.shrink();
    final spec = widget.spec;
    return AnimatedBuilder(
      animation: _c,
      builder: (context, _) {
        final t = _c.value;
        return Stack(
          clipBehavior: Clip.none,
          children: [
            Positioned.fill(child: CustomPaint(painter: _FxPainter(spec, t))),
            if (spec.kind == BattleFxKind.statusPop && spec.status != null)
              Positioned.fill(
                child: Align(
                  alignment: Alignment(0, -0.5 - 0.45 * _seg(t, 0, 1)),
                  child: Opacity(
                    opacity: t < 0.7
                        ? 1.0
                        : (1 - (t - 0.7) / 0.3).clamp(0.0, 1.0),
                    child: Transform.scale(
                      scale: _pop(_seg(t, 0, 0.35)) * 1.5,
                      child: Text(
                        spec.status!.emoji,
                        style: const TextStyle(fontSize: 18),
                      ),
                    ),
                  ),
                ),
              ),
          ],
        );
      },
    );
  }

  /// Overshoot pop: 0 → 1.25 → 1.
  static double _pop(double p) {
    if (p <= 0) return 0;
    if (p >= 1) return 1;
    return p < 0.6
        ? 1.25 * Curves.easeOut.transform(p / 0.6)
        : 1.25 - 0.25 * Curves.easeInOut.transform((p - 0.6) / 0.4);
  }
}

class _FxPainter extends CustomPainter {
  final BattleFxSpec spec;
  final double t;
  _FxPainter(this.spec, this.t);

  @override
  void paint(Canvas canvas, Size size) {
    final u = size.height;
    if (u <= 0) return;
    final c = Offset(size.width / 2, u * 0.58);
    final feet = Offset(size.width / 2, u * 0.95);
    final id = spec.id;
    switch (spec.kind) {
      case BattleFxKind.heal:
        _glow(
          canvas,
          c,
          u * 0.6,
          const Color(0xFF6BE06B),
          0.4 * math.sin(math.pi * t),
        );
        _floorRing(
          canvas,
          feet,
          u,
          const Color(0xFF8CF08C),
          _seg(t, 0, 0.8, Curves.easeOut),
          0.5,
        );
        _sparkles(
          canvas,
          feet,
          u,
          id,
          10,
          const [Color(0xFFB9FFB0), Colors.white],
          t,
          rise: 0.75,
        );
      case BattleFxKind.buff:
        _floorRing(
          canvas,
          feet,
          u,
          spec.color,
          _seg(t, 0, 0.7, Curves.easeOut),
          0.45,
        );
        _chevrons(canvas, feet.dx, u, spec.color, t, up: true);
        _sparkles(
          canvas,
          feet,
          u,
          id,
          5,
          [spec.color, Colors.white],
          t,
          rise: 0.6,
        );
      case BattleFxKind.debuff:
        _glow(
          canvas,
          c,
          u * 0.55,
          const Color(0xFF3A0F52),
          0.45 * math.sin(math.pi * t),
        );
        _chevrons(canvas, feet.dx, u, const Color(0xFFC25BE8), t, up: false);
      case BattleFxKind.hit:
        _shards(canvas, c, u, id, 9, spec.color, t, dist: 0.42, size: 0.045);
        _ring(
          canvas,
          c,
          u * 0.3,
          Colors.white,
          _seg(t, 0, 0.6, Curves.easeOut),
        );
      case BattleFxKind.hitSuper:
        _star(
          canvas,
          c,
          u * 0.55,
          spec.color,
          _seg(t, 0, 0.5, Curves.easeOut),
          6,
        );
        _shards(canvas, c, u, id, 16, spec.color, t, dist: 0.6, size: 0.055);
        _ring(
          canvas,
          c,
          u * 0.5,
          Colors.white,
          _seg(t, 0, 0.6, Curves.easeOut),
        );
        _ring(
          canvas,
          c,
          u * 0.75,
          spec.color,
          _seg(t, 0.1, 0.9, Curves.easeOut),
        );
      case BattleFxKind.hitCrit:
        _glow(
          canvas,
          c,
          u * 0.7,
          const Color(0xFFFFE08A),
          0.55 * (1 - _seg(t, 0, 0.5)),
        );
        _star(
          canvas,
          c,
          u * 0.8,
          const Color(0xFFFFE08A),
          _seg(t, 0, 0.5, Curves.easeOut),
          8,
        );
        _shards(
          canvas,
          c,
          u,
          id,
          22,
          const Color(0xFFFFD36B),
          t,
          dist: 0.75,
          size: 0.06,
        );
        _ring(
          canvas,
          c,
          u * 0.6,
          Colors.white,
          _seg(t, 0, 0.55, Curves.easeOut),
        );
        _ring(
          canvas,
          c,
          u * 0.95,
          spec.color,
          _seg(t, 0.12, 0.95, Curves.easeOut),
        );
      case BattleFxKind.hitResist:
        _shards(
          canvas,
          c,
          u,
          id,
          5,
          const Color(0xFFB8B8C8),
          t,
          dist: 0.22,
          size: 0.03,
        );
      case BattleFxKind.cleanse:
        _cleanse(canvas, size, c, u);
        _sparkles(
          canvas,
          feet,
          u,
          id,
          8,
          const [Colors.white, Color(0xFFFFE9A8)],
          t,
          rise: 0.8,
        );
      case BattleFxKind.ko:
        _poof(canvas, feet, u, id);
      case BattleFxKind.swap:
        _beam(canvas, size, feet, u);
        _floorRing(
          canvas,
          feet,
          u,
          Colors.white,
          _seg(t, 0, 0.7, Curves.easeOut),
          0.6,
        );
        _sparkles(
          canvas,
          feet,
          u,
          id,
          8,
          const [Colors.white, Color(0xFFBFE8FF)],
          t,
          rise: 0.7,
        );
      case BattleFxKind.statusPop:
        _shards(
          canvas,
          c + Offset(0, -u * 0.25),
          u,
          id,
          6,
          spec.color,
          t,
          dist: 0.3,
          size: 0.035,
        );
    }
  }

  void _glow(Canvas canvas, Offset c, double r, Color color, double alpha) {
    if (alpha <= 0.01) return;
    final rect = Rect.fromCircle(center: c, radius: r);
    canvas.drawCircle(
      c,
      r,
      Paint()
        ..shader = RadialGradient(
          colors: [
            color.withValues(alpha: alpha),
            color.withValues(alpha: 0),
          ],
        ).createShader(rect),
    );
  }

  void _ring(Canvas canvas, Offset c, double maxR, Color color, double p) {
    if (p <= 0 || p >= 1) return;
    canvas.drawCircle(
      c,
      maxR * p,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = math.max(1.5, maxR * 0.07 * (1 - p))
        ..color = color.withValues(alpha: (1 - p).clamp(0.0, 1.0)),
    );
  }

  /// A ring lying on the floor (squashed), under the monster's feet.
  void _floorRing(
    Canvas canvas,
    Offset feet,
    double u,
    Color color,
    double p,
    double reach,
  ) {
    if (p <= 0 || p >= 1) return;
    canvas.save();
    canvas.translate(feet.dx, feet.dy);
    canvas.scale(1, 0.32);
    canvas.drawCircle(
      Offset.zero,
      u * reach * p + u * 0.05,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = math.max(2.0, u * 0.05 * (1 - p))
        ..color = color.withValues(alpha: (1 - p).clamp(0.0, 1.0)),
    );
    canvas.restore();
  }

  void _shards(
    Canvas canvas,
    Offset c,
    double u,
    int seed,
    int n,
    Color color,
    double t, {
    required double dist,
    required double size,
  }) {
    final p = _seg(t, 0, 1);
    if (p <= 0 || p >= 1) return;
    final e = 1 - math.pow(1 - p, 3).toDouble();
    for (var i = 0; i < n; i++) {
      final a = _h(seed, i) * math.pi * 2;
      final d = dist * u * (0.5 + 0.5 * _h(seed + 7, i)) * e;
      final pos = c + Offset(math.cos(a) * d, math.sin(a) * d * 0.8);
      final s = size * u * (0.6 + _h(seed + 3, i) * 0.8) * (1 - 0.6 * p);
      canvas.save();
      canvas.translate(pos.dx, pos.dy);
      canvas.rotate(a + p * 3);
      canvas.drawPath(
        Path()
          ..moveTo(0, -s)
          ..lineTo(s * 0.7, s)
          ..lineTo(-s * 0.7, s)
          ..close(),
        Paint()..color = color.withValues(alpha: (1 - p).clamp(0.0, 1.0)),
      );
      canvas.restore();
    }
  }

  /// A burst of thin rays from the impact.
  void _star(
    Canvas canvas,
    Offset c,
    double r,
    Color color,
    double p,
    int rays,
  ) {
    if (p <= 0 || p >= 1) return;
    final paint = Paint()
      ..strokeCap = StrokeCap.round
      ..strokeWidth = math.max(2.0, r * 0.06)
      ..color = color.withValues(alpha: (1 - p).clamp(0.0, 1.0));
    for (var i = 0; i < rays; i++) {
      final a = i / rays * math.pi * 2 + 0.3;
      final from = c + Offset(math.cos(a), math.sin(a)) * (r * 0.25 * p);
      final to = c + Offset(math.cos(a), math.sin(a)) * (r * (0.35 + 0.65 * p));
      canvas.drawLine(from, to, paint);
    }
  }

  void _sparkles(
    Canvas canvas,
    Offset feet,
    double u,
    int seed,
    int n,
    List<Color> colors,
    double t, {
    required double rise,
  }) {
    for (var i = 0; i < n; i++) {
      final delay = _h(seed, i) * 0.45;
      final k = ((t - delay) / (1 - delay)).clamp(0.0, 1.0);
      if (k <= 0 || k >= 1) continue;
      final x = feet.dx + (_h(seed + 5, i) - 0.5) * u * 0.7;
      final y =
          feet.dy - u * 0.1 - u * rise * (0.5 + 0.5 * _h(seed + 9, i)) * k;
      final s = u * 0.035 * (0.7 + _h(seed + 2, i) * 0.8);
      final paint = Paint()
        ..color = colors[i % colors.length].withValues(
          alpha: math.sin(math.pi * k).clamp(0.0, 1.0),
        );
      // A plus-shaped twinkle.
      canvas.drawRect(
        Rect.fromCenter(center: Offset(x, y), width: s * 3, height: s),
        paint,
      );
      canvas.drawRect(
        Rect.fromCenter(center: Offset(x, y), width: s, height: s * 3),
        paint,
      );
    }
  }

  void _chevrons(
    Canvas canvas,
    double cx,
    double u,
    Color color,
    double t, {
    required bool up,
  }) {
    for (var i = 0; i < 3; i++) {
      final k = _seg(t, i * 0.14, 0.62 + i * 0.14);
      if (k <= 0 || k >= 1) continue;
      final x = cx + (i - 1) * u * 0.2;
      final from = up ? u * 0.9 : u * 0.2;
      final to = up ? u * 0.2 : u * 0.9;
      final y = from + (to - from) * Curves.easeOut.transform(k);
      final s = u * 0.07;
      final dir = up ? 1.0 : -1.0;
      final path = Path()
        ..moveTo(x - s, y + s * 0.5 * dir)
        ..lineTo(x, y - s * 0.5 * dir)
        ..lineTo(x + s, y + s * 0.5 * dir);
      canvas.drawPath(
        path,
        Paint()
          ..style = PaintingStyle.stroke
          ..strokeCap = StrokeCap.square
          ..strokeJoin = StrokeJoin.miter
          ..strokeWidth = math.max(2.5, u * 0.045)
          ..color = color.withValues(
            alpha: math.sin(math.pi * k).clamp(0.0, 1.0),
          ),
      );
    }
  }

  /// A pale diagonal band sweeping once across the monster.
  void _cleanse(Canvas canvas, Size size, Offset c, double u) {
    final p = _seg(t, 0.05, 0.75, Curves.easeInOut);
    if (p <= 0 || p >= 1) return;
    final w = math.max(size.width, u * 0.9);
    final x = c.dx - w * 0.6 + w * 1.2 * p;
    final a = math.sin(math.pi * p);
    final path = Path()
      ..moveTo(x - u * 0.06, u * 0.15)
      ..lineTo(x + u * 0.1, u * 0.15)
      ..lineTo(x + u * 0.02, u * 0.98)
      ..lineTo(x - u * 0.14, u * 0.98)
      ..close();
    canvas.drawPath(
      path,
      Paint()..color = Colors.white.withValues(alpha: 0.5 * a),
    );
  }

  void _poof(Canvas canvas, Offset feet, double u, int seed) {
    for (var i = 0; i < 9; i++) {
      final k = _seg(t, _h(seed, i) * 0.25, 1);
      if (k <= 0 || k >= 1) continue;
      final x = feet.dx + (_h(seed + 4, i) - 0.5) * u * 0.8;
      final y = feet.dy - u * 0.05 - u * 0.3 * k * (0.5 + _h(seed + 6, i));
      final r = u * (0.07 + 0.1 * k) * (0.7 + _h(seed + 8, i) * 0.6);
      canvas.drawCircle(
        Offset(x, y),
        r,
        Paint()
          ..color = const Color(0xFFD9D4E0).withValues(alpha: 0.55 * (1 - k)),
      );
    }
  }

  /// A column of light from above (a monster stepping in).
  void _beam(Canvas canvas, Size size, Offset feet, double u) {
    final a = math.sin(math.pi * _seg(t, 0, 0.8));
    if (a <= 0.01) return;
    final w = u * 0.34 * (1 - 0.4 * t);
    final rect = Rect.fromLTRB(
      feet.dx - w / 2,
      -u * 0.6,
      feet.dx + w / 2,
      feet.dy,
    );
    canvas.drawRect(
      rect,
      Paint()
        ..shader = LinearGradient(
          begin: Alignment.topCenter,
          end: Alignment.bottomCenter,
          colors: [
            Colors.white.withValues(alpha: 0),
            Colors.white.withValues(alpha: 0.65 * a),
          ],
        ).createShader(rect),
    );
  }

  @override
  bool shouldRepaint(_FxPainter old) => old.t != t;
}

// ═════════════════════════════════════════════════════════════════════════════
// RUNNING STATUS — the small living effect while it lasts
// ═════════════════════════════════════════════════════════════════════════════

class StatusAmbientPainter extends CustomPainter {
  final MainStatusKind kind;

  /// A looping 0..1 clock.
  final double t;
  const StatusAmbientPainter(this.kind, this.t);

  @override
  void paint(Canvas canvas, Size size) {
    final u = size.height;
    if (u <= 0) return;
    final cx = size.width / 2;
    final head = Offset(cx, u * 0.28);
    final body = Offset(cx, u * 0.58);
    final feet = Offset(cx, u * 0.95);
    double ph(int i, int n) => (t + i / n) % 1.0;
    switch (kind) {
      case MainStatusKind.burn:
        for (var i = 0; i < 5; i++) {
          final p = ph(i, 5);
          final x =
              cx + (_h(3, i) - 0.5) * u * 0.5 + math.sin(p * 7 + i) * u * 0.03;
          final y = feet.dy - u * 0.15 - p * u * 0.6;
          canvas.drawCircle(
            Offset(x, y),
            u * 0.03 * (1 - p * 0.7),
            Paint()
              ..color = Color.lerp(
                const Color(0xFFFFD25A),
                const Color(0xFFE25822),
                p,
              )!.withValues(alpha: 1 - p),
          );
        }
      case MainStatusKind.poison:
        for (var i = 0; i < 4; i++) {
          final p = ph(i, 4);
          final x =
              cx + (_h(5, i) - 0.5) * u * 0.45 + math.sin(p * 6 + i) * u * 0.02;
          final y = feet.dy - u * 0.2 - p * u * 0.55;
          canvas.drawCircle(
            Offset(x, y),
            u * (0.02 + 0.03 * p),
            Paint()
              ..style = PaintingStyle.stroke
              ..strokeWidth = 1.6
              ..color = const Color(0xFF8AE05A).withValues(alpha: 1 - p),
          );
        }
      case MainStatusKind.sleep:
        for (var i = 0; i < 3; i++) {
          final p = ph(i, 3);
          final s = u * (0.04 + 0.04 * p);
          final x = head.dx + u * 0.12 + p * u * 0.18;
          final y = head.dy - p * u * 0.3;
          final path = Path()
            ..moveTo(x, y)
            ..lineTo(x + s, y)
            ..lineTo(x, y + s)
            ..lineTo(x + s, y + s);
          canvas.drawPath(
            path,
            Paint()
              ..style = PaintingStyle.stroke
              ..strokeWidth = math.max(1.6, s * 0.3)
              ..color = const Color(
                0xFFD7E8FF,
              ).withValues(alpha: math.sin(math.pi * p)),
          );
        }
      case MainStatusKind.frost:
      case MainStatusKind.freeze:
        if (kind == MainStatusKind.freeze) {
          canvas.drawCircle(
            body,
            u * 0.34,
            Paint()
              ..shader = RadialGradient(
                colors: [
                  const Color(0xFF9FE4FF).withValues(alpha: 0.28),
                  const Color(0xFF9FE4FF).withValues(alpha: 0),
                ],
              ).createShader(Rect.fromCircle(center: body, radius: u * 0.34)),
          );
        }
        for (var i = 0; i < 5; i++) {
          final p = ph(i, 5);
          final x =
              cx + (_h(8, i) - 0.5) * u * 0.6 + math.sin(p * 5 + i) * u * 0.03;
          final y = head.dy + p * u * 0.6;
          canvas.drawCircle(
            Offset(x, y),
            u * 0.018,
            Paint()
              ..color = const Color(
                0xFFE6F8FF,
              ).withValues(alpha: math.sin(math.pi * p)),
          );
        }
      case MainStatusKind.paralysis:
        if ((t * 3) % 1.0 < 0.35) {
          final paint = Paint()
            ..style = PaintingStyle.stroke
            ..strokeWidth = 2
            ..color = const Color(0xFFFFE45A);
          for (var i = 0; i < 2; i++) {
            final x =
                cx +
                (i == 0 ? -1 : 1) *
                    u *
                    (0.12 + 0.08 * _h(11, (t * 3).floor() + i));
            final path = Path()
              ..moveTo(x, u * 0.35)
              ..lineTo(x + u * 0.05, u * 0.5)
              ..lineTo(x - u * 0.03, u * 0.58)
              ..lineTo(x + u * 0.04, u * 0.75);
            canvas.drawPath(path, paint);
          }
        }
      case MainStatusKind.fear:
        for (var i = 0; i < 3; i++) {
          final p = ph(i, 3);
          canvas.drawCircle(
            Offset(head.dx + (i - 1) * u * 0.14, head.dy - p * u * 0.2),
            u * (0.03 + 0.03 * p),
            Paint()
              ..color = const Color(
                0xFF3A1A5A,
              ).withValues(alpha: 0.7 * (1 - p)),
          );
        }
      case MainStatusKind.soaked:
        for (var i = 0; i < 5; i++) {
          final p = ph(i, 5);
          final x = cx + (_h(14, i) - 0.5) * u * 0.5;
          final y = head.dy + p * u * 0.55;
          canvas.drawOval(
            Rect.fromCenter(
              center: Offset(x, y),
              width: u * 0.025,
              height: u * 0.05,
            ),
            Paint()..color = const Color(0xFF6CC8FF).withValues(alpha: 1 - p),
          );
        }
      case MainStatusKind.dazzled:
        for (var i = 0; i < 4; i++) {
          final tw = math.sin(math.pi * ph(i, 4));
          final c = Offset(
            cx + (_h(17, i) - 0.5) * u * 0.55,
            u * 0.3 + _h(19, i) * u * 0.4,
          );
          final s = u * 0.045 * tw;
          final paint = Paint()
            ..color = const Color(0xFFFFF3B0).withValues(alpha: tw);
          canvas.drawRect(
            Rect.fromCenter(center: c, width: s * 3, height: s * 0.8),
            paint,
          );
          canvas.drawRect(
            Rect.fromCenter(center: c, width: s * 0.8, height: s * 3),
            paint,
          );
        }
      case MainStatusKind.confusion:
        for (var i = 0; i < 3; i++) {
          final a = t * math.pi * 2 + i * math.pi * 2 / 3;
          final p = Offset(
            head.dx + math.cos(a) * u * 0.2,
            head.dy - u * 0.12 + math.sin(a) * u * 0.05,
          );
          final s = u * 0.04;
          final paint = Paint()..color = const Color(0xFFFFE45A);
          canvas.drawRect(
            Rect.fromCenter(center: p, width: s * 3, height: s),
            paint,
          );
          canvas.drawRect(
            Rect.fromCenter(center: p, width: s, height: s * 3),
            paint,
          );
        }
      case MainStatusKind.petrify:
        canvas.drawCircle(
          body,
          u * 0.34,
          Paint()
            ..shader = RadialGradient(
              colors: [
                const Color(0xFF8C8C96).withValues(alpha: 0.3),
                const Color(0xFF8C8C96).withValues(alpha: 0),
              ],
            ).createShader(Rect.fromCircle(center: body, radius: u * 0.34)),
        );
        for (var i = 0; i < 3; i++) {
          final p = ph(i, 3);
          canvas.drawRect(
            Rect.fromCenter(
              center: Offset(
                cx + (_h(21, i) - 0.5) * u * 0.4,
                body.dy + p * u * 0.35,
              ),
              width: u * 0.03,
              height: u * 0.03,
            ),
            Paint()..color = const Color(0xFF9A9AA6).withValues(alpha: 1 - p),
          );
        }
    }
  }

  @override
  bool shouldRepaint(StatusAmbientPainter old) =>
      old.t != t || old.kind != kind;
}

// ═════════════════════════════════════════════════════════════════════════════
// SOMETHING FLYING BETWEEN TWO MONSTERS
// ═════════════════════════════════════════════════════════════════════════════

/// A spell orb (or a stream of drained life) flying from [from] to [to], both
/// in GLOBAL screen coordinates; the widget converts them to its own box once
/// it is laid out.
class BattleFlightFx extends StatefulWidget {
  final Offset from;
  final Offset to;
  final Color color;
  final Duration delay;
  final Duration duration;

  /// Particles in the stream: 1 = a single orb with a trail.
  final int count;

  /// Sideways wobble in px (lightning).
  final double jitter;
  final VoidCallback onDone;

  const BattleFlightFx({
    super.key,
    required this.from,
    required this.to,
    required this.color,
    required this.onDone,
    this.delay = Duration.zero,
    this.duration = const Duration(milliseconds: 340),
    this.count = 1,
    this.jitter = 0,
  });

  @override
  State<BattleFlightFx> createState() => _BattleFlightFxState();
}

class _BattleFlightFxState extends State<BattleFlightFx>
    with SingleTickerProviderStateMixin {
  late final AnimationController _c;
  Offset? _a;
  Offset? _b;
  bool _gone = false;

  @override
  void initState() {
    super.initState();
    _c =
        AnimationController(
          vsync: this,
          duration:
              widget.duration +
              (widget.count > 1 ? widget.duration * 0.5 : Duration.zero),
        )..addStatusListener((s) {
          if (s == AnimationStatus.completed && !_gone) {
            _gone = true;
            widget.onDone();
          }
        });
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      final box = context.findRenderObject() as RenderBox?;
      if (box == null || !box.hasSize) {
        _gone = true;
        widget.onDone();
        return;
      }
      setState(() {
        _a = box.globalToLocal(widget.from);
        _b = box.globalToLocal(widget.to);
      });
      if (widget.delay > Duration.zero) {
        _timer = Timer(widget.delay, () {
          if (mounted) _c.forward();
        });
      } else {
        _c.forward();
      }
    });
  }

  Timer? _timer;

  @override
  void dispose() {
    _timer?.cancel();
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (_a == null || _b == null) return const SizedBox.expand();
    return AnimatedBuilder(
      animation: _c,
      builder: (context, _) => CustomPaint(
        size: Size.infinite,
        painter: _FlightPainter(
          _a!,
          _b!,
          widget.color,
          _c.value,
          widget.count,
          widget.jitter,
          widget.key.hashCode,
        ),
      ),
    );
  }
}

class _FlightPainter extends CustomPainter {
  final Offset a, b;
  final Color color;
  final double t;
  final int count;
  final double jitter;
  final int seed;
  _FlightPainter(
    this.a,
    this.b,
    this.color,
    this.t,
    this.count,
    this.jitter,
    this.seed,
  );

  Offset _at(double e, int i) {
    final p = Offset.lerp(a, b, e)!;
    final arc = -math.sin(math.pi * e) * (count > 1 ? 26.0 : 14.0);
    final side = count > 1
        ? (_h(seed, i) - 0.5) * 30 * math.sin(math.pi * e)
        : 0.0;
    final jit = jitter == 0
        ? 0.0
        : math.sin(e * 38 + i) * jitter * math.sin(math.pi * e);
    return p + Offset(side, arc + jit);
  }

  @override
  void paint(Canvas canvas, Size size) {
    if (t <= 0 || t >= 1) return;
    for (var i = 0; i < count; i++) {
      final lag = count > 1 ? i / count * 0.5 : 0.0;
      final k = ((t - lag) / (1 - (count > 1 ? 0.5 : 0.0))).clamp(0.0, 1.0);
      if (k <= 0 || k >= 1) continue;
      final e = Curves.easeIn.transform(k);
      // Trail.
      for (var j = 5; j >= 1; j--) {
        final ke = (e - j * 0.035).clamp(0.0, 1.0);
        canvas.drawCircle(
          _at(ke, i),
          (count > 1 ? 3.0 : 5.5) * (1 - j * 0.14),
          Paint()..color = color.withValues(alpha: 0.5 * (1 - j / 6)),
        );
      }
      final p = _at(e, i);
      final r = count > 1 ? 4.0 : 8.0;
      canvas.drawCircle(
        p,
        r * 1.8,
        Paint()
          ..color = color.withValues(alpha: 0.35)
          ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 5),
      );
      canvas.drawCircle(p, r, Paint()..color = color);
      canvas.drawCircle(p, r * 0.5, Paint()..color = Colors.white);
    }
  }

  @override
  bool shouldRepaint(_FlightPainter old) => old.t != t;
}
