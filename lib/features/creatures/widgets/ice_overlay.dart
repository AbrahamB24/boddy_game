import 'dart:convert' show jsonDecode;
import 'dart:math' as math;
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart' show rootBundle;

/// Live ice for the frost otter line (tool/blender/otter_anim.py --live).
///
/// The sprite is baked WITHOUT its ice crystals and whiskers. This layer draws
/// them on top, glowing and pulsing, following per-frame anchors the bake
/// exported (docs/monster_standard.md: the fantastic element is live, never
/// baked). Items:
///   * crystal 'c': root + tip (source px), shaft width (px), visibility 0..1
///     (1 = in front of the body for the camera, 0 = hidden behind it)
///   * whisker 'w': root, bezier control, tip (source px), visibility
class IceItem {
  final bool whisker;
  final double thickness; // whisker: model-unit hair radius
  final double radius; // crystal: model-unit radius
  const IceItem(this.whisker, this.thickness, this.radius);
}

class IceData {
  final List<IceItem> items;

  /// clip name -> frames -> flat row (see [IceSim.paint] for the layout).
  final Map<String, List<List<double>>> clips;
  const IceData(this.items, this.clips);
}

/// Per-stage look: how much the crystals glow, and the pulse pattern.
class IceStyle {
  /// 0 = one slow heartbeat on the few crystals (stage 1),
  /// 1 = alternating pulses (stage 2), 2 = a wave running neck -> tail (stage 3).
  final int pattern;
  final double glow;
  const IceStyle({this.pattern = 0, this.glow = .8});
}

final Map<String, Future<IceData>> _iceCache = {};

/// Loads the anchors of one view ('front' | 'back') once per asset.
Future<IceData> loadIce(String asset, String view) {
  return _iceCache.putIfAbsent('$asset#$view', () async {
    final j =
        jsonDecode(await rootBundle.loadString(asset)) as Map<String, dynamic>;
    final items = [
      for (final m in j['items'] as List)
        (m as Map<String, dynamic>)['k'] == 'w'
            ? IceItem(true, (m['th'] as num).toDouble(), 0)
            : IceItem(false, 0, (m['rr'] as num).toDouble()),
    ];
    final clips =
        (j['views'] as Map<String, dynamic>)[view] as Map<String, dynamic>;
    return IceData(items, {
      for (final e in clips.entries)
        e.key: [
          for (final f in e.value as List)
            [for (final n in f as List) (n as num).toDouble()],
        ],
    });
  });
}

class IceSim {
  final IceStyle style;
  double _t = 0;
  double boost = 0; // eased 0..1 toward [boostTarget]
  double boostTarget = 0;
  IceSim({this.style = const IceStyle()});

  void step(double dt) {
    dt = dt.clamp(0.0, 0.05);
    _t += dt;
    boost += (boostTarget - boost) * math.min(1.0, dt * 6);
  }

  /// 0..1 pulse of crystal [i] of [n].
  double _pulse(int i, int n) {
    final u = n <= 1 ? 0.0 : i / (n - 1);
    double s;
    switch (style.pattern) {
      case 0: // slow heartbeat: a soft double beat every ~3 s
        final p = (_t / 3.0) % 1.0;
        s = math.max(
          math.exp(-math.pow((p - .10) / .07, 2)),
          .7 * math.exp(-math.pow((p - .26) / .08, 2)),
        );
        break;
      case 1: // neighbours take turns
        s = .5 + .5 * math.sin(_t * 2.1 + (i.isEven ? 0 : math.pi));
        s = s * s;
        break;
      default: // a wave from the neck over the back down to the tail
        s = .5 + .5 * math.sin(_t * 2.6 - u * 6.0);
        s = math.pow(s, 2.2).toDouble();
    }
    return (.22 + .78 * s) * (1 + boost * .6);
  }

  /// Row layout per item: crystal = x0 y0 x1 y1 widthPx vis, whisker = x0 y0 cx cy x1 y1 vis
  /// (all source px of the [frame] cell, which was drawn into [cell]).
  void paint(
    Canvas canvas,
    Rect cell,
    Size frame,
    IceData data,
    List<double> row,
  ) {
    final sc = cell.width / frame.width;
    Offset pt(double x, double y) =>
        Offset(cell.left + x * sc, cell.top + y * sc);
    var o = 0;
    var nCrystals = 0;
    for (final it in data.items) {
      if (!it.whisker) nCrystals++;
    }
    var ci = 0;
    final glows = <(Offset, double, double)>[];
    final shapes = <void Function()>[];
    for (final it in data.items) {
      if (it.whisker) {
        if (o + 7 > row.length) break;
        final vis = ((row[o + 6] - .1) / .6).clamp(0.0, 1.0);
        final a = pt(row[o], row[o + 1]);
        final c0 = pt(row[o + 2], row[o + 3]);
        final b = pt(row[o + 4], row[o + 5]);
        o += 7;
        if (vis <= 0) continue;
        final k = o.toDouble();
        shapes.add(() {
          // the hair sways a hair: the control point drifts slowly
          final sway =
              Offset(
                math.sin(_t * 1.7 + k) * .9,
                math.cos(_t * 1.3 + k * .7) * .7,
              ) *
              sc;
          final path = Path()
            ..moveTo(a.dx, a.dy)
            ..quadraticBezierTo(
              c0.dx + sway.dx,
              c0.dy + sway.dy,
              b.dx + sway.dx * 1.5,
              b.dy + sway.dy * 1.5,
            );
          canvas.drawPath(
            path,
            Paint()
              ..style = PaintingStyle.stroke
              ..strokeCap = StrokeCap.round
              ..strokeWidth = math.max(.9, 1.15 * sc * (it.thickness / .003))
              ..color = const Color(0xFFF2F8FF).withValues(alpha: .86 * vis),
          );
        });
        continue;
      }
      if (o + 6 > row.length) break;
      final root = pt(row[o], row[o + 1]);
      final tip = pt(row[o + 2], row[o + 3]);
      final w = row[o + 4] * sc;
      final vis = ((row[o + 5] - .1) / .6).clamp(0.0, 1.0);
      o += 6;
      final idx = ci++;
      if (vis <= 0) continue;
      final pulse = _pulse(idx, nCrystals).clamp(0.0, 1.6);
      final d = tip - root;
      final len = d.distance;
      if (len < 1.5) continue;
      glows.add((Offset.lerp(root, tip, .55)!, len, pulse * vis));
      shapes.add(
        () => _crystal(
          canvas,
          root,
          tip,
          d,
          len,
          math.max(w, len * .09),
          pulse,
          vis,
          idx,
        ),
      );
    }
    // soft glow first (additive), then the crystals and hairs over it
    for (final (p, len, a) in glows) {
      final r = math.min(len * (.50 + .12 * a) * style.glow + 3, 26 * sc);
      canvas.drawCircle(
        p,
        r,
        Paint()
          ..blendMode = BlendMode.plus
          ..shader = ui.Gradient.radial(p, r, [
            const Color(0xFF55D8FF).withValues(alpha: (.17 * a).clamp(0.0, .3)),
            const Color(0xFF55D8FF).withValues(alpha: 0),
          ]),
      );
    }
    for (final s in shapes) {
      s();
    }
  }

  void _crystal(
    Canvas canvas,
    Offset root,
    Offset tip,
    Offset d,
    double len,
    double w,
    double pulse,
    double vis,
    int idx,
  ) {
    final u = d / len;
    final n = Offset(-u.dy, u.dx);
    final base = root;
    final sh = Offset.lerp(root, tip, .68)!;
    final rl = base + n * w, rr = base - n * w;
    final sl = sh + n * (w * .78), sr = sh - n * (w * .78);
    final glowK = (.55 + .45 * pulse.clamp(0.0, 1.2)).clamp(0.0, 1.3);
    Color mix(Color a, Color b, double t) =>
        Color.lerp(a, b, t.clamp(0.0, 1.0))!;
    final deep = mix(
      const Color(0xFF3F88D6),
      const Color(0xFF58B4F0),
      pulse * .5,
    );
    final top = mix(
      const Color(0xFFBFF0FF),
      const Color(0xFFFFFFFF),
      pulse * .8,
    );
    final lg = ui.Gradient.linear(
      root,
      tip,
      [
        deep.withValues(alpha: .90 * vis),
        mix(
          const Color(0xFF7FD6FF),
          const Color(0xFFB8F0FF),
          pulse * .5,
        ).withValues(alpha: .90 * vis),
        top.withValues(alpha: .95 * vis),
      ],
      const [0, .6, 1],
    );
    final left = Path()
      ..moveTo(base.dx, base.dy)
      ..lineTo(rl.dx, rl.dy)
      ..lineTo(sl.dx, sl.dy)
      ..lineTo(tip.dx, tip.dy)
      ..close();
    final right = Path()
      ..moveTo(base.dx, base.dy)
      ..lineTo(rr.dx, rr.dy)
      ..lineTo(sr.dx, sr.dy)
      ..lineTo(tip.dx, tip.dy)
      ..close();
    canvas.drawPath(left, Paint()..shader = lg);
    canvas.drawPath(right, Paint()..shader = lg);
    canvas.drawPath(
      left,
      Paint()..color = Colors.white.withValues(alpha: .20 * vis),
    ); // lit facet
    canvas.drawPath(
      right,
      Paint()..color = const Color(0xFF1B4F9A).withValues(alpha: .26 * vis),
    ); // shaded facet
    // inner light core that breathes with the pulse
    canvas.drawLine(
      Offset.lerp(root, tip, .18)!,
      Offset.lerp(root, tip, .90)!,
      Paint()
        ..strokeWidth = math.max(1.0, w * .34)
        ..strokeCap = StrokeCap.round
        ..color = Colors.white.withValues(
          alpha: (.18 + .5 * glowK * .6).clamp(0.0, .85) * vis,
        ),
    );
    canvas.drawPath(
      Path()
        ..moveTo(rl.dx, rl.dy)
        ..lineTo(sl.dx, sl.dy)
        ..lineTo(tip.dx, tip.dy)
        ..lineTo(sr.dx, sr.dy)
        ..lineTo(rr.dx, rr.dy),
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = 0.8
        ..strokeJoin = StrokeJoin.round
        ..color = const Color(0xFFE8FAFF).withValues(alpha: .55 * vis),
    );
    // a twinkle at the tip when the pulse peaks
    final tw = ((pulse - .85) / .5).clamp(0.0, 1.0) * vis;
    if (tw > 0.02) {
      final r = 1.5 + math.min(len * .05, 5.0) * tw;
      final p = Paint()
        ..blendMode = BlendMode.plus
        ..strokeWidth = 1.1
        ..strokeCap = StrokeCap.round
        ..color = Colors.white.withValues(alpha: .8 * tw);
      canvas.drawLine(tip - Offset(r, 0), tip + Offset(r, 0), p);
      canvas.drawLine(tip - Offset(0, r), tip + Offset(0, r), p);
    }
  }
}
