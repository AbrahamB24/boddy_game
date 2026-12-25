// Dev entry: 10 waving flags + 10 fountains, LIVE, next to a real building.
//   flutter run -d chrome -t lib/flag_fountain_preview.dart
// Pick a building, a flag and a fountain; drag flag and fountain with the mouse
// to where they should stand. The painters here are the ones the game will use.
import 'dart:math' as math;


import 'package:flutter/material.dart';
import 'package:flutter/scheduler.dart' show Ticker;

import 'building_review.dart' show ArtView;
import 'features/settlement/data/building_art.dart';

void main() => runApp(
  MaterialApp(
    debugShowCheckedModeBanner: false,
    theme: ThemeData.dark(useMaterial3: true),
    home: const _Scene(),
  ),
);

// ── palette ────────────────────────────────────────────────────────────────
const _pole = Color(0xFF6B4A2B), _poleHi = Color(0xFF8A6238);
const _red = Color(0xFFB8332B), _gold = Color(0xFFE4B43C), _blue = Color(0xFF2F5FA8);
const _cream = Color(0xFFEFE3C2), _green = Color(0xFF3F8A4A), _dark = Color(0xFF2A2018);
const _stone = Color(0xFF9A9A94), _stoneD = Color(0xFF74746F), _stoneL = Color(0xFFBDBDB5);
const _water = Color(0xFF58A8E0), _waterD = Color(0xFF3A82C0), _waterL = Color(0xFFCFEEFF);

class Px {
  final Canvas c;
  final double s;
  final Paint _p = Paint()..isAntiAlias = false;
  Px(this.c, this.s);
  void r(num x, num y, num w, num h, Color col) {
    _p.color = col;
    c.drawRect(
      Rect.fromLTWH(x.roundToDouble() * s, y.roundToDouble() * s, w * s, h * s),
      _p,
    );
  }
}

// ── flags ──────────────────────────────────────────────────────────────────
typedef _FlagFn = void Function(Px g, double t, bool guild, double wind);

void _emblem(Px g, bool guild, double cx, double cy, double s, Color col) {
  if (guild) {
    g.r(cx - s, cy - s, 2 * s, 2 * s, _dark);
    g.r(cx - s + 1, cy - s + 1, 2 * s - 2, 2 * s - 2, col);
    g.r(cx - 1, cy - s + 3, 2, s, _dark);
    g.r(cx - s + 3, cy - 1, 2 * s - 6, 2, _dark);
  } else {
    g.r(cx - s + 1, cy - s, 2 * s - 2, 2 * s, _dark);
    g.r(cx - s + 2, cy - s + 1, 2 * s - 4, 2 * s - 2, const Color(0xFFE8C39A));
    g.r(cx - s + 2, cy - s + 1, 2 * s - 4, 3, const Color(0xFF5A3B20));
    g.r(cx - 2, cy, 1, 1, _dark);
    g.r(cx + 1, cy, 1, 1, _dark);
  }
}

void _poleAt(Px g, double x, double y0, double y1) {
  g.r(x, y0, 2, y1 - y0, _pole);
  g.r(x, y0, 1, y1 - y0, _poleHi);
  g.r(x - 1, y0 - 2, 4, 3, _gold);
}

/// Cloth as columns following a travelling wave; amplitude grows away from the
/// pole, the pole itself never moves.
void _cloth(
  Px g,
  double t,
  double wind,
  double x0,
  double y0,
  int w,
  double h, {
  double amp = 5,
  double sp = 2.4,
  double k = 0.2,
  Color c1 = _red,
  double Function(double f, double h)? shape,
}) {
  final a = amp * wind;
  for (var i = 0; i < w; i++) {
    final f = i / w;
    final off = math.sin(t * sp - i * k) * a * f;
    final hh = shape == null ? h : shape(f, h);
    final top = shape == null ? 0 : (h - hh) / 2;
    g.r(x0 + i, y0 + top + off, 1, hh, c1);
    final sh = math.cos(t * sp - i * k);
    if (sh > 0.5) {
      g.r(x0 + i, y0 + top + off, 1, math.max(1, (hh / 8).floor()), const Color(0x40FFFFFF));
    }
    if (sh < -0.5) {
      g.r(x0 + i, y0 + top + off + hh - 2, 1, 2, const Color(0x40000000));
    }
  }
}

double _bob(double t, double wind, double sp, double ph, double amp) =>
    math.sin(t * sp - ph) * amp * wind;

final List<(String, _FlagFn)> kFlags = [
  ('Klassisch', (g, t, gu, w) {
    _poleAt(g, 18, 14, 84);
    _cloth(g, t, w, 20, 18, 52, 28);
    _emblem(g, gu, 46, 32 + _bob(t, w, 2.4, 9, 2.5), 7, _gold);
  }),
  ('Schwalbenschwanz', (g, t, gu, w) {
    _poleAt(g, 18, 14, 84);
    _cloth(g, t, w, 20, 18, 56, 30, c1: _blue,
        shape: (f, h) => h - (f > 0.85 ? (f - 0.85) * h * 3.3 : 0));
    _emblem(g, gu, 42, 33 + _bob(t, w, 2.4, 8, 2.5), 7, _gold);
  }),
  ('Wimpel', (g, t, gu, w) {
    _poleAt(g, 18, 14, 84);
    _cloth(g, t, w, 20, 18, 58, 26, c1: _green, amp: 6,
        shape: (f, h) => math.max(2, h * (1 - f)));
    _emblem(g, gu, 32, 31 + _bob(t, w, 2.4, 6, 2), 6, _cream);
  }),
  ('Langer Doppelstreifen', (g, t, gu, w) {
    _poleAt(g, 18, 14, 84);
    _cloth(g, t, w, 20, 18, 70, 10, amp: 7, sp: 2.8, k: 0.16);
    _cloth(g, t + 0.7, w, 20, 30, 64, 10, c1: _gold, amp: 7, sp: 2.8, k: 0.16);
    _emblem(g, gu, 34, 28 + _bob(t, w, 2.8, 5, 3), 7, _cream);
  }),
  ('Hängendes Banner', (g, t, gu, w) {
    g.r(14, 16, 68, 3, _pole);
    g.r(46, 16, 4, 68, _pole);
    final sw = math.sin(t * 2) * 3 * w;
    for (var j = 0; j < 42; j++) {
      final f = j / 42;
      g.r(32 + sw * f, 20 + j, 32, 1, j % 14 < 7 ? _red : const Color(0xFF8C241F));
    }
    _emblem(g, gu, 48 + sw * .5, 34, 9, _gold);
    for (var j = 0; j < 4; j++) {
      g.r(32 + sw + j * 10, 62 + math.sin(t * 3 + j) * 1.5, 3, 5, _gold);
    }
  }),
  ('Gezackt', (g, t, gu, w) {
    _poleAt(g, 18, 14, 84);
    _cloth(g, t, w, 20, 18, 52, 30,
        shape: (f, h) => h - ((((f * 52) / 5).floor() % 2 == 1) && f > .8 ? 5 : 0));
    _emblem(g, gu, 42, 33 + _bob(t, w, 2.4, 9, 2.5), 7, _gold);
  }),
  ('Rundbogen-Banner', (g, t, gu, w) {
    g.r(14, 16, 68, 3, _pole);
    final sw = math.sin(t * 2.2) * 3 * w;
    for (var j = 0; j < 50; j++) {
      final f = j / 50;
      final ww = j < 36 ? 30.0 : 30 * (1 - (j - 36) / 14);
      g.r(48 - ww / 2 + sw * f, 20 + j, ww, 1, j < 4 ? _dark : _blue);
    }
    _emblem(g, gu, 48 + sw * .5, 36, 9, _gold);
  }),
  ('Doppelwimpel', (g, t, gu, w) {
    _poleAt(g, 18, 12, 84);
    _cloth(g, t, w, 20, 16, 52, 18, shape: (f, h) => math.max(2, h * (1 - f)));
    _cloth(g, t + 0.8, w, 20, 38, 42, 16, c1: _gold,
        shape: (f, h) => math.max(2, h * (1 - f)));
    _emblem(g, gu, 30, 25 + _bob(t, w, 2.4, 3, 2), 5, _cream);
  }),
  ('Mit Quasten', (g, t, gu, w) {
    _poleAt(g, 18, 14, 84);
    _cloth(g, t, w, 20, 18, 52, 30, c1: _blue);
    for (var i = 0; i < 4; i++) {
      g.r(72, 22 + i * 7 + math.sin(t * 2.4 - 10.4) * 5 * w, 4, 3, _gold);
    }
    _emblem(g, gu, 44, 33 + _bob(t, w, 2.4, 10, 2.5), 7, _gold);
  }),
  ('Wappenschild-Flagge', (g, t, gu, w) {
    _poleAt(g, 18, 14, 84);
    _cloth(g, t, w, 20, 16, 54, 40, c1: _cream, amp: 4, sp: 2.0, k: .18);
    _emblem(g, gu, 46, 36 + _bob(t, w, 2.0, 8, 2), 11, _red);
  }),
];

// ── fountains (particles with gravity, splash rings) ───────────────────────
class _Emit {
  final double x, y, ang, spread, v, rate, land;
  const _Emit(this.x, this.y, this.ang, this.spread, this.v, this.rate, this.land);
}

class _Fountain {
  final String name;
  final void Function(Px g) draw;
  final List<_Emit> emit;
  const _Fountain(this.name, this.draw, this.emit);
}

void _basin(Px g, double cx, double y, double rw, double rh, [Color col = _waterD]) {
  g.r(cx - rw, y, 2 * rw, rh, _stoneD);
  g.r(cx - rw + 2, y - 2, 2 * rw - 4, 3, _stoneL);
  g.r(cx - rw + 4, y - 1, 2 * rw - 8, 3, col);
}

void _pillar(Px g, double cx, double y0, double y1, double w) {
  g.r(cx - w / 2, y0, w, y1 - y0, _stone);
  g.r(cx - w / 2, y0, 1, y1 - y0, _stoneL);
  g.r(cx + w / 2 - 1, y0, 1, y1 - y0, _stoneD);
}

final List<_Fountain> kFountains = [
  _Fountain('Einfach', (g) {
    _basin(g, 48, 76, 34, 12);
    _pillar(g, 48, 66, 76, 6);
  }, const [_Emit(48, 66, 0, .18, 55, 12, 76)]),
  _Fountain('Zwei Schalen', (g) {
    _basin(g, 48, 80, 36, 10);
    _pillar(g, 48, 56, 80, 6);
    _basin(g, 48, 58, 16, 5, _water);
  }, const [
    _Emit(48, 44, 0, .15, 50, 10, 57),
    _Emit(33, 58, -1.2, .3, 12, 5, 79),
    _Emit(63, 58, 1.2, .3, 12, 5, 79),
  ]),
  _Fountain('Drei Bögen', (g) {
    _basin(g, 48, 78, 38, 12);
    _pillar(g, 48, 64, 78, 8);
    g.r(36, 70, 6, 8, _stone);
    g.r(54, 70, 6, 8, _stone);
  }, const [
    _Emit(48, 62, 0, .12, 60, 10, 78),
    _Emit(36, 70, -.7, .15, 40, 6, 78),
    _Emit(60, 70, .7, .15, 40, 6, 78),
  ]),
  _Fountain('Vier Speier', (g) {
    _basin(g, 48, 78, 36, 12);
    _pillar(g, 48, 60, 78, 10);
    g.r(41, 64, 4, 4, _stoneD);
    g.r(55, 64, 4, 4, _stoneD);
  }, const [
    _Emit(41, 66, -1.1, .2, 32, 6, 78),
    _Emit(57, 66, 1.1, .2, 32, 6, 78),
    _Emit(46, 62, -.5, .2, 40, 5, 78),
    _Emit(52, 62, .5, .2, 40, 5, 78),
  ]),
  _Fountain('Mit Fisch', (g) {
    _basin(g, 48, 78, 34, 12);
    _pillar(g, 48, 62, 78, 6);
    g.r(43, 58, 10, 6, _gold);
    g.r(52, 56, 4, 3, _gold);
    g.r(41, 60, 3, 3, _gold);
    g.r(50, 59, 1, 1, _dark);
  }, const [_Emit(54, 55, .3, .2, 42, 9, 78)]),
  _Fountain('Glocke', (g) {
    _basin(g, 48, 80, 36, 10);
    _pillar(g, 48, 58, 80, 5);
    g.r(30, 52, 36, 5, _stoneL);
    g.r(34, 48, 28, 5, _stone);
  }, const [
    _Emit(31, 57, -.35, .1, 8, 10, 79),
    _Emit(65, 57, .35, .1, 8, 10, 79),
    _Emit(40, 57, -.15, .1, 6, 6, 79),
    _Emit(56, 57, .15, .1, 6, 6, 79),
    _Emit(48, 46, 0, .1, 25, 5, 52),
  ]),
  _Fountain('Löwenkopf', (g) {
    g.r(20, 30, 56, 50, _stone);
    g.r(20, 30, 56, 3, _stoneL);
    g.r(38, 40, 20, 16, _gold);
    g.r(42, 52, 12, 4, _dark);
    _basin(g, 48, 82, 34, 10);
  }, const [_Emit(48, 54, 0, .1, 10, 12, 81)]),
  _Fountain('Düsenkranz', (g) {
    _basin(g, 48, 78, 38, 12);
    g.r(40, 70, 16, 6, _stone);
  }, [
    for (final a in [-1.2, -.6, 0.0, .6, 1.2])
      _Emit(48 + math.sin(a) * 5, 68, a, .1, 38, 4, 78),
  ]),
  _Fountain('Rinne', (g) {
    g.r(16, 26, 64, 6, _stone);
    g.r(16, 32, 64, 2, _stoneD);
    _basin(g, 48, 82, 34, 10);
    for (var i = 0; i < 4; i++) {
      g.r(24 + i * 16, 32, 6, 4, _stoneD);
    }
  }, [
    for (final x in [24, 40, 56, 72]) _Emit(x + 3, 36, 0, .05, 4, 6, 81),
  ]),
  _Fountain('Kaskade', (g) {
    g.r(56, 32, 26, 12, _stone);
    g.r(36, 50, 30, 12, _stone);
    g.r(16, 68, 34, 12, _stone);
    g.r(56, 32, 26, 2, _stoneL);
    g.r(36, 50, 30, 2, _stoneL);
    g.r(16, 68, 34, 2, _stoneL);
    _basin(g, 40, 86, 34, 8);
  }, const [
    _Emit(56, 34, -1.4, .2, 10, 8, 50),
    _Emit(38, 52, -1.4, .2, 10, 8, 68),
    _Emit(22, 70, -1.4, .2, 10, 8, 84),
  ]),
];

class _P {
  double x, y, vx, vy, land;
  bool small;
  _P(this.x, this.y, this.vx, this.vy, this.land, this.small);
}

class _Ring {
  double x, y, r = 0, life = 1;
  _Ring(this.x, this.y);
}

class _FountainSim {
  final parts = <_P>[];
  final rings = <_Ring>[];
  final rnd = math.Random(3);

  void step(_Fountain f, double dt) {
    // emit per emitter, proportional
    for (final e in f.emit) {
      var n = e.rate * dt * 60 / 2.6;
      while (n > 0) {
        if (n >= 1 || rnd.nextDouble() < n) {
          final a = e.ang + (rnd.nextDouble() - .5) * e.spread;
          final v = e.v * (.8 + rnd.nextDouble() * .4);
          parts.add(_P(e.x, e.y, math.sin(a) * v, -math.cos(a) * v * (.9 + rnd.nextDouble() * .2), e.land, false));
        }
        n -= 1;
      }
    }
    for (var i = parts.length - 1; i >= 0; i--) {
      final p = parts[i];
      p.vy += 70 * dt;
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      if (p.y >= p.land && p.vy > 0) {
        rings.add(_Ring(p.x, p.land));
        if (rnd.nextDouble() < .5) {
          parts.add(_P(p.x, p.land, (rnd.nextDouble() - .5) * 14, -14 * rnd.nextDouble(), p.land + 1, true));
        }
        parts.removeAt(i);
      }
    }
    for (var i = rings.length - 1; i >= 0; i--) {
      final r = rings[i];
      r.r += dt * 14;
      r.life -= dt * 1.6;
      if (r.life <= 0) rings.removeAt(i);
    }
    if (parts.length > 700) parts.removeRange(0, 150);
  }

  void paint(Px g) {
    for (final p in parts) {
      final z = p.small ? 1 : 2;
      g.r(p.x, p.y, z, z + (p.vy < -20 && !p.small ? 1 : 0), p.vy < 0 ? _waterL : _water);
      if (!p.small) g.r(p.x, p.y + z, 1, 1, _waterD);
    }
    for (final r in rings) {
      final col = Color.fromRGBO(220, 245, 255, (r.life * .8).clamp(0, 1));
      for (var a = 0; a < 14; a++) {
        final an = a / 14 * math.pi * 2;
        g.r(r.x + math.cos(an) * r.r, r.y + math.sin(an) * r.r * .35, 1, 1, col);
      }
    }
  }
}

// ── painters ───────────────────────────────────────────────────────────────
class _FlagPainter extends CustomPainter {
  final ValueNotifier<double> clock;
  final int index;
  final bool guild;
  final double wind;
  final bool base;
  _FlagPainter(this.clock, this.index, this.guild, this.wind, {this.base = false}) : super(repaint: clock);
  @override
  void paint(Canvas c, Size s) {
    final g = Px(c, s.width / 96);
    if (base) {
      // a small stone plinth the pole stands on, for the bare field
      g.r(10, 84, 18, 6, _stoneL);
      g.r(10, 88, 18, 4, _stoneD);
    }
    kFlags[index].$2(g, clock.value, guild, wind);
  }
  @override
  bool shouldRepaint(_FlagPainter o) => o.index != index || o.guild != guild || o.wind != wind;
}

class _FountainPainter extends CustomPainter {
  final ValueNotifier<double> clock;
  final int index;
  final _FountainSim sim;
  double _last = 0;
  _FountainPainter(this.clock, this.index, this.sim) : super(repaint: clock);
  @override
  void paint(Canvas c, Size s) {
    final dt = (clock.value - _last).clamp(0.0, 0.05);
    _last = clock.value;
    final g = Px(c, s.width / 96);
    final f = kFountains[index];
    f.draw(g);
    sim.step(f, dt);
    sim.paint(g);
  }

  @override
  bool shouldRepaint(_FountainPainter o) => true;
}

// ── the scene ──────────────────────────────────────────────────────────────
class _Scene extends StatefulWidget {
  const _Scene();
  @override
  State<_Scene> createState() => _SceneState();
}

class _SceneState extends State<_Scene> with SingleTickerProviderStateMixin {
  late final Ticker _tk;
  final _clock = ValueNotifier<double>(0);
  int _flag = 0, _fount = 0;
  bool _guild = true, _calm = false;
  final bool _night = false;
  String _building = 'guild_hall';
  Offset _flagPos = const Offset(0.62, 0.05);
  Offset _fountPos = const Offset(0.05, 0.52);
  double _size = 150;
  var _sim = _FountainSim();
  bool _field = true;
  final _sims = [for (var i = 0; i < 10; i++) _FountainSim()];
  final _ids = (kBundledBuildingArt.where((e) => !RegExp(r'_r\d$').hasMatch(e)).toList()..sort());

  @override
  void initState() {
    super.initState();
    _tk = createTicker((d) => _clock.value = d.inMicroseconds / 1e6)..start();
  }

  @override
  void dispose() {
    _tk.dispose();
    super.dispose();
  }

  Widget _chips(String label, int n, int sel, ValueChanged<int> on) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 2),
    child: Row(
      children: [
        SizedBox(width: 70, child: Text(label)),
        Expanded(
          child: Wrap(
            spacing: 4,
            children: [
              for (var i = 0; i < n; i++)
                ChoiceChip(
                  label: Text('${i + 1}'),
                  selected: sel == i,
                  visualDensity: VisualDensity.compact,
                  onSelected: (_) => on(i),
                ),
            ],
          ),
        ),
      ],
    ),
  );

  /// The empty field: every flag and every fountain at once, on the game's own grass.
  Widget _fieldView() {
    Widget cell(int n, Widget art) => SizedBox(
      width: _size,
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          SizedBox(width: _size, height: _size, child: art),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
            color: const Color(0xAA000000),
            child: Text('$n', style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
          ),
        ],
      ),
    );
    return Container(
      decoration: const BoxDecoration(
        image: DecorationImage(
          image: AssetImage('assets/images/terrain/grass_tile.webp'),
          repeat: ImageRepeat.repeat,
          filterQuality: FilterQuality.none,
        ),
      ),
      child: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Wrap(spacing: 8, runSpacing: 8, children: [
              for (var i = 0; i < kFlags.length; i++)
                cell(i + 1, CustomPaint(painter: _FlagPainter(_clock, i, _guild, _calm ? .45 : 1, base: true))),
            ]),
            const SizedBox(height: 28),
            Wrap(spacing: 8, runSpacing: 8, children: [
              for (var i = 0; i < kFountains.length; i++)
                cell(i + 1, CustomPaint(painter: _FountainPainter(_clock, i, _sims[i]))),
            ]),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final nm = kFlags[_flag].$1, fn = kFountains[_fount].name;
    return Scaffold(
      backgroundColor: const Color(0xFF6E9A5C),
      body: Row(
        children: [
          Expanded(
            child: _field ? _fieldView() : LayoutBuilder(
              builder: (context, c) {
                Offset at(Offset f) => Offset(f.dx * c.maxWidth, f.dy * c.maxHeight);
                Widget movable(Offset pos, ValueChanged<Offset> set, Widget child) => Positioned(
                  left: at(pos).dx,
                  top: at(pos).dy,
                  child: MouseRegion(
                    cursor: SystemMouseCursors.move,
                    child: GestureDetector(
                      onPanUpdate: (d) => set(Offset(
                        pos.dx + d.delta.dx / c.maxWidth,
                        pos.dy + d.delta.dy / c.maxHeight,
                      )),
                      child: child,
                    ),
                  ),
                );
                return Stack(
                  children: [
                    Positioned.fill(
                      child: ColorFiltered(
                        colorFilter: _night
                            ? const ColorFilter.mode(Color(0xFF4A5C9C), BlendMode.modulate)
                            : const ColorFilter.mode(Colors.transparent, BlendMode.dst),
                        child: Padding(
                          padding: const EdgeInsets.all(30),
                          child: ArtView(id: _building, night: false, animated: true, pins: const []),
                        ),
                      ),
                    ),
                    movable(_fountPos, (o) => setState(() => _fountPos = o),
                      SizedBox(
                        width: _size,
                        height: _size,
                        child: CustomPaint(painter: _FountainPainter(_clock, _fount, _sim)),
                      ),
                    ),
                    movable(_flagPos, (o) => setState(() => _flagPos = o),
                      SizedBox(
                        width: _size,
                        height: _size,
                        child: CustomPaint(
                          painter: _FlagPainter(_clock, _flag, _guild, _calm ? .45 : 1),
                        ),
                      ),
                    ),
                  ],
                );
              },
            ),
          ),
          Container(
            width: 330,
            color: const Color(0xEE23262B),
            padding: const EdgeInsets.all(12),
            child: SingleChildScrollView(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('Flagge $nm · Brunnen $fn', style: const TextStyle(fontWeight: FontWeight.bold)),
                  const SizedBox(height: 6),
                  DropdownButton<String>(
                    value: _building,
                    isExpanded: true,
                    items: [for (final id in _ids) DropdownMenuItem(value: id, child: Text(id))],
                    onChanged: (v) => setState(() => _building = v!),
                  ),
                  _chips('Flagge', kFlags.length, _flag, (i) => setState(() => _flag = i)),
                  _chips('Brunnen', kFountains.length, _fount, (i) => setState(() {
                    _fount = i;
                    _sim = _FountainSim();
                  })),
                  SwitchListTile(
                    dense: true,
                    title: const Text('Leeres Feld (alles auf einmal)'),
                    value: _field,
                    onChanged: (v) => setState(() => _field = v),
                  ),
                  SwitchListTile(
                    dense: true,
                    title: const Text('Gildenfahne (aus = Avatar)'),
                    value: _guild,
                    onChanged: (v) => setState(() => _guild = v),
                  ),
                  SwitchListTile(
                    dense: true,
                    title: const Text('Schwacher Wind'),
                    value: _calm,
                    onChanged: (v) => setState(() => _calm = v),
                  ),
                  Row(children: [
                    const Text('Grösse'),
                    Expanded(
                      child: Slider(
                        min: 100,
                        max: 360,
                        value: _size,
                        onChanged: (v) => setState(() => _size = v),
                      ),
                    ),
                  ]),
                  const Text(
                    'Flagge und Brunnen mit der Maus verschieben, bis sie am richtigen Ort stehen.',
                    style: TextStyle(color: Colors.white60, fontSize: 12),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
