import 'dart:convert' show jsonDecode;
import 'dart:math' as math;
import 'dart:typed_data';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart' show rootBundle;

/// Live fantastic element for baked monsters whose bake exports NAMED anchors
/// (aura.json, tool/blender/std_anim.py `--aura`): the dragon's smoke and
/// embers, the owl's sunlight, the griffin's stone dust, the gorilla's crystal
/// glow (docs/monster_standard.md section 1: the element is live, never baked).
///
/// Same mechanism as the fire tiger's [FireSim]: anchors per frame in SOURCE
/// pixels of the cell (x, y, upx, upy; up = 0.1 model units straight up in the
/// anchor's body part, so its length is the pixel size of 0.1 units), particles
/// are born at the anchors and then live in cell space. One look per species
/// and stage = an [AuraStyle] made of [AuraLayer]s.
///
/// File format:
/// {"names": ["snout", ...], "views": {"front": {"calm": [[x0,y0,ux0,uy0,x1,...], ...], ...}, "se": {"walk": ..., "idle": ...}}}
class AuraData {
  final List<String> names;

  /// clip name -> frames -> 4 numbers per anchor.
  final Map<String, List<Float32List>> clips;
  const AuraData(this.names, this.clips);

  int indexOf(String name) => names.indexOf(name);
}

final Map<String, Future<AuraData>> _auraCache = {};

/// Loads the anchors of one view ('front', 'back', 'se', ...) once per asset.
Future<AuraData> loadAura(String asset, String view) {
  return _auraCache.putIfAbsent('$asset#$view', () async {
    final j =
        jsonDecode(await rootBundle.loadString(asset)) as Map<String, dynamic>;
    final names = [for (final n in j['names'] as List) n as String];
    final v =
        (j['views'] as Map<String, dynamic>)[view] as Map<String, dynamic>?;
    return AuraData(names, {
      if (v != null)
        for (final e in v.entries)
          e.key: [
            for (final f in e.value as List)
              Float32List.fromList([
                for (final n in f as List) (n as num).toDouble(),
              ]),
          ],
    });
  });
}

enum AuraKind {
  /// Soft puffs that grow and fade (smoke, dust); normal blending.
  smoke,

  /// Small bright particles (embers, light motes, sand); additive.
  motes,

  /// A soft light that sits ON the anchor and pulses (no particles).
  glow,

  /// Short four-point twinkles at the anchor (glints on stone, crystal, gold).
  glint,
}

/// One part of a look. Sizes and speeds are in MODEL units (x pixel size of
/// 0.1 units / 0.1), so they scale with every view and stage by themselves.
class AuraLayer {
  final AuraKind kind;
  final List<String> anchors;

  /// Start and end colour over a particle's life (glow: inner and outer).
  final Color color;
  final Color color2;

  /// Particles per second per anchor at intensity 1 (glow: ignored).
  final double rate;

  /// Radius, model units.
  final double size;

  /// Speed along the anchor's up (or [toward]) direction, model units / s;
  /// negative = falls.
  final double rise;
  final double life;

  /// Random birth offset, model units.
  final double spread;

  /// Sideways sway amplitude, model units.
  final double sway;

  /// Drawn under the sprite (the body hides the roots).
  final bool behind;

  /// Multiplier on [rate] / brightness while the monster attacks or plays its
  /// special idle.
  final double boost;

  /// Glow pulse frequency (Hz) and depth (0..1).
  final double pulseHz;
  final double pulse;

  /// When set, particles fly from this anchor TOWARD the emitting anchor and
  /// beyond (the dragon's breath leaves the mouth forward, not up).
  final String? from;

  /// Only while boosted (a breath of fire, a burst of dust).
  final bool onlyBoost;

  const AuraLayer({
    required this.kind,
    required this.anchors,
    required this.color,
    Color? color2,
    this.rate = 4,
    this.size = .03,
    this.rise = .2,
    this.life = 1.0,
    this.spread = .03,
    this.sway = .02,
    this.behind = false,
    this.boost = 2,
    this.pulseHz = .5,
    this.pulse = .2,
    this.from,
    this.onlyBoost = false,
  }) : color2 = color2 ?? color;
}

class AuraStyle {
  final List<AuraLayer> layers;

  /// Overall strength (the element grows with the stage, .45 / .7 / 1.0).
  final double intensity;
  const AuraStyle({this.layers = const [], this.intensity = 1});
}

class _AP {
  double x, y, vx, vy, r, age = 0, life, ph, sw;
  final int layer;
  _AP(
    this.x,
    this.y,
    this.vx,
    this.vy,
    this.r,
    this.life,
    this.ph,
    this.sw,
    this.layer,
  );
}

/// The simulation + painter, independent of any widget (stepped by the sheet
/// player's ticker, or by a test).
class AuraSim {
  final AuraStyle style;
  final math.Random _r = math.Random(11);
  final List<_AP> _parts = [];
  final List<double> _carry;
  double _t = 0;
  double boost = 0; // eased 0..1 toward [boostTarget]
  double boostTarget = 0;
  static const int maxParticles = 260;

  AuraSim({this.style = const AuraStyle()})
    : _carry = List<double>.filled(style.layers.length * 8, 0);

  int get count => _parts.length;

  static ui.Image? _atlas;
  static Future<ui.Image>? _atlasLoad;

  /// 8x8 soft dot shared by every aura (one tiny texture for the whole app).
  static Future<void> init() async {
    if (_atlas != null) return;
    _atlasLoad ??= () async {
      final rec = ui.PictureRecorder();
      final c = Canvas(rec);
      final shader = ui.Gradient.radial(
        const Offset(4, 4),
        4,
        const [Color(0xFFFFFFFF), Color(0x80FFFFFF), Color(0x00FFFFFF)],
        const [0, .45, 1],
      );
      c.drawCircle(const Offset(4, 4), 4, Paint()..shader = shader);
      return rec.endRecording().toImage(8, 8);
    }();
    _atlas = await _atlasLoad;
  }

  static (Offset, Offset)? _anchor(AuraData d, Float32List row, String name) {
    final i = d.indexOf(name);
    if (i < 0 || row.length < i * 4 + 4) return null;
    return (
      Offset(row[i * 4], row[i * 4 + 1]),
      Offset(row[i * 4 + 2], row[i * 4 + 3]),
    );
  }

  void step(double dt, AuraData? d, Float32List? row) {
    dt = dt.clamp(0.0, 0.05);
    _t += dt;
    boost += (boostTarget - boost) * math.min(1.0, dt * 6);
    for (final p in _parts) {
      p.age += dt;
    }
    _parts.removeWhere((p) => p.age >= p.life);
    if (d == null || row == null) return;
    final k = style.intensity;
    for (var li = 0; li < style.layers.length; li++) {
      final l = style.layers[li];
      if (l.kind == AuraKind.glow) continue;
      if (l.onlyBoost && boost < .05) continue;
      final rate =
          l.rate *
          k *
          (l.onlyBoost ? boost * l.boost : 1 + boost * (l.boost - 1));
      for (var ai = 0; ai < l.anchors.length; ai++) {
        final a = _anchor(d, row, l.anchors[ai]);
        if (a == null) continue;
        final int ci = li * 8 + (ai < 7 ? ai : 7);
        _carry[ci] += rate * dt;
        while (_carry[ci] >= 1) {
          _carry[ci] -= 1;
          if (_parts.length >= maxParticles) continue;
          final (pt, up) = a;
          final ul = up.distance;
          if (ul <= 0) continue;
          final pxu = ul / .1;
          var dir = Offset(up.dx / ul, up.dy / ul);
          final f = l.from;
          if (f != null) {
            final b = _anchor(d, row, f);
            if (b != null) {
              final v = pt - b.$1;
              if (v.distance > 0.5) dir = v / v.distance;
            }
          }
          final sp = (l.rise.abs() * (.7 + .6 * _r.nextDouble())) * pxu;
          final sgn = l.rise < 0 ? -1.0 : 1.0;
          final jit = (_r.nextDouble() - .5) * .5;
          final dx = dir.dx * math.cos(jit) - dir.dy * math.sin(jit);
          final dy = dir.dx * math.sin(jit) + dir.dy * math.cos(jit);
          _parts.add(
            _AP(
              pt.dx + (_r.nextDouble() - .5) * 2 * l.spread * pxu,
              pt.dy + (_r.nextDouble() - .5) * 2 * l.spread * pxu,
              dx * sp * sgn,
              dy * sp * sgn,
              l.size * pxu * (.7 + .6 * _r.nextDouble()),
              l.life * (.7 + .6 * _r.nextDouble()),
              _r.nextDouble() * 6.28,
              l.sway * pxu,
              li,
            ),
          );
        }
      }
    }
  }

  void paintBehind(
    Canvas canvas,
    Rect cell,
    Size frame,
    AuraData? d,
    Float32List? row,
  ) => _paint(canvas, cell, frame, d, row, true);

  void paintOver(
    Canvas canvas,
    Rect cell,
    Size frame,
    AuraData? d,
    Float32List? row,
  ) => _paint(canvas, cell, frame, d, row, false);

  void _paint(
    Canvas canvas,
    Rect cell,
    Size frame,
    AuraData? d,
    Float32List? row,
    bool behind,
  ) {
    final img = _atlas;
    if (img == null) return;
    final sc = cell.width / frame.width;
    final k = style.intensity;
    // additive (motes, glow) and normal (smoke) batches
    final add = _Batch(), norm = _Batch();
    final glints = <(Offset, double, Color)>[];
    for (var li = 0; li < style.layers.length; li++) {
      final l = style.layers[li];
      if (l.behind != behind || l.kind != AuraKind.glow) continue;
      if (d == null || row == null) continue;
      for (var ai = 0; ai < l.anchors.length; ai++) {
        final a = _anchor(d, row, l.anchors[ai]);
        if (a == null) continue;
        final pxu = a.$2.distance / .1;
        final pu = .5 + .5 * math.sin(_t * 2 * math.pi * l.pulseHz + ai * 1.7);
        final r =
            l.size * pxu * (1 - l.pulse + l.pulse * pu) * (1 + boost * .25);
        final al = (.55 + .45 * pu) * math.min(1.0, k) * (1 + boost * .4);
        add.dot(cell, sc, a.$1, r * 1.8, _withA(l.color2, l.color2.a * al));
        add.dot(cell, sc, a.$1, r, _withA(l.color, l.color.a * al));
      }
    }
    for (final p in _parts) {
      final l = style.layers[p.layer];
      if (l.behind != behind) continue;
      final a = p.age / p.life;
      final sway = math.sin(p.age * 3 + p.ph) * p.sw * math.min(1.0, a * 3);
      final x = p.x + p.vx * p.age + sway;
      final y = p.y + p.vy * p.age;
      final col = Color.lerp(l.color, l.color2, a)!;
      switch (l.kind) {
        case AuraKind.smoke:
          final r = p.r * (.6 + 1.6 * a);
          final fade = math.min(1.0, a * 6) * (1 - a);
          norm.dot(cell, sc, Offset(x, y), r, _withA(col, col.a * fade));
        case AuraKind.motes:
          final tw = .75 + .25 * math.sin(p.age * 14 + p.ph);
          final r = p.r * (1 - .6 * a) * tw;
          final fade = math.min(1.0, a * 5) * (1 - a);
          add.dot(cell, sc, Offset(x, y), r, _withA(col, col.a * fade));
        case AuraKind.glint:
          final s = math.sin(math.pi * a);
          glints.add((Offset(x, y), p.r * s, _withA(col, col.a * s)));
        case AuraKind.glow:
          break;
      }
    }
    norm.draw(canvas, img, BlendMode.srcOver);
    add.draw(canvas, img, BlendMode.plus);
    if (glints.isNotEmpty) {
      final paint = Paint()
        ..blendMode = BlendMode.plus
        ..strokeCap = StrokeCap.round;
      for (final (o, r, c) in glints) {
        final q = Offset(cell.left + o.dx * sc, cell.top + o.dy * sc);
        final rr = r * sc;
        if (rr < .4) continue;
        paint
          ..color = c
          ..strokeWidth = math.max(.8, rr * .22);
        canvas.drawLine(q.translate(-rr, 0), q.translate(rr, 0), paint);
        canvas.drawLine(q.translate(0, -rr), q.translate(0, rr), paint);
      }
    }
  }

  static Color _withA(Color c, double a) =>
      c.withValues(alpha: a.clamp(0.0, 1.0));
}

class _Batch {
  final List<double> tf = [];
  final List<double> rc = [];
  final List<int> col = [];

  void dot(Rect cell, double sc, Offset p, double r, Color c) {
    if (c.a <= .004 || r <= 0) return;
    final s = (r * 2 * sc) / 8;
    tf.addAll([
      s,
      0,
      cell.left + p.dx * sc - 4 * s,
      cell.top + p.dy * sc - 4 * s,
    ]);
    rc.addAll([0, 0, 8, 8]);
    col.add(c.toARGB32());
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

/// The four looks of Part A (docs/monster_standard.md): one fantastic element
/// per line, growing with the stage.
abstract final class AuraLooks {
  static const List<double> _k = [.5, .75, 1.0];

  /// Dragon (fire): smoke curls from the snout, embers and a glowing throat;
  /// in the attack and the special idle a breath of fire leaves the mouth.
  static AuraStyle dragon(int stage) => AuraStyle(
    intensity: _k[stage],
    layers: [
      const AuraLayer(
        kind: AuraKind.glow,
        anchors: ['chest'],
        color: Color(0x66FF7A1E),
        color2: Color(0x22FF3A0A),
        size: .07,
        pulseHz: .45,
        pulse: .35,
      ),
      const AuraLayer(
        kind: AuraKind.smoke,
        anchors: ['snout'],
        color: Color(0x88B8AEA6),
        color2: Color(0x00706862),
        rate: 3.2,
        size: .028,
        rise: .22,
        life: 1.7,
        spread: .01,
        sway: .03,
        boost: 1.6,
      ),
      const AuraLayer(
        kind: AuraKind.motes,
        anchors: ['snout', 'tail'],
        color: Color(0xFFFFD27A),
        color2: Color(0xFFFF5A14),
        rate: 2.2,
        size: .012,
        rise: .30,
        life: .9,
        spread: .015,
        boost: 2,
      ),
      const AuraLayer(
        kind: AuraKind.motes,
        anchors: ['mouth'],
        from: 'head',
        onlyBoost: true,
        color: Color(0xFFFFE6A0),
        color2: Color(0xFFFF4A10),
        rate: 26,
        boost: 1,
        size: .026,
        rise: .9,
        life: .45,
        spread: .02,
        sway: .01,
      ),
    ],
  );

  /// Bull (fire, cinderhawk): the volcano on its back is alive. Always a glowing
  /// crater with a thin trail of ash smoke and a few rising sparks; in the
  /// special idle and the attack it erupts (more smoke, a burst of sparks and
  /// lava bits). One anchor: `crater`, riding on the body.
  static AuraStyle bull(int stage) => AuraStyle(
    intensity: _k[stage],
    layers: [
      const AuraLayer(
        kind: AuraKind.glow,
        anchors: ['crater'],
        color: Color(0x88FF8A22),
        color2: Color(0x22FF3A0A),
        size: .07,
        pulseHz: .6,
        pulse: .4,
        boost: 1.6,
      ),
      AuraLayer(
        kind: AuraKind.smoke,
        anchors: const ['crater'],
        color: const Color(0x99564A46),
        color2: const Color(0x00322C2A),
        rate: 3.4,
        size: .03 + .006 * stage,
        rise: .26,
        life: 2.1,
        spread: .035 + .02 * stage,
        sway: .035,
        boost: 3.2,
      ),
      AuraLayer(
        kind: AuraKind.motes,
        anchors: const ['crater'],
        color: const Color(0xFFFFD27A),
        color2: const Color(0xFFFF4A10),
        rate: 3.0,
        size: .011,
        rise: .38,
        life: 1.0,
        spread: .03 + .015 * stage,
        sway: .02,
        boost: 2.5,
      ),
      AuraLayer(
        kind: AuraKind.motes,
        anchors: const ['crater'],
        onlyBoost: true,
        color: const Color(0xFFFFE6A0),
        color2: const Color(0xFFFF3A08),
        rate: 22,
        boost: 1,
        size: .016,
        rise: .85,
        life: .75,
        spread: .04 + .02 * stage,
        sway: .05,
      ),
    ],
  );

  /// Owl (light, solarion): starlight that fits the night-blue plumage. A
  /// soft halo behind the head breathes, the star mark on the back glows,
  /// cyan star dust drifts off the wing tips and tail, stars twinkle.
  static AuraStyle owl(int stage) => AuraStyle(
    intensity: _k[stage],
    layers: [
      AuraLayer(
        kind: AuraKind.glow,
        anchors: const ['head'],
        behind: true,
        color: const Color(0x4498E4FF),
        color2: const Color(0x228C6CFF),
        size: .16 + .05 * stage,
        pulseHz: .22,
        pulse: .25,
      ),
      const AuraLayer(
        kind: AuraKind.glow,
        anchors: ['back'],
        color: Color(0x6690F0FF),
        color2: Color(0x2260C8FF),
        size: .035,
        pulseHz: .5,
        pulse: .5,
      ),
      const AuraLayer(
        kind: AuraKind.motes,
        anchors: ['wing_p', 'wing_n', 'tail'],
        color: Color(0xFFE6FBFF),
        color2: Color(0xFF7FE0FF),
        rate: 1.8,
        size: .012,
        rise: .12,
        life: 1.8,
        spread: .03,
        sway: .03,
        boost: 2.5,
      ),
      const AuraLayer(
        kind: AuraKind.glint,
        anchors: ['crown', 'chest', 'back'],
        color: Color(0xFFF2FCFF),
        rate: .7,
        size: .03,
        rise: 0,
        life: .5,
        spread: .04,
        boost: 2,
      ),
    ],
  );

  /// Griffin (stone, cragmole): glittering stone dust trickles from the
  /// wings, the paws stir dust when it attacks or rears up, amber glints.
  static AuraStyle griffin(int stage) => AuraStyle(
    intensity: _k[stage],
    layers: [
      const AuraLayer(
        kind: AuraKind.motes,
        anchors: ['wing_p', 'wing_n', 'wingm_p', 'wingm_n'],
        color: Color(0xCCF2DDAE),
        color2: Color(0x99C49A5A),
        rate: 1.3,
        size: .010,
        rise: -.14,
        life: 1.6,
        spread: .04,
        sway: .02,
        boost: 2.5,
      ),
      const AuraLayer(
        kind: AuraKind.smoke,
        anchors: ['foot_fp', 'foot_fn', 'foot_hp', 'foot_hn'],
        onlyBoost: true,
        color: Color(0x66C9B38C),
        color2: Color(0x00A08868),
        rate: 3,
        boost: 1,
        size: .035,
        rise: .08,
        life: 1.1,
        spread: .04,
        sway: .04,
      ),
      const AuraLayer(
        kind: AuraKind.glint,
        anchors: ['chest', 'wingm_p', 'wingm_n'],
        color: Color(0xFFFFE2A0),
        rate: .5,
        size: .028,
        rise: 0,
        life: .45,
        spread: .05,
        boost: 2,
      ),
    ],
  );

  /// Gorilla (stone, terraking): the stones (stages 1, 2) and the crystals
  /// (stage 3) glow from inside and pulse slowly, sparkles rise from them,
  /// the fists raise dust when it smashes.
  static AuraStyle gorilla(int stage) => AuraStyle(
    intensity: _k[stage],
    layers: [
      AuraLayer(
        kind: AuraKind.glow,
        anchors: const ['crys_p', 'crys_n', 'crown', 'back'],
        color: stage == 2 ? const Color(0x77D8ECFF) : const Color(0x55E6EEF6),
        color2: stage == 2 ? const Color(0x337AB8FF) : const Color(0x22A8C0DA),
        size: .05 + .015 * stage,
        pulseHz: .3,
        pulse: .45,
      ),
      AuraLayer(
        kind: AuraKind.motes,
        anchors: const ['crys_p', 'crys_n', 'crown', 'back'],
        color: const Color(0xFFF4FAFF),
        color2: stage == 2 ? const Color(0xFF8CC4FF) : const Color(0xFFB8C8D8),
        rate: .9 + .5 * stage,
        size: .010,
        rise: .16,
        life: 1.5,
        spread: .04,
        sway: .02,
        boost: 2.5,
      ),
      const AuraLayer(
        kind: AuraKind.glint,
        anchors: ['crys_p', 'crys_n', 'crown'],
        color: Color(0xFFFFFFFF),
        rate: .6,
        size: .03,
        rise: 0,
        life: .45,
        spread: .05,
        boost: 2,
      ),
      const AuraLayer(
        kind: AuraKind.smoke,
        anchors: ['hand_p', 'hand_n'],
        onlyBoost: true,
        color: Color(0x5598A0AA),
        color2: Color(0x00787E88),
        rate: 4,
        boost: 1,
        size: .04,
        rise: .1,
        life: 1.0,
        spread: .05,
        sway: .04,
      ),
    ],
  );
}
