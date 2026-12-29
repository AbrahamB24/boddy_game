import 'dart:math' as math;
import 'dart:typed_data';
import 'dart:ui' as ui;

import 'package:flutter/foundation.dart' show ValueListenable;
import 'package:flutter/material.dart';
import 'package:flutter/scheduler.dart';

/// Live fire for baked monsters (the fire tiger line). The sprite is baked WITHOUT
/// fire; this layer draws ember particles that follow per-frame anchor points
/// exported by the bake (tool/blender/tiger_anim.py, TIGER_ANCHORS). Look = the
/// "Glut" style of docs/renders/monsters/tiger_anim/fire_mockup: dense small
/// rising embers born along the spine and at the tail tip, a hot glow on the
/// fur, nothing drawn over the head.
///
/// Draw order: [FireSim.paintBehind] (under the sprite, so the body hides the
/// roots: the fire "comes from inside"), the sprite, then [FireSim.paintGlow].

/// Anchor names, in the order they are stored in the bake's fire json.
const int kFireCrest = 7; // c0..c6, nape to hip
const int kFireTail = 7;
const int kFireHead = 8;
const int kFireAnchors = 9;

/// One frame of anchors in SOURCE frame pixels: a point and an "up" vector
/// (0.1 model units, so its length is the pixel size of 0.1 units).
class FireAnchors {
  final List<Offset> p;
  final List<Offset> up;
  const FireAnchors(this.p, this.up);

  /// [v] = 9 anchors x (x, y, upx, upy), already in source pixels.
  factory FireAnchors.fromFlat(List<double> v) {
    return FireAnchors(
      [for (var i = 0; i < kFireAnchors; i++) Offset(v[i * 4], v[i * 4 + 1])],
      [
        for (var i = 0; i < kFireAnchors; i++)
          Offset(v[i * 4 + 2], v[i * 4 + 3]),
      ],
    );
  }

  static FireAnchors lerp(FireAnchors a, FireAnchors b, double t) {
    return FireAnchors(
      [for (var i = 0; i < a.p.length; i++) Offset.lerp(a.p[i], b.p[i], t)!],
      [for (var i = 0; i < a.up.length; i++) Offset.lerp(a.up[i], b.up[i], t)!],
    );
  }
}

/// Per-stage look knobs. The defaults are the fire tiger's "Glut"; every other
/// monster's live element (frost mist, bubbles, pollen, spores, light motes,
/// shadow smoke ...) is a style over the SAME anchors (docs/monster_standard.md
/// section 1: "eigene FireStyle-artige Stile über denselben Ankermechanismus").
class FireStyle {
  /// Particle count multiplier (the cub burns smaller than the saber tiger).
  final double intensity;

  /// Radius (model units) of the head disc that is kept free of glow.
  final double headRadius;

  /// Particle colour over its life: young, middle, old (null = fire ramp).
  final List<Color>? ramp;

  /// Light laid over the sprite along the line (null = warm fire glow).
  final Color? glow;

  /// Colour of the small square sparks (null = fire orange).
  final Color? spark;

  /// Speed along "up" (1 = fire; small = hovering motes; negative = sinking).
  final double rise;

  /// Particle size, lifetime, sideways sway and emission multipliers.
  final double size, life, sway, rate;

  /// Emission at the tail anchor and at the head anchor (fire: 1 and 0).
  final double tail, headEmit;

  /// Spark rate multiplier.
  final double sparks;

  /// > 0: the glow breathes at this frequency (Hz) instead of flickering.
  final double pulse;

  /// Glow strength multiplier (0 = no glow on the body).
  final double glowK;

  /// Radius (model units) of a soft light ring drawn BEHIND the head anchor,
  /// raised by [haloLift] model units (0 = none). Used for halos.
  final double halo, haloLift;
  final Color haloColor;

  /// false = particles are drawn normally (dark smoke) instead of added light.
  final bool additive;

  const FireStyle({
    this.intensity = 1,
    this.headRadius = .3,
    this.ramp,
    this.glow,
    this.spark,
    this.rise = 1,
    this.size = 1,
    this.life = 1,
    this.sway = 1,
    this.rate = 1,
    this.tail = 1,
    this.headEmit = 0,
    this.sparks = 1,
    this.pulse = 0,
    this.glowK = 1,
    this.halo = 0,
    this.haloLift = 0,
    this.haloColor = const Color(0xFFFFE9A8),
    this.additive = true,
  });
}

class _P {
  double x, y, ux, uy, vy, r, age = 0, life, ph, fq, sw;
  final bool ember;
  _P(
    this.x,
    this.y,
    this.ux,
    this.uy,
    this.vy,
    this.r,
    this.life,
    this.ph,
    this.fq,
    this.sw,
    this.ember,
  );
}

/// The particle simulation + painter, independent of any widget so it can be
/// stepped by a Ticker (or by a test).
class FireSim {
  final FireStyle style;
  final math.Random _r = math.Random(7);
  final List<_P> _parts = [];
  double _t = 0;
  double boost = 0; // eased 0..1 toward [boostTarget]
  double boostTarget = 0;

  /// 16 x 8 atlas: left 8x8 soft dot, right 8x8 solid square (embers).
  ui.Image? atlas;

  FireSim({this.style = const FireStyle()});

  Future<void> init() async {
    final rec = ui.PictureRecorder();
    final c = Canvas(rec);
    final shader = ui.Gradient.radial(
      const Offset(4, 4),
      4,
      const [Color(0xFFFFFFFF), Color(0x73FFFFFF), Color(0x00FFFFFF)],
      const [0, .5, 1],
    );
    c.drawCircle(const Offset(4, 4), 4, Paint()..shader = shader);
    c.drawRect(const Rect.fromLTWH(8, 0, 8, 8), Paint()..color = Colors.white);
    atlas = await rec.endRecording().toImage(16, 8);
  }

  void dispose() => atlas?.dispose();

  int get count => _parts.length;

  /// Spine curve through the crest anchors: 70 samples of position + up.
  List<(Offset, Offset)> _line(FireAnchors a) {
    final out = <(Offset, Offset)>[];
    const n = 70;
    for (var i = 0; i <= n; i++) {
      final f = i / n * (kFireCrest - 1);
      final j = math.min(kFireCrest - 2, f.floor());
      final q = f - j;
      out.add((
        Offset.lerp(a.p[j], a.p[j + 1], q)!,
        Offset.lerp(a.up[j], a.up[j + 1], q)!,
      ));
    }
    return out;
  }

  void step(double dt, FireAnchors a) {
    dt = dt.clamp(0.0, 0.05);
    _t += dt;
    boost += (boostTarget - boost) * math.min(1.0, dt * 8);
    for (final p in _parts) {
      p.age += dt;
    }
    _parts.removeWhere((p) => p.age >= p.life);
    final st = style;
    final k = st.intensity;
    final line = _line(a);
    // spine embers: a travelling swell makes the crest denser in waves
    var n = dt * 60 * 7.5 * 2.4 * k * st.rate * (1 + boost * .9);
    var cnt = n.floor() + (_r.nextDouble() < n % 1 ? 1 : 0);
    for (var i = 0; i < cnt; i++) {
      final s = _r.nextDouble();
      final (pt, up) =
          line[math.min(line.length - 1, (s * line.length).floor())];
      final swell =
          .55 +
          .45 * math.sin(s * 13 - _t * 5) +
          .2 * math.sin(s * 29 + _t * 9);
      if (_r.nextDouble() > math.max(.15, swell)) continue;
      final l = up.distance == 0 ? 1.0 : up.distance;
      final pxu = l / .1;
      final ux = up.dx / l, uy = up.dy / l;
      _parts.add(
        _P(
          pt.dx - ux * .05 * pxu + (_r.nextDouble() - .5) * .03 * pxu,
          pt.dy - uy * .05 * pxu,
          ux,
          uy,
          (.38 + _r.nextDouble() * .55) *
              (.8 + .4 * swell) *
              pxu *
              .6 *
              st.rise *
              (1 + boost * .5),
          (.045 + _r.nextDouble() * .05) * pxu * .62 * st.size,
          (.55 + _r.nextDouble() * .5) * st.life * (1 + boost * .3),
          _r.nextDouble() * 6.28,
          4 + _r.nextDouble() * 5,
          (.05 + _r.nextDouble() * .09) * pxu * st.sway,
          false,
        ),
      );
    }
    // head emitter (crowns, antlers, halos)
    if (st.headEmit > 0) {
      final hp = a.p[kFireHead], hu = a.up[kFireHead];
      final hl = hu.distance == 0 ? 1.0 : hu.distance;
      final hpxu = hl / .1;
      n = dt * 60 * 1.6 * st.headEmit * k * (1 + boost * .8);
      cnt = n.floor() + (_r.nextDouble() < n % 1 ? 1 : 0);
      for (var i = 0; i < cnt; i++) {
        _parts.add(
          _P(
            hp.dx + (_r.nextDouble() - .5) * .22 * hpxu,
            hp.dy + (_r.nextDouble() - .5) * .10 * hpxu,
            hu.dx / hl,
            hu.dy / hl,
            (.30 + _r.nextDouble() * .40) * hpxu * st.rise,
            (.04 + _r.nextDouble() * .05) * hpxu * .7 * st.size,
            (.7 + _r.nextDouble() * .6) * st.life,
            _r.nextDouble() * 6.28,
            3 + _r.nextDouble() * 4,
            (.05 + _r.nextDouble() * .08) * hpxu * st.sway,
            false,
          ),
        );
      }
    }
    // sparks
    n = dt * 60 * .5 * st.sparks * (1 + boost);
    cnt = n.floor() + (_r.nextDouble() < n % 1 ? 1 : 0);
    for (var i = 0; i < cnt; i++) {
      final (pt, up) = line[_r.nextInt(line.length)];
      final l = up.distance == 0 ? 1.0 : up.distance;
      final pxu = l / .1;
      _parts.add(
        _P(
          pt.dx,
          pt.dy,
          up.dx / l,
          up.dy / l,
          (.5 + _r.nextDouble() * .6) * pxu * st.rise,
          1,
          (.9 + _r.nextDouble() * .8) * st.life,
          _r.nextDouble() * 6.28,
          4,
          .05 * pxu,
          true,
        ),
      );
    }
    // tail tip
    final tp = a.p[kFireTail], tu = a.up[kFireTail];
    final tl = tu.distance == 0 ? 1.0 : tu.distance;
    final tpxu = tl / .1;
    n = 1.3 * dt * 60 * (1 + boost * .8) * .7 * 1.8 * k * st.tail;
    cnt = n.floor() + (_r.nextDouble() < n % 1 ? 1 : 0);
    for (var i = 0; i < cnt; i++) {
      _parts.add(
        _P(
          tp.dx + (_r.nextDouble() - .5) * .14 * tpxu * .5,
          tp.dy + (_r.nextDouble() - .3) * .14 * tpxu * .3,
          tu.dx / tl,
          tu.dy / tl,
          (.42 + _r.nextDouble() * .34) * tpxu * st.rise * (1 + boost * .5),
          .14 * tpxu * .85 * (.45 + _r.nextDouble() * .45) * st.size,
          .9 * (.7 + _r.nextDouble() * .6) * st.life * (1 + boost * .25),
          _r.nextDouble() * 6.28,
          3 + _r.nextDouble() * 4,
          (.04 + _r.nextDouble() * .07) * tpxu * st.sway,
          false,
        ),
      );
    }
  }

  // palette ramp of the "Glut" style, or the style's own three colours
  Color _ramp(double a) {
    final r = style.ramp;
    if (r != null && r.length >= 3) {
      if (a < .25) return r[0];
      if (a < .55) return r[1];
      final c = r[2];
      return c.withValues(alpha: (c.a * (1 - a) * 2.2).clamp(0.0, 1.0));
    }
    if (a < .25) return const Color.fromRGBO(255, 205, 100, .6);
    if (a < .55) return const Color.fromRGBO(255, 95, 25, .55);
    return Color.fromRGBO(140, 20, 5, (.4 * (1 - a) * 2.2).clamp(0.0, 1.0));
  }

  /// Under the sprite: every ember.
  void paintBehind(Canvas canvas, Rect cell, Size frame) {
    final img = atlas;
    if (img == null || _parts.isEmpty) return;
    final sc = cell.width / frame.width;
    final tf = Float32List(_parts.length * 4);
    final rc = Float32List(_parts.length * 4);
    final col = Int32List(_parts.length);
    var i = 0;
    for (final p in _parts) {
      final a = p.age / p.life;
      final rise = p.vy * p.age;
      final sway =
          math.sin(p.age * p.fq + p.ph) * p.sw * math.min(1.0, a * 2.5);
      final x = p.x + p.ux * rise + (-p.uy) * sway;
      final y = p.y + p.uy * rise;
      final double rad;
      final Color c;
      if (p.ember) {
        rad = (1.5 + (p.ph % 1)) * .5 * style.size.clamp(.6, 2.0);
        final sp = style.spark;
        c = sp == null
            ? Color.fromRGBO(255, (150 + 80 * (1 - a)).round(), 60, 1 - a)
            : sp.withValues(alpha: sp.a * (1 - a));
      } else {
        rad =
            p.r * (1.05 - .85 * a) * (.75 + .25 * math.sin(p.age * 17 + p.ph));
        c = _ramp(a);
      }
      // scos, ssin, tx, ty: scale = diameter / 8 atlas px, centred on (x, y)
      final s = (rad * 2 * sc) / 8;
      tf[i * 4] = s;
      tf[i * 4 + 1] = 0;
      tf[i * 4 + 2] = cell.left + x * sc - 4 * s;
      tf[i * 4 + 3] = cell.top + y * sc - 4 * s;
      final off = p.ember ? 8.0 : 0.0;
      rc[i * 4] = off;
      rc[i * 4 + 1] = 0;
      rc[i * 4 + 2] = off + 8;
      rc[i * 4 + 3] = 8;
      col[i] = c.toARGB32();
      i++;
    }
    canvas.drawRawAtlas(
      img,
      tf,
      rc,
      col,
      BlendMode.modulate,
      null,
      Paint()
        ..blendMode = style.additive ? BlendMode.plus : BlendMode.srcOver
        ..filterQuality = FilterQuality.low,
    );
  }

  /// Under the sprite: a soft ring of light behind the head anchor (halos).
  void paintHalo(Canvas canvas, Rect cell, Size frame, FireAnchors a) {
    if (style.halo <= 0) return;
    final sc = cell.width / frame.width;
    final hu = a.up[kFireHead];
    final l = hu.distance == 0 ? 1.0 : hu.distance;
    final pxu = l / .1;
    final c0 = a.p[kFireHead] + hu / l * (style.haloLift * pxu);
    final c = Offset(cell.left + c0.dx * sc, cell.top + c0.dy * sc);
    final r = style.halo * pxu * sc * (1 + boost * .12);
    final br = .85 + .15 * math.sin(_t * 2 * math.pi * .35);
    final hc = style.haloColor;
    canvas.drawCircle(
      c,
      r * 1.6,
      Paint()
        ..shader = ui.Gradient.radial(
          c,
          r * 1.6,
          [
            hc.withValues(alpha: .30 * br),
            hc.withValues(alpha: .10 * br),
            hc.withValues(alpha: 0),
          ],
          const [0, .55, 1],
        )
        ..blendMode = BlendMode.plus,
    );
    canvas.drawCircle(
      c,
      r,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = math.max(1.0, r * .16)
        ..color = hc.withValues(alpha: .75 * br)
        ..maskFilter = MaskFilter.blur(BlurStyle.normal, math.max(.5, r * .06))
        ..blendMode = BlendMode.plus,
    );
  }

  /// Over the sprite: warm light on the fur along the spine, faded out around
  /// the head so nothing glows on the face.
  void paintGlow(Canvas canvas, Rect cell, Size frame, FireAnchors a) {
    final img = atlas;
    if (img == null || style.glowK <= 0) return;
    final sc = cell.width / frame.width;
    final line = _line(a);
    final gc = style.glow ?? const Color.fromRGBO(255, 110, 30, .62);
    final breathe = style.pulse > 0
        ? .55 + .45 * math.sin(_t * 2 * math.pi * style.pulse)
        : 1.0;
    final hu = a.up[kFireHead].distance;
    final hpx = (hu == 0 ? 1.0 : hu) / .1;
    final hp = a.p[kFireHead];
    final hr = style.headRadius * hpx;
    final tf = <double>[];
    final rc = <double>[];
    final col = <int>[];
    for (var i = 0; i < line.length; i += 4) {
      final (p, up) = line[i];
      var f = 1.0;
      final d = (p - hp).distance / hr;
      f = ((d - 1.0) / .8).clamp(0.0, 1.0);
      f = f * f * (3 - 2 * f);
      if (f < .02) continue;
      final pxu = up.distance / .1;
      final flick = style.pulse > 0 ? 1.0 : (.85 + .15 * math.sin(_t * 12 + i));
      final r = .13 * pxu * (1 + boost * .4) * flick;
      final s = (r * 2 * sc) / 8;
      tf.addAll([
        s,
        0,
        cell.left + p.dx * sc - 4 * s,
        cell.top + p.dy * sc - 4 * s,
      ]);
      rc.addAll([0, 0, 8, 8]);
      col.add(
        gc
            .withValues(
              alpha: (gc.a * f * style.glowK * breathe).clamp(0.0, 1.0),
            )
            .toARGB32(),
      );
    }
    if (col.isEmpty) return;
    canvas.drawRawAtlas(
      img,
      Float32List.fromList(tf),
      Float32List.fromList(rc),
      Int32List.fromList(col),
      BlendMode.modulate,
      null,
      Paint()
        ..blendMode = style.additive ? BlendMode.plus : BlendMode.srcOver
        ..filterQuality = FilterQuality.low,
    );
  }
}

class _FirePainter extends CustomPainter {
  final FireSim sim;
  final ValueListenable<FireAnchors?> anchors;
  final Size frame;
  final bool glow;
  final Listenable tick;
  _FirePainter(this.sim, this.anchors, this.frame, this.glow, this.tick)
    : super(repaint: tick);

  @override
  void paint(Canvas canvas, Size size) {
    final scale = math.min(
      size.width / frame.width,
      size.height / frame.height,
    );
    final w = frame.width * scale, h = frame.height * scale;
    final cell = Rect.fromLTWH(
      (size.width - w) / 2,
      (size.height - h) / 2,
      w,
      h,
    );
    if (glow) {
      final a = anchors.value;
      if (a != null) sim.paintGlow(canvas, cell, frame, a);
    } else {
      final a = anchors.value;
      if (a != null) sim.paintHalo(canvas, cell, frame, a);
      sim.paintBehind(canvas, cell, frame);
    }
  }

  @override
  bool shouldRepaint(covariant _FirePainter old) => false;
}

/// Wraps a baked sprite (any child that fills the same box and keeps the cell's
/// aspect) with the fire layers. [anchors] is the current, already interpolated
/// anchor set; update it every animation frame. [boost] eases the fire up for
/// roars and pounces.
class FireLayered extends StatefulWidget {
  final Widget child;
  final Size frame;
  final ValueNotifier<FireAnchors?> anchors;
  final FireStyle style;
  final double boost;
  const FireLayered({
    super.key,
    required this.child,
    required this.frame,
    required this.anchors,
    this.style = const FireStyle(),
    this.boost = 0,
  });

  @override
  State<FireLayered> createState() => _FireLayeredState();
}

class _FireLayeredState extends State<FireLayered>
    with SingleTickerProviderStateMixin {
  late final FireSim _sim = FireSim(style: widget.style);
  late final Ticker _ticker;
  final ValueNotifier<int> _tick = ValueNotifier<int>(0);
  Duration _last = Duration.zero;

  @override
  void initState() {
    super.initState();
    _sim.init().then((_) => mounted ? setState(() {}) : null);
    _ticker = createTicker((d) {
      final dt = (d - _last).inMicroseconds / 1e6;
      _last = d;
      final a = widget.anchors.value;
      if (a != null) {
        _sim.boostTarget = widget.boost;
        _sim.step(dt, a);
        _tick.value++;
      }
    })..start();
  }

  @override
  void dispose() {
    _ticker.dispose();
    _tick.dispose();
    _sim.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Stack(
      fit: StackFit.expand,
      children: [
        CustomPaint(
          painter: _FirePainter(
            _sim,
            widget.anchors,
            widget.frame,
            false,
            _tick,
          ),
        ),
        widget.child,
        CustomPaint(
          painter: _FirePainter(
            _sim,
            widget.anchors,
            widget.frame,
            true,
            _tick,
          ),
        ),
      ],
    );
  }
}
