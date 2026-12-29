import 'dart:math' as math;
import 'dart:typed_data';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';

import '../../../core/ui/sfx.g.dart';
import '../models/ability_def.dart';
import '../models/creature_enums.dart';
import 'monster_sheet.dart' show MonsterAnchorProbe;

// ─────────────────────────────────────────────────────────────────────────────
// MONSTER MOVES (monster-moves pass 2026-12-29, docs/monster_moves.md)
//
// Every monster sounds and attacks in its OWN way, out of its body and its
// fantastic element: the bull's volcano erupts and lobs lava bombs. Purely
// visual and audible — damage, type and hit logic stay with the engine.
//
//  * [kMonsterMoves]   species id -> [MonsterMoveSpec] (data, no switch in
//                      battle_screen.dart)
//  * [MonsterMoves]    when a move counts as the signature, the voice takes
//  * [SignatureMoveFx] the live attack: windup on the body, release, flight,
//                      impact, drawn in Flutter over the whole battlefield
//
// The shared fight sound (battle_screen._actionSounds) keeps playing; the
// monster's cast and hit are an EXTRA layer on top of it.
// ─────────────────────────────────────────────────────────────────────────────

/// The shape of a signature attack. One painter per kind.
enum MoveKind {
  /// Lava bombs out of a crater in a high arc, a lava splash on landing (bull).
  volcano,
}

class MonsterMoveSpec {
  /// Asset stem of the line ('bull'), for the docs and the lab.
  final String line;
  final MoveKind kind;

  /// The live-element anchor the attack bursts out of (aura.json name), read
  /// through [MonsterAnchorProbe]. A line without anchors falls back to
  /// [sourceFy] down the middle of its sprite box.
  final String source;
  final double sourceFy;

  /// The voice: two or more real takes, played round-robin ([MonsterMoves.cry]).
  final List<Sfx> cries;

  /// Windup + release, started with the action; and the impact, played when
  /// the blow lands (the shared hit cues sound with it).
  final Sfx cast;
  final Sfx hit;

  /// Palette: the glow, the hot core, the dark crust, the smoke.
  final Color hot;
  final Color core;
  final Color crust;
  final Color smoke;

  const MonsterMoveSpec({
    required this.line,
    required this.kind,
    required this.source,
    this.sourceFy = 0.35,
    required this.cries,
    required this.cast,
    required this.hit,
    required this.hot,
    required this.core,
    required this.crust,
    required this.smoke,
  });
}

/// Species id -> its move. Only lines with their new art (not in
/// kPlaceholderArtSpecies) get one; see docs/monster_moves.md for the plan.
const Map<String, MonsterMoveSpec> kMonsterMoves = {
  // Bull (Embull / Forgehorn / Volcanox): "Vulkanausbruch".
  'cinderhawk': MonsterMoveSpec(
    line: 'bull',
    kind: MoveKind.volcano,
    source: 'crater',
    cries: [Sfx.cryBull, Sfx.cryBullB],
    cast: Sfx.moveBullCast,
    hit: Sfx.moveBullHit,
    hot: Color(0xFFFF8A22),
    core: Color(0xFFFFB347),
    crust: Color(0xFF4A1A10),
    smoke: Color(0xFF4E4440),
  ),
};

abstract final class MonsterMoves {
  /// The move grows with the stage (stage 1 small, 3 big), like FireStyle.
  static const List<double> intensities = [.45, .7, 1.0];
  static double intensity(int stage) => intensities[stage.clamp(0, 2)];

  /// Stage 1 is a little quieter than stage 3 (same clips).
  static double volume(int stage) => const [.78, .9, 1.0][stage.clamp(0, 2)];

  static MonsterMoveSpec? of(String? speciesId) =>
      speciesId == null ? null : kMonsterMoves[speciesId];

  /// The signature plays for the species' own signature ability and for every
  /// damaging move of its OWN element (the bull's fire moves); the plain
  /// neutral attack and borrowed elements keep the shared orb.
  static MonsterMoveSpec? signature({
    required String speciesId,
    required CreatureElement own,
    required CreatureElement hit,
    required AbilityDef? ability,
  }) {
    final s = kMonsterMoves[speciesId];
    if (s == null || ability == null) return null;
    if (ability.signatureSpecies == speciesId) return s;
    if (own != CreatureElement.neutral && hit == own) return s;
    return null;
  }

  static final math.Random _rng = math.Random();
  static final Map<String, int> _last = {};

  /// Which of [count] takes of [group] plays next: random, never the same
  /// one twice in a row.
  static int nextTake(String group, int count) {
    if (count <= 1) return 0;
    var i = _rng.nextInt(count);
    if (i == (_last[group] ?? -1)) i = (i + 1) % count;
    _last[group] = i;
    return i;
  }

  /// The species' own voice (a take that differs from the last one), or null
  /// when it has none yet (the caller plays its element's cry).
  static Sfx? cry(String? speciesId) {
    final s = of(speciesId);
    if (s == null || s.cries.isEmpty) return null;
    return s.cries[nextTake('cry:$speciesId', s.cries.length)];
  }
}

// ═════════════════════════════════════════════════════════════════════════════
// THE LIVE ATTACK
// ═════════════════════════════════════════════════════════════════════════════

/// One signature attack, over the whole battlefield (all points GLOBAL):
/// windup at the body's [probe] anchor (live, it follows the lunge), release,
/// the flight to every [targets] point, landing at [landAt] after the start,
/// the impact on the target and on the ground at [targetFeet].
class SignatureMoveFx extends StatefulWidget {
  final MonsterMoveSpec spec;
  final int stage;
  final MonsterAnchorProbe? probe;

  /// Where the attack comes from when the probe has nothing (flat art), and
  /// the drawing unit then (px, about a tenth of the creature's height).
  final Offset fallbackSource;
  final double fallbackUnit;
  final List<Offset> targets;
  final List<Offset> targetFeet;

  /// The attacker's feet (the stamp); null = no stamp.
  final Offset? stomp;
  final Duration landAt;
  final VoidCallback onDone;
  final int seed;

  const SignatureMoveFx({
    super.key,
    required this.spec,
    required this.stage,
    required this.probe,
    required this.fallbackSource,
    this.fallbackUnit = 10,
    required this.targets,
    required this.targetFeet,
    required this.landAt,
    required this.onDone,
    this.stomp,
    this.seed = 1,
  });

  /// How long it runs in all: the landing, the last bomb's stagger, the splash.
  static Duration total(Duration landAt) =>
      landAt + const Duration(milliseconds: 80 + 560);

  @override
  State<SignatureMoveFx> createState() => _SignatureMoveFxState();
}

class _SignatureMoveFxState extends State<SignatureMoveFx>
    with SingleTickerProviderStateMixin {
  late final AnimationController _c;
  late final _VolcanoPlan _plan;
  bool _gone = false;

  @override
  void initState() {
    super.initState();
    _plan = _VolcanoPlan(
      math.Random(widget.seed),
      MonsterMoves.intensity(widget.stage),
      widget.stage,
      math.max(1, widget.targets.length),
      widget.landAt.inMicroseconds / 1e6,
    );
    _c =
        AnimationController(
            vsync: this,
            duration: SignatureMoveFx.total(widget.landAt),
          )
          ..addStatusListener((s) {
            if (s == AnimationStatus.completed && !_gone) {
              _gone = true;
              widget.onDone();
            }
          })
          ..forward();
    _dotImage();
  }

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  static ui.Image? _dot;
  static Future<ui.Image>? _dotLoad;

  /// 16 x 16 soft dot, shared by every move (one tiny texture).
  void _dotImage() {
    if (_dot != null) return;
    _dotLoad ??= () {
      final rec = ui.PictureRecorder();
      final c = Canvas(rec);
      c.drawCircle(
        const Offset(8, 8),
        8,
        Paint()
          ..shader = ui.Gradient.radial(
            const Offset(8, 8),
            8,
            const [Color(0xFFFFFFFF), Color(0x88FFFFFF), Color(0x00FFFFFF)],
            const [0, .45, 1],
          ),
      );
      return rec.endRecording().toImage(16, 16);
    }();
    _dotLoad!.then((img) {
      _dot = img;
      if (mounted) setState(() {});
    }, onError: (_) {});
  }

  // The source point, live: the crater rides the body through its lunge. The
  // drawing unit is a tenth of the creature's drawn height (all fighters stand
  // about equally tall; the stage scales through the intensity).
  ({Offset at, double unit}) _source() {
    final p = widget.probe?.global(widget.spec.source);
    if (p != null && p.body > 4) {
      return (at: p.at, unit: (p.body * .1).clamp(4.0, 18.0));
    }
    return (at: widget.fallbackSource, unit: widget.fallbackUnit);
  }

  @override
  Widget build(BuildContext context) {
    return RepaintBoundary(
      child: AnimatedBuilder(
        animation: _c,
        builder: (context, _) {
          final box = context.findRenderObject();
          if (box is! RenderBox || !box.hasSize || _dot == null) {
            return const SizedBox.expand();
          }
          final t = _c.value * _c.duration!.inMicroseconds / 1e6;
          final src = _source();
          final local = box.globalToLocal(src.at);
          _plan.capture(t, local, src.unit);
          return CustomPaint(
            size: Size.infinite,
            painter: _VolcanoPainter(
              plan: _plan,
              spec: widget.spec,
              t: t,
              source: local,
              targets: [
                for (final g in widget.targets) box.globalToLocal(g),
              ],
              feet: [for (final g in widget.targetFeet) box.globalToLocal(g)],
              stomp: widget.stomp == null
                  ? null
                  : box.globalToLocal(widget.stomp!),
              dot: _dot!,
            ),
          );
        },
      ),
    );
  }
}

// ── The bull's eruption, planned once (seeded), drawn analytically ──────────

class _Spark {
  final double born, life, vx, vy, r;
  const _Spark(this.born, this.life, this.vx, this.vy, this.r);
}

class _VolcanoPlan {
  final double k; // intensity .45 / .7 / 1.0
  final double release; // s: the crater bursts
  final double land; // s: the first bomb lands
  final List<_Spark> pre = []; // windup sparks, in units
  final List<_Spark> fountain = []; // release sparks, in units
  final List<_Spark> puffs = []; // smoke at the crater
  final List<double> launchAt = [];
  final List<double> landAtS = [];
  final List<double> arc = []; // apex height factor
  final List<Offset> aimJitter = []; // in units
  final List<List<_Spark>> splash = []; // per bomb, in units
  final List<Offset?> launchFrom = [];
  double unit = 9;

  _VolcanoPlan(math.Random r, this.k, int stage, int targets, this.land)
    : release = (land * 0.22).clamp(0.08, 0.13) {
    double u(double a, double b) => a + (b - a) * r.nextDouble();
    for (var i = 0; i < (3 + 4 * k).round(); i++) {
      pre.add(_Spark(u(0, release), u(.18, .3), u(-1.2, 1.2), u(-9, -5), u(.10, .18)));
    }
    for (var i = 0; i < (8 + 16 * k).round(); i++) {
      final a = -math.pi / 2 + u(-.6, .6);
      final s = u(12, 26) * (.8 + .3 * k);
      fountain.add(
        _Spark(release + u(0, .07), u(.32, .6), math.cos(a) * s, math.sin(a) * s, u(.10, .22)),
      );
    }
    for (var i = 0; i < (2 + 3 * k).round(); i++) {
      puffs.add(_Spark(release + u(0, .14), u(.55, .85), u(-1.2, 1.2), u(-4.5, -2.5), u(.45, .7)));
    }
    final bombs = math.max(targets, const [1, 2, 3][stage.clamp(0, 2)]);
    for (var i = 0; i < bombs; i++) {
      launchAt.add(release + .035 * i);
      landAtS.add(land + .035 * i);
      arc.add(u(.5, .7));
      aimJitter.add(i == 0 ? Offset.zero : Offset(u(-1.6, 1.6), u(-.8, .8)));
      launchFrom.add(null);
      splash.add([
        for (var j = 0; j < (6 + 10 * k).round(); j++)
          () {
            final a = -math.pi + u(.15, math.pi - .15);
            final s = u(9, 22) * (.8 + .3 * k);
            return _Spark(0, u(.32, .55), math.cos(a) * s, math.sin(a) * s, u(.12, .28) * (.8 + .4 * k));
          }(),
      ]);
    }
  }

  /// Freezes each bomb's launch point when it leaves the crater.
  void capture(double t, Offset source, double u) {
    if (t <= release + .02) unit = u;
    for (var i = 0; i < launchAt.length; i++) {
      if (launchFrom[i] == null && t >= launchAt[i]) launchFrom[i] = source;
    }
  }
}

class _VolcanoPainter extends CustomPainter {
  final _VolcanoPlan plan;
  final MonsterMoveSpec spec;
  final double t;
  final Offset source;
  final List<Offset> targets;
  final List<Offset> feet;
  final Offset? stomp;
  final ui.Image dot;

  _VolcanoPainter({
    required this.plan,
    required this.spec,
    required this.t,
    required this.source,
    required this.targets,
    required this.feet,
    required this.stomp,
    required this.dot,
  });

  static const double _g = 60; // units / s^2: sparks and drops fall

  /// The highest point (smallest y) of the quadratic arc y0 -> c -> y1.
  static double _arcTop(double y0, double c, double y1) {
    final den = y0 - 2 * c + y1;
    if (den.abs() < 1e-6) return math.min(y0, y1);
    final e = ((y0 - c) / den).clamp(0.0, 1.0);
    final m = 1 - e;
    return m * m * y0 + 2 * m * e * c + e * e * y1;
  }

  Offset _bezier(Offset a, Offset c, Offset b, double e) {
    final m = 1 - e;
    return a * (m * m) + c * (2 * m * e) + b * (e * e);
  }

  @override
  void paint(Canvas canvas, Size size) {
    if (targets.isEmpty) return;
    final u = plan.unit;
    final k = plan.k;
    final add = _Batch(), norm = _Batch();
    final solid = Paint();

    // ── stamp: a flat dust ring at the attacker's feet ──
    final st = stomp;
    if (st != null && t < .32) {
      final p = t / .32;
      final rr = u * (1.8 + 3.2 * p) * (.8 + .4 * k);
      canvas.drawOval(
        Rect.fromCenter(center: st, width: rr * 2, height: rr * .7),
        Paint()
          ..style = PaintingStyle.stroke
          ..strokeWidth = math.max(1, u * .22 * (1 - p))
          ..color = const Color(0xFF8A7460).withValues(alpha: .55 * (1 - p)),
      );
    }

    // ── the crater glows up, bursts at release, settles ──
    final rel = plan.release;
    double glow;
    if (t < rel) {
      glow = (t / rel) * (t / rel);
    } else if (t < rel + .08) {
      glow = 1.0 + .5 * (1 - (t - rel) / .08);
    } else if (t < plan.land) {
      glow = 1.0 - .55 * ((t - rel - .08) / math.max(.01, plan.land - rel - .08));
    } else {
      glow = math.max(0, .45 - (t - plan.land) * 2.5);
    }
    if (glow > 0) {
      add.dot(source, u * (1.1 + 1.2 * k) * (.6 + .4 * glow), spec.hot.withValues(alpha: (.5 * glow).clamp(0, 1)));
      add.dot(source, u * (.45 + .4 * k) * (.7 + .3 * glow), spec.core.withValues(alpha: (.85 * glow).clamp(0, 1)));
    }

    // windup sparks and the release fountain, born at the (live) crater
    void sparks(List<_Spark> list, Color c0, Color c1) {
      for (final s in list) {
        final a = t - s.born;
        if (a < 0 || a > s.life) continue;
        final f = a / s.life;
        final p = source + Offset(s.vx * a, s.vy * a + .5 * _g * a * a) * u;
        final col = Color.lerp(c0, c1, f)!.withValues(alpha: (1 - f) * .95);
        add.dot(p, u * s.r * 3.4 * (1 - .5 * f), col);
      }
    }

    sparks(plan.pre, const Color(0xFFFFE6A0), spec.hot);
    sparks(plan.fountain, const Color(0xFFFFF0B8), const Color(0xFFFF4A10));

    // smoke out of the crater (normal blending, grows and fades)
    for (final s in plan.puffs) {
      final a = t - s.born;
      if (a < 0 || a > s.life) continue;
      final f = a / s.life;
      final p = source + Offset(s.vx * a, s.vy * a) * u;
      norm.dot(p, u * s.r * (1 + 1.6 * f) * 2, spec.smoke.withValues(alpha: .5 * math.sin(math.pi * f)));
    }

    // ── the bombs: quadratic arcs crater -> target ──
    for (var i = 0; i < plan.launchAt.length; i++) {
      final from = plan.launchFrom[i];
      if (from == null) continue;
      final tgt = targets[i % targets.length] + plan.aimJitter[i] * u;
      final t0 = plan.launchAt[i], t1 = plan.landAtS[i];
      final e = ((t - t0) / (t1 - t0));
      final dist = (tgt - from).distance;
      // A high lob, but never out of the top of the screen: the arc's own
      // peak is halfway between the chord and the control point.
      final mid = (from + tgt) / 2;
      final margin = size.height * .06 + u * 3;
      var cy = math.min(from.dy, tgt.dy) - dist * plan.arc[i] - u * 3;
      for (var n = 0; n < 4; n++) {
        final top = _arcTop(from.dy, cy, tgt.dy);
        if (top >= margin) break;
        cy += (margin - top) * 2;
      }
      final apex = Offset(mid.dx, cy);
      final rb = u * (.55 + .35 * k) * (i == 0 ? 1 : .8);
      if (e > 0 && e < 1) {
        // trail of glow behind it
        for (var j = 6; j >= 1; j--) {
          final ej = e - j * .045;
          if (ej <= 0) continue;
          add.dot(_bezier(from, apex, tgt, ej), rb * (2.2 - j * .22), spec.hot.withValues(alpha: .38 * (1 - j / 7)));
        }
        // embers dropping off it
        for (var j = 1; j <= 3; j++) {
          final eb = j * .25;
          if (e < eb) continue;
          final a = (e - eb) * (t1 - t0);
          if (a > .3) continue;
          final p = _bezier(from, apex, tgt, eb) + Offset(0, .5 * _g * a * a) * u;
          add.dot(p, u * .3 * (1 - a / .3), spec.core.withValues(alpha: .8 * (1 - a / .3)));
        }
        final p = _bezier(from, apex, tgt, e);
        add.dot(p, rb * 3.0, spec.hot.withValues(alpha: .45));
        canvas.drawCircle(p, rb, solid..color = spec.crust);
        canvas.drawCircle(p + Offset(rb * .12, -rb * .12), rb * .62, solid..color = spec.core);
        canvas.drawCircle(p + Offset(rb * .2, -rb * .2), rb * .28, solid..color = const Color(0xFFFFE6A0));
      }

      // ── impact: flash, lava splash, a burning puddle and a shock ring ──
      final a = t - t1;
      if (a < 0) continue;
      final ground = feet.isEmpty ? tgt : feet[i % feet.length];
      if (a < .16) {
        final f = a / .16;
        add.dot(tgt, u * (1.3 + 1.0 * k) * (1 + .4 * f), const Color(0xFFFFE6A0).withValues(alpha: .7 * (1 - f)));
        add.dot(tgt, u * (2.4 + 1.8 * k), spec.hot.withValues(alpha: .3 * (1 - f)));
      }
      if (a < .3) {
        final f = a / .3;
        final rr = u * (2 + (4 + 3 * k) * f);
        canvas.drawOval(
          Rect.fromCenter(center: ground, width: rr * 2, height: rr * .62),
          Paint()
            ..style = PaintingStyle.stroke
            ..strokeWidth = math.max(1, u * .3 * (1 - f))
            ..color = spec.hot.withValues(alpha: .7 * (1 - f)),
        );
      }
      if (a < .56) {
        final f = a / .56;
        final w = u * (3 + 2 * k);
        add.oval(ground, w, w * .38, spec.hot.withValues(alpha: .36 * (1 - f)));
      }
      for (final s in plan.splash[i]) {
        if (a > s.life) continue;
        final f = a / s.life;
        final p = tgt + Offset(s.vx * a, s.vy * a + .5 * _g * 1.15 * a * a) * u;
        final col = Color.lerp(const Color(0xFFFFD27A), spec.crust, f)!;
        canvas.drawCircle(p, u * s.r * 1.5 * (1 - .35 * f), solid..color = col.withValues(alpha: 1 - f * f));
        add.dot(p, u * s.r * 3.4, spec.hot.withValues(alpha: .4 * (1 - f)));
      }
      if (a < .5) {
        final f = a / .5;
        for (var j = 0; j < (1 + 2 * k).round(); j++) {
          final p = tgt + Offset((j - 1) * u * .9, -u * (1 + 4 * f));
          norm.dot(p, u * (.8 + 1.4 * f), spec.smoke.withValues(alpha: .4 * math.sin(math.pi * f)));
        }
      }
    }
    norm.draw(canvas, dot, BlendMode.srcOver);
    add.draw(canvas, dot, BlendMode.plus);
  }

  @override
  bool shouldRepaint(_VolcanoPainter old) => true;
}

/// Soft dots in one drawRawAtlas call (no blur, no saveLayer).
class _Batch {
  final List<double> tf = [];
  final List<double> rc = [];
  final List<int> col = [];

  void dot(Offset p, double r, Color c) {
    if (c.a <= .004 || r <= .2) return;
    final s = r * 2 / 16;
    tf.addAll([s, 0, p.dx - 8 * s, p.dy - 8 * s]);
    rc.addAll([0, 0, 16, 16]);
    col.add(c.toARGB32());
  }

  /// A squashed soft dot: drawn as three dots side by side (atlas transforms
  /// are uniform scale + rotation only).
  void oval(Offset p, double rx, double ry, Color c) {
    for (final dx in const [-.5, 0.0, .5]) {
      dot(p + Offset(dx * rx, 0), ry * 1.15, c);
    }
  }

  void draw(Canvas canvas, ui.Image img, BlendMode mode) {
    if (col.isEmpty) return;
    canvas.drawRawAtlas(
      img,
      Float32List.fromList(tf),
      Float32List.fromList(rc),
      Int32List.fromList(col),
      BlendMode.modulate,
      null,
      Paint()
        ..blendMode = mode
        ..filterQuality = FilterQuality.low,
    );
  }
}
