import 'dart:convert' show jsonDecode;
import 'dart:math' as math;
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart' show rootBundle;

/// Live lamp light for the lantern golem line (tool/blender/lantern.py --nolight).
///
/// The sprite is baked WITH A DARK WINDOW. This layer lights it like a real lamp:
/// the window fills with warm light that breathes (slow pulse) and flickers
/// (a few incommensurate fast sines plus an occasional dip), a soft halo spills
/// onto the frame and the roof, and a few sparks rise out of the window
/// (docs/monster_standard.md: the fantastic element is live, never baked).
///
/// File format (lamp.json), source pixels of the frame cell:
/// {"views": {"front": {"calm": [[x0,y0,x1,y1,x2,y2,x3,y3,cx,cy,r], ...]}}}
/// x0..y3 = window corners clockwise from top left, cx/cy = light centre, r = reach.
class LampData {
  /// clip name -> frames -> 11 numbers.
  final Map<String, List<List<double>>> clips;
  const LampData(this.clips);
}

/// Per-stage look.
class LampStyle {
  /// Overall brightness of the light (stage 3 burns brightest).
  final double glow;

  /// Rising sparks (0 = none).
  final double sparks;

  /// Window is a diamond (stage 3) instead of the full rectangle.
  final bool diamond;
  const LampStyle({this.glow = .85, this.sparks = .5, this.diamond = false});
}

final Map<String, Future<LampData>> _lampCache = {};

/// Loads the anchors of one view ('front' | 'back') once per asset.
Future<LampData> loadLamp(String asset, String view) {
  return _lampCache.putIfAbsent('$asset#$view', () async {
    final j =
        jsonDecode(await rootBundle.loadString(asset)) as Map<String, dynamic>;
    final v =
        (j['views'] as Map<String, dynamic>)[view] as Map<String, dynamic>?;
    return LampData({
      if (v != null)
        for (final e in v.entries)
          e.key: [
            for (final f in e.value as List)
              [for (final n in f as List) (n as num).toDouble()],
          ],
    });
  });
}

class _Spark {
  double x, y, vy, r, age, life, ph;
  _Spark(this.x, this.y, this.vy, this.r, this.life, this.ph) : age = 0;
}

class LampSim {
  final LampStyle style;
  double _t = 0;
  double boost = 0; // eased 0..1 toward [boostTarget]
  double boostTarget = 0;
  final math.Random _rnd = math.Random(7);
  final List<_Spark> _sparks = [];
  double _dip = 0; // remaining flicker dip 0..1
  double _nextDip = 1.5;
  double _spawn = 0;
  LampSim({this.style = const LampStyle()});

  /// The lantern burns CONSTANTLY and STRONG (user 2026-12-15: too weak, pulsed too fast and too hard): 1.0 = the steady
  /// light, a very slow breath (~6 s, +-8 %) and a faint slow flicker (+-2 %, under 1 Hz). No dips.
  double get level {
    final breath = math.sin(_t * 2 * math.pi / 6.0);
    final fl = .6 * math.sin(_t * 3.1) + .4 * math.sin(_t * 4.9 + 1.3);
    return 1.0 + .08 * breath + .02 * fl + boost * .04 - .02 * _dip;
  }

  void step(double dt, Offset? centre, double reach) {
    dt = dt.clamp(0.0, 0.05);
    _t += dt;
    boost += (boostTarget - boost) * math.min(1.0, dt * 6);
    _dip = math.max(0, _dip - dt * 5);
    _nextDip -= dt;
    if (_nextDip <= 0) {
      _dip = .4 + _rnd.nextDouble() * .4;
      _nextDip = 2.5 + _rnd.nextDouble() * 4.0;
    }
    if (centre != null && style.sparks > 0) {
      _spawn += dt * 5 * style.sparks * (1 + boost);
      while (_spawn >= 1) {
        _spawn -= 1;
        _sparks.add(
          _Spark(
            (_rnd.nextDouble() - .5) * reach * .5,
            (_rnd.nextDouble() - .4) * reach * .3,
            reach * (.25 + _rnd.nextDouble() * .3),
            .7 + _rnd.nextDouble() * 1.1,
            1.2 + _rnd.nextDouble() * 1.4,
            _rnd.nextDouble() * 6.28,
          ),
        );
      }
    }
    for (final s in _sparks) {
      s.age += dt;
      s.y -= s.vy * dt;
      s.x += math.sin(_t * 3 + s.ph) * reach * .05 * dt;
    }
    _sparks.removeWhere((s) => s.age >= s.life);
  }

  /// [row] = 11 numbers per lit face (see [LampData]; 1 or 2 faces); [cell] is where the frame was drawn.
  /// The body is baked WITH a glowing window: this only breathes and flickers it (brighter = amber light on top,
  /// dimmer = a dark amber veil) and spills a soft halo over the whole box.
  void paint(Canvas canvas, Rect cell, Size frame, List<double> row) {
    if (row.length < 11) return;
    final sc = cell.width / frame.width;
    final lv = level * style.glow;
    final faces = row.length ~/ 11;
    Offset c = Offset.zero;
    for (var f = 0; f < faces && f < 3; f++) {
      final o = f * 11;
      Offset pt(int i) =>
          Offset(cell.left + row[o + i] * sc, cell.top + row[o + i + 1] * sc);
      final corners = [pt(0), pt(2), pt(4), pt(6)];
      final fc = pt(8);
      final fr = row[o + 10] * sc;
      if (f == 0) {
        c = fc;
      }
      final win = Path();
      if (style.diamond && f == 0) {
        win.addPolygon([
          Offset.lerp(corners[0], corners[1], .5)!,
          Offset.lerp(corners[1], corners[2], .5)!,
          Offset.lerp(corners[2], corners[3], .5)!,
          Offset.lerp(corners[3], corners[0], .5)!,
        ], true);
      } else {
        win.addPolygon(corners, true);
      }
      canvas.save();
      canvas.clipPath(win);
      // the steady light of the lamp: amber over the baked window with a hot core (additive), brighter = stronger glow
      final a = (.34 * lv).clamp(0.0, .6);
      canvas.drawRect(
        cell,
        Paint()
          ..shader = ui.Gradient.radial(
            fc,
            fr * .95,
            [
              const Color(0xFFFFF0B0).withValues(alpha: a),
              const Color(0xFFFFB030).withValues(alpha: a * .72),
            ],
            [0, 1],
          )
          ..blendMode = BlendMode.plus,
      );
      canvas.restore();
    }

    // 3) sparks drifting up out of the window
    final p = Paint()..blendMode = BlendMode.plus;
    for (final s in _sparks) {
      final u = s.age / s.life;
      final a =
          (1 - u) *
          (u < .1 ? u / .1 : 1.0) *
          (.6 + .4 * math.sin(_t * 14 + s.ph)) *
          lv;
      p.color = const Color(0xFFFFD27A).withValues(alpha: a.clamp(0.0, 1.0));
      canvas.drawCircle(
        c.translate(s.x * sc, s.y * sc),
        s.r * sc * (1 - .5 * u),
        p,
      );
    }
  }
}
