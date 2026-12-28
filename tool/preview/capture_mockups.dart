import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter/scheduler.dart' show Ticker;
import 'package:boddygame/core/theme/app_theme.dart';
import 'package:boddygame/core/theme/ui_theme.dart';
import 'package:boddygame/core/theme/voxel_kit.dart' show VoxelBar;
import 'package:boddygame/core/ui/feel.dart';
import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/creatures/widgets/battle_scene.dart';
import 'package:boddygame/features/creatures/widgets/creature_family.dart';

/// Mock-ups for the catch screen, 10 layouts on the real art.
/// ?v=1..10 picks one (playable); &freeze=1 holds a still for screenshots.
Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await Feel.load();
  final q = Uri.base.queryParameters;
  runApp(
    MaterialApp(
      debugShowCheckedModeBanner: false,
      theme: buildParchmentTheme(),
      home: Scaffold(
        backgroundColor: Colors.black,
        body: Mock(
          v: int.tryParse(q['v'] ?? '1') ?? 1,
          freeze: q['freeze'] == '1',
        ),
      ),
    ),
  );
}

const _ink = Color(0xFF2A1A14);
const _cream = Color(0xFFF6E7C4);
const _wood = Color(0xFF7A4E2D);
const _woodHi = Color(0xFFA9703F);
const _woodLo = Color(0xFF4A2C1A);
const _gold = Color(0xFFF2C14E);
const _goldLo = Color(0xFFB8801F);
const _green = Color(0xFF7BD354);
const _red = Color(0xFFE2603F);
const _night = Color(0xCC1B120D);

TextStyle _t(double s, [Color c = _cream]) => Ui.title(size: s).copyWith(
  color: c,
  shadows: const [Shadow(color: _ink, offset: Offset(0, 2))],
);

class Mock extends StatefulWidget {
  const Mock({super.key, required this.v, required this.freeze});
  final int v;
  final bool freeze;
  @override
  State<Mock> createState() => _MockState();
}

class _MockState extends State<Mock> with SingleTickerProviderStateMixin {
  static const halfW = 0.13;
  double target = 0.60, targetDir = 1, bar = 0.56, vel = 0, held = 0;
  double skill = 0.42, time = 0.64;
  final rng = math.Random();
  Ticker? ticker;
  Duration? last;

  double get pct => 30 + skill * 60;
  bool get on => (target - bar).abs() <= halfW;
  Color get zone => on ? _green : _red;

  @override
  void initState() {
    super.initState();
    if (widget.freeze) return;
    ticker = createTicker((e) {
      final dt = math.min(0.1, (e - (last ?? e)).inMicroseconds / 1e6);
      last = e;
      target += targetDir * 0.22 * dt;
      if (target < 0.1 || target > 0.9 || rng.nextDouble() < dt * 0.6) {
        targetDir = -targetDir;
        target = target.clamp(0.1, 0.9);
      }
      if (held != 0) vel = (vel + held * dt * 6).clamp(-1.4, 1.4);
      vel *= math.pow(0.86, dt * 60).toDouble();
      bar = (bar + vel * dt).clamp(halfW, 1 - halfW);
      skill = (skill + (on ? dt / 8 : 0)).clamp(0.0, 1.0);
      time -= dt / 14;
      if (time <= 0) {
        time = 1;
        skill = 0;
      }
      setState(() {});
    })..start();
  }

  @override
  void dispose() {
    ticker?.dispose();
    super.dispose();
  }

  // ── shared pieces ──────────────────────────────────────────

  Widget hold(double dir, Widget child) => Listener(
    onPointerDown: (_) => held = dir,
    onPointerUp: (_) => held = 0,
    onPointerCancel: (_) => held = 0,
    child: child,
  );

  Widget chevron(double dir, double size, [Color c = _cream]) => CustomPaint(
    size: Size(size * 0.7, size),
    painter: _Chevron(dir, c),
  );

  /// A square timber arrow key.
  Widget key_(double dir, double s, {bool round = false, bool gold = false}) =>
      hold(
        dir,
        Container(
          width: s,
          height: s,
          alignment: Alignment.center,
          decoration: BoxDecoration(
            shape: round ? BoxShape.circle : BoxShape.rectangle,
            gradient: LinearGradient(
              begin: Alignment.topCenter,
              end: Alignment.bottomCenter,
              colors: gold ? [_gold, _goldLo] : [_woodHi, _woodLo],
            ),
            border: Border.all(color: _ink, width: 3),
            boxShadow: const [
              BoxShadow(color: Color(0x88000000), offset: Offset(0, 5)),
            ],
          ),
          child: chevron(dir, s * 0.46, gold ? _ink : _cream),
        ),
      );

  Widget plate({required Widget child, EdgeInsets? pad, Color? color}) =>
      Container(
        padding: pad ?? const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
        decoration: BoxDecoration(
          color: color ?? _night,
          border: Border.all(color: _woodHi, width: 2),
        ),
        child: child,
      );

  Widget name([double s = 15]) => Column(
    mainAxisSize: MainAxisSize.min,
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Text('Fire Tiger', style: _t(s)),
      Text('Rare · Lv 20', style: _t(s * 0.7, const Color(0xFF8EC7FF))),
    ],
  );

  Widget percent(double s) =>
      Text('${pct.round()}%', style: _t(s, pct >= 50 ? _green : _gold));

  Widget hBar(double value, double h, Color c) =>
      VoxelBar(value: value, height: h, block: h * 0.8, color: c);

  /// A vertical block meter, filled from the bottom.
  Widget vBar(double value, double w, Color c) => Container(
    width: w,
    padding: const EdgeInsets.all(3),
    decoration: BoxDecoration(
      color: _night,
      border: Border.all(color: _woodHi, width: 2),
    ),
    child: Column(
      children: [
        for (var i = 13; i >= 0; i--)
          Expanded(
            child: Container(
              margin: const EdgeInsets.symmetric(vertical: 1),
              color: i < (value * 14).round() ? c : const Color(0x33FFFFFF),
            ),
          ),
      ],
    ),
  );

  /// Scene + monster + a catch zone drawn by [zonePaint] in the monster's box.
  Widget stage(
    Size s, {
    double foot = 0.80,
    double figH = 170,
    double left = 0,
    double? width,
    Widget Function(double zx, double zw, double top, double h)? zoneW,
  }) {
    final w = width ?? s.width;
    final fy = s.height * foot;
    final figW = figH * 1.15;
    final zx = left + bar * w - halfW * w;
    final zw = halfW * 2 * w;
    return Stack(
      children: [
        if (zoneW != null) zoneW(zx, zw, fy - figH, figH),
        Positioned(
          left: left + target * w - figW / 2,
          top: fy - figH,
          width: figW,
          height: figH,
          child: Transform.scale(
            scaleX: targetDir > 0 ? -1 : 1,
            child: const CreatureFigure(
              imageUrl: 'creature-images/infernoclaw_1.png',
              element: CreatureElement.fire,
            ),
          ),
        ),
      ],
    );
  }

  Widget band(double zx, double zw, double top, double h) => Positioned(
    left: zx,
    top: top,
    width: zw,
    height: h,
    child: Container(
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: zone, width: 3),
        gradient: LinearGradient(
          begin: Alignment.topCenter,
          end: Alignment.bottomCenter,
          colors: [zone.withValues(alpha: .18), zone.withValues(alpha: .55)],
        ),
      ),
    ),
  );

  Widget painted(CustomPainter p, double x, double y, double w, double h) =>
      Positioned(
        left: x,
        top: y,
        width: w,
        height: h,
        child: CustomPaint(painter: p),
      );

  /// Minimap: monster marker and catch zone on a flat rail.
  Widget rail(double h) => SizedBox(
    height: h,
    child: CustomPaint(
      size: Size.infinite,
      painter: _Rail(bar, target, halfW, zone),
    ),
  );

  Widget _scene(Widget child) => Stack(
    children: [
      const Positioned.fill(child: BattleScene()),
      Positioned.fill(child: child),
    ],
  );

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, c) {
      final s = c.biggest;
      final list = [_v1, _v2, _v3, _v4, _v5, _v6, _v7, _v8, _v9, _v10];
      return _scene(Stack(children: list[(widget.v - 1).clamp(0, 9)](s)));
    },
  );

  Widget at({
    double? l,
    double? t,
    double? r,
    double? b,
    double? w,
    double? h,
    required Widget child,
  }) => Positioned(
    left: l,
    top: t,
    right: r,
    bottom: b,
    width: w,
    height: h,
    child: child,
  );

  Widget fill(Widget child) => Positioned.fill(child: child);

  // 1 · Daumenecken: round keys in the corners, meters on top.
  List<Widget> _v1(Size s) => [
    fill(stage(s, foot: .84, figH: 190, zoneW: band)),
    at(l: 14, t: 10, child: plate(child: name())),
    at(
      l: s.width / 2 - 170,
      w: 340,
      t: 8,
      child: Column(
        children: [percent(44), hBar(pct / 100, 20, _gold)],
      ),
    ),
    at(
      r: 14,
      t: 12,
      w: 150,
      child: plate(
        child: Column(
          children: [Text('ZEIT', style: _t(11)), hBar(time, 10, _green)],
        ),
      ),
    ),
    at(l: 22, b: 20, child: key_(-1, 96, round: true)),
    at(r: 22, b: 20, child: key_(1, 96, round: true)),
  ];

  // 2 · Holzschiene: zone rides a timber rail between the two keys.
  List<Widget> _v2(Size s) => [
    fill(
      stage(
        s,
        foot: .73,
        figH: 185,
        left: 110,
        width: s.width - 220,
        zoneW: (x, w, top, h) => painted(
          _Arrow(zone),
          x + w / 2 - 18,
          top - 30,
          36,
          28,
        ),
      ),
    ),
    at(l: 12, t: 10, child: plate(child: name())),
    at(
      r: 12,
      t: 10,
      child: plate(
        child: Row(
          children: [Text('Fangchance  ', style: _t(13)), percent(30)],
        ),
      ),
    ),
    at(l: 0, r: 0, t: 0, child: hBar(time, 8, _green)),
    at(
      l: 0,
      r: 0,
      b: 0,
      h: 100,
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 10),
        decoration: const BoxDecoration(
          color: _wood,
          border: Border(top: BorderSide(color: _ink, width: 4)),
        ),
        child: Row(
          children: [
            key_(-1, 76),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                children: [
                  Expanded(child: rail(46)),
                  const SizedBox(height: 6),
                  hBar(pct / 100, 14, _gold),
                ],
              ),
            ),
            const SizedBox(width: 12),
            key_(1, 76),
          ],
        ),
      ),
    ),
  ];

  // 3 · Rechte Hand: one-handed, keys side by side, thermometer left.
  List<Widget> _v3(Size s) => [
    fill(
      stage(
        s,
        foot: .86,
        figH: 190,
        left: 80,
        width: s.width - 290,
        zoneW: band,
      ),
    ),
    at(
      l: 14,
      t: 62,
      b: 14,
      w: 44,
      child: vBar(pct / 100, 44, _gold),
    ),
    at(l: 14, t: 12, child: percent(34)),
    at(r: 14, t: 10, child: plate(child: name())),
    at(
      r: 14,
      t: 70,
      w: 184,
      child: plate(
        child: Column(
          children: [Text('ZEIT', style: _t(11)), hBar(time, 12, _green)],
        ),
      ),
    ),
    at(
      r: 14,
      b: 22,
      child: Row(
        children: [key_(-1, 88), const SizedBox(width: 10), key_(1, 88)],
      ),
    ),
  ];

  // 4 · Bodenring: catch ring on the grass, percent in a round orb.
  List<Widget> _v4(Size s) => [
    fill(
      stage(
        s,
        foot: .80,
        figH: 185,
        zoneW: (x, w, top, h) =>
            painted(_Ring(zone), x, top + h - 36, w, 62),
      ),
    ),
    at(
      l: s.width / 2 - 62,
      t: 6,
      w: 124,
      h: 124,
      child: CustomPaint(
        painter: _Dial(pct / 100, time),
        child: Center(child: percent(34)),
      ),
    ),
    at(l: 14, t: 12, child: plate(child: name())),
    at(l: 18, b: 22, child: key_(-1, 92, round: true, gold: true)),
    at(r: 18, b: 22, child: key_(1, 92, round: true, gold: true)),
  ];

  // 5 · Lichtkegel: dusk, a beam of light is the catch zone.
  List<Widget> _v5(Size s) => [
    fill(
      CustomPaint(
        painter: _Beam(bar * s.width, halfW * s.width, s.height * .82, zone),
      ),
    ),
    fill(stage(s, foot: .80, figH: 180)),
    at(l: 14, t: 12, child: name(17)),
    at(r: 16, t: 4, child: percent(48)),
    at(r: 16, t: 66, w: 170, child: hBar(pct / 100, 14, _gold)),
    at(l: s.width / 2 - 150, w: 300, b: 14, child: hBar(time, 10, _cream)),
    at(
      l: 0,
      b: 40,
      w: 120,
      h: 130,
      child: hold(-1, Center(child: chevron(-1, 110))),
    ),
    at(
      r: 0,
      b: 40,
      w: 120,
      h: 130,
      child: hold(1, Center(child: chevron(1, 110))),
    ),
  ];

  // 6 · Netz: a rope net is the zone, wooden signposts are the keys.
  List<Widget> _v6(Size s) => [
    fill(stage(s, foot: .82, figH: 180)),
    fill(
      stage(
        s,
        foot: .82,
        figH: 180,
        zoneW: (x, w, top, h) =>
            painted(_Net(zone), x, top - 8, w, h + 16),
      ),
    ),
    at(
      l: s.width / 2 - 190,
      w: 380,
      t: 8,
      child: plate(
        child: Column(
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [Text('Fire Tiger · Rare', style: _t(15)), percent(30)],
            ),
            hBar(pct / 100, 16, _gold),
            const SizedBox(height: 4),
            hBar(time, 6, _green),
          ],
        ),
      ),
    ),
    for (final d in [-1.0, 1.0])
      at(
        l: d < 0 ? 6 : null,
        r: d > 0 ? 6 : null,
        b: 0,
        w: 124,
        h: 140,
        child: hold(
          d,
          CustomPaint(
            painter: _Sign(d),
            child: Align(
              alignment: const Alignment(0, -.55),
              child: chevron(d, 44),
            ),
          ),
        ),
      ),
  ];

  // 7 · Pergament-Konsole: everything in one bottom console.
  List<Widget> _v7(Size s) => [
    fill(stage(s, foot: .66, figH: 170, zoneW: band)),
    at(
      l: 70,
      r: 70,
      b: 8,
      h: 122,
      child: Container(
        padding: const EdgeInsets.all(10),
        decoration: BoxDecoration(
          color: const Color(0xFFEAD6A6),
          border: Border.all(color: _woodLo, width: 5),
          boxShadow: const [
            BoxShadow(color: Color(0x99000000), offset: Offset(0, 6)),
          ],
        ),
        child: Row(
          children: [
            key_(-1, 92, gold: true),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text(
                        'Fire Tiger · Rare',
                        style: Ui.title(size: 15).copyWith(color: _ink),
                      ),
                      Text(
                        '${pct.round()}%',
                        style: Ui.title(size: 30).copyWith(color: _woodLo),
                      ),
                    ],
                  ),
                  hBar(pct / 100, 16, _goldLo),
                  const SizedBox(height: 4),
                  Expanded(child: rail(30)),
                ],
              ),
            ),
            const SizedBox(width: 14),
            key_(1, 92, gold: true),
          ],
        ),
      ),
    ),
    at(l: 70, r: 70, t: 8, child: hBar(time, 14, _green)),
  ];

  // 8 · Säulen: chance left, time right, the scene almost free.
  List<Widget> _v8(Size s) => [
    fill(
      stage(
        s,
        foot: .88,
        figH: 210,
        left: 130,
        width: s.width - 260,
        zoneW: (x, w, top, h) =>
            painted(_Brackets(zone), x, top, w, h + 8),
      ),
    ),
    at(l: 10, t: 48, b: 118, w: 40, child: vBar(pct / 100, 40, _gold)),
    at(l: 10, t: 8, child: percent(30)),
    at(r: 10, t: 48, b: 118, w: 40, child: vBar(time, 40, _green)),
    at(r: 14, t: 14, child: Text('ZEIT', style: _t(15))),
    at(
      l: 0,
      r: 0,
      t: 8,
      child: Center(
        child: plate(child: Text('Fire Tiger · Rare', style: _t(14))),
      ),
    ),
    at(l: 10, b: 10, child: key_(-1, 98)),
    at(r: 10, b: 10, child: key_(1, 98)),
  ];

  // 9 · Duell: the chance as a tug of war between you and the wild.
  List<Widget> _v9(Size s) => [
    fill(stage(s, foot: .84, figH: 180, zoneW: band)),
    at(
      l: 10,
      r: 10,
      t: 8,
      child: plate(
        child: Column(
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text('DU  ${pct.round()}%', style: _t(22, _green)),
                Text('VS', style: _t(18, _gold)),
                Text(
                  '${100 - pct.round()}%  Fire Tiger',
                  style: _t(22, _red),
                ),
              ],
            ),
            const SizedBox(height: 4),
            SizedBox(
              height: 22,
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Expanded(
                    flex: pct.round(),
                    child: const ColoredBox(color: _green),
                  ),
                  Container(width: 8, color: _cream),
                  Expanded(
                    flex: 100 - pct.round(),
                    child: const ColoredBox(color: _red),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    ),
    at(l: s.width / 2 - 130, w: 260, b: 18, child: hBar(time, 14, _cream)),
    at(l: 16, b: 14, child: key_(-1, 90)),
    at(r: 16, b: 14, child: key_(1, 90)),
  ];

  // 10 · Daumenpille: one control in the middle, percent inside it.
  List<Widget> _v10(Size s) => [
    fill(
      stage(
        s,
        foot: .72,
        figH: 190,
        zoneW: (x, w, top, h) => painted(
          _Ring(zone),
          x,
          top + h - 34,
          w,
          58,
        ),
      ),
    ),
    at(l: 0, r: 0, t: 0, child: hBar(time, 10, _green)),
    at(l: 14, t: 18, child: name(17)),
    at(
      l: s.width / 2 - 230,
      w: 460,
      b: 10,
      h: 98,
      child: Container(
        decoration: BoxDecoration(
          color: _night,
          borderRadius: BorderRadius.circular(50),
          border: Border.all(color: _gold, width: 3),
        ),
        padding: const EdgeInsets.all(6),
        child: Row(
          children: [
            key_(-1, 80, round: true),
            Expanded(
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 14),
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [percent(36), hBar(pct / 100, 14, _gold)],
                ),
              ),
            ),
            key_(1, 80, round: true),
          ],
        ),
      ),
    ),
  ];
}

// ── painters ─────────────────────────────────────────────────

class _Chevron extends CustomPainter {
  const _Chevron(this.dir, this.color);
  final double dir;
  final Color color;
  @override
  void paint(Canvas canvas, Size s) {
    // Blocky voxel chevron: five rows of squares.
    final u = s.height / 5;
    for (var pass = 0; pass < 2; pass++) {
      final p = Paint()..color = pass == 0 ? _ink : color;
      final off = pass == 0 ? 3.0 : 0.0;
      for (var row = 0; row < 5; row++) {
        final k = 2 - (row - 2).abs();
        final x = dir > 0 ? k * u * .75 : s.width - k * u * .75 - u * 2;
        canvas.drawRect(Rect.fromLTWH(x, row * u + off, u * 2, u + .5), p);
      }
    }
  }

  @override
  bool shouldRepaint(_Chevron o) => false;
}

class _Arrow extends CustomPainter {
  const _Arrow(this.c);
  final Color c;
  @override
  void paint(Canvas canvas, Size s) {
    final p = Path()
      ..moveTo(0, 0)
      ..lineTo(s.width, 0)
      ..lineTo(s.width / 2, s.height)
      ..close();
    canvas.drawPath(p, Paint()..color = c);
    canvas.drawPath(
      p,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = 3
        ..color = _ink,
    );
  }

  @override
  bool shouldRepaint(_Arrow o) => o.c != c;
}

class _Rail extends CustomPainter {
  const _Rail(this.bar, this.target, this.halfW, this.c);
  final double bar, target, halfW;
  final Color c;
  @override
  void paint(Canvas canvas, Size s) {
    final r = Offset.zero & s;
    canvas.drawRect(r, Paint()..color = _ink);
    final z = Rect.fromLTWH(
      (bar - halfW) * s.width,
      3,
      halfW * 2 * s.width,
      s.height - 6,
    );
    canvas.drawRect(z, Paint()..color = c.withValues(alpha: .85));
    canvas.drawRect(
      z,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = 2
        ..color = _cream,
    );
    final m = Offset(target * s.width, s.height / 2);
    final rad = s.height * .34;
    final d = Path()
      ..moveTo(m.dx, m.dy - rad)
      ..lineTo(m.dx + rad, m.dy)
      ..lineTo(m.dx, m.dy + rad)
      ..lineTo(m.dx - rad, m.dy)
      ..close();
    canvas.drawPath(d, Paint()..color = _gold);
    canvas.drawPath(
      d,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = 2
        ..color = _ink,
    );
  }

  @override
  bool shouldRepaint(_Rail o) => true;
}

class _Ring extends CustomPainter {
  const _Ring(this.c);
  final Color c;
  @override
  void paint(Canvas canvas, Size s) {
    final r = (Offset.zero & s).deflate(5);
    canvas.drawOval(r, Paint()..color = c.withValues(alpha: .35));
    for (final (w, col) in [(10.0, _ink), (6.0, c)]) {
      canvas.drawOval(
        r,
        Paint()
          ..style = PaintingStyle.stroke
          ..strokeWidth = w
          ..color = col,
      );
    }
    canvas.drawOval(
      r.deflate(10),
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = 2
        ..color = _cream,
    );
  }

  @override
  bool shouldRepaint(_Ring o) => o.c != c;
}

class _Dial extends CustomPainter {
  const _Dial(this.value, this.time);
  final double value, time;
  @override
  void paint(Canvas canvas, Size s) {
    final m = s.center(Offset.zero);
    canvas.drawCircle(m, s.width / 2, Paint()..color = _night);
    Paint arc(Color c, double w) => Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = w
      ..color = c;
    void seg(double radius, double v, Color c, double w) {
      const n = 24;
      for (var i = 0; i < n; i++) {
        canvas.drawArc(
          Rect.fromCircle(center: m, radius: radius),
          -math.pi / 2 + i * 2 * math.pi / n,
          2 * math.pi / n * .8,
          false,
          arc(i < v * n ? c : const Color(0x33FFFFFF), w),
        );
      }
    }

    seg(s.width / 2 - 9, value, _gold, 12);
    seg(s.width / 2 - 21, time, _green, 5);
  }

  @override
  bool shouldRepaint(_Dial o) => true;
}

class _Beam extends CustomPainter {
  const _Beam(this.x, this.half, this.foot, this.c);
  final double x, half, foot;
  final Color c;
  @override
  void paint(Canvas canvas, Size s) {
    final beam = Path()
      ..moveTo(x - half * .35, 0)
      ..lineTo(x + half * .35, 0)
      ..lineTo(x + half, foot)
      ..lineTo(x - half, foot)
      ..close();
    final pool = Rect.fromCenter(
      center: Offset(x, foot),
      width: half * 2,
      height: 46,
    );
    final light = Path.combine(
      PathOperation.union,
      beam,
      Path()..addOval(pool),
    );
    // Even-odd instead of difference (silently fails on web).
    canvas.drawPath(
      Path()
        ..fillType = PathFillType.evenOdd
        ..addRect(Offset.zero & s)
        ..addPath(light, Offset.zero),
      Paint()..color = const Color(0x990B1030),
    );
    canvas.drawPath(light, Paint()..color = c.withValues(alpha: .28));
    canvas.drawOval(
      pool,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = 4
        ..color = c,
    );
  }

  @override
  bool shouldRepaint(_Beam o) => true;
}

class _Net extends CustomPainter {
  const _Net(this.c);
  final Color c;
  @override
  void paint(Canvas canvas, Size s) {
    final r = (Offset.zero & s).deflate(4);
    canvas.save();
    canvas.clipRect(r);
    final rope = Paint()
      ..strokeWidth = 2
      ..color = const Color(0x99F6E7C4);
    for (var x = -s.height; x < s.width + s.height; x += 26) {
      canvas.drawLine(Offset(x, 0), Offset(x + s.height, s.height), rope);
      canvas.drawLine(Offset(x, 0), Offset(x - s.height, s.height), rope);
    }
    canvas.restore();
    for (final (w, col) in [(10.0, _ink), (6.0, c)]) {
      canvas.drawRect(
        r,
        Paint()
          ..style = PaintingStyle.stroke
          ..strokeWidth = w
          ..color = col,
      );
    }
    for (final p in [r.topLeft, r.topRight, r.bottomLeft, r.bottomRight]) {
      canvas.drawCircle(p, 8, Paint()..color = _woodLo);
      canvas.drawCircle(p, 4, Paint()..color = _gold);
    }
  }

  @override
  bool shouldRepaint(_Net o) => o.c != c;
}

class _Sign extends CustomPainter {
  const _Sign(this.dir);
  final double dir;
  @override
  void paint(Canvas canvas, Size s) {
    canvas.drawRect(
      Rect.fromLTWH(s.width / 2 - 11, 50, 22, s.height - 50),
      Paint()..color = _woodLo,
    );
    final tip = dir < 0 ? 0.0 : s.width;
    final base = dir < 0 ? s.width - 4 : 4.0;
    final neck = dir < 0 ? 30.0 : s.width - 30;
    final p = Path()
      ..moveTo(base, 6)
      ..lineTo(neck, 6)
      ..lineTo(tip, 46)
      ..lineTo(neck, 86)
      ..lineTo(base, 86)
      ..close();
    canvas.drawPath(p, Paint()..color = _woodHi);
    canvas.drawPath(
      p,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = 4
        ..color = _ink,
    );
  }

  @override
  bool shouldRepaint(_Sign o) => false;
}

class _Brackets extends CustomPainter {
  const _Brackets(this.c);
  final Color c;
  @override
  void paint(Canvas canvas, Size s) {
    canvas.drawRect(
      Offset.zero & s,
      Paint()..color = c.withValues(alpha: .16),
    );
    const l = 34.0, t = 9.0;
    for (final (col, o) in [(_ink, 3.0), (c, 0.0)]) {
      final p = Paint()..color = col;
      for (final right in [false, true]) {
        for (final bottom in [false, true]) {
          final x = right ? s.width - t : 0.0;
          final y = bottom ? s.height - t : 0.0;
          canvas.drawRect(
            Rect.fromLTWH(right ? s.width - l : 0, y + o, l, t),
            p,
          );
          canvas.drawRect(
            Rect.fromLTWH(x, (bottom ? s.height - l : 0) + o, t, l),
            p,
          );
        }
      }
    }
  }

  @override
  bool shouldRepaint(_Brackets o) => o.c != c;
}
