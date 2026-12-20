import 'dart:math' as math;

import 'package:flutter/material.dart' hide Text;

import '../../../core/ui/fx_kit.dart';
import '../../../core/ui/game_text.dart';
import 'creature_sprite.dart';
import 'monster_voxels.dart';

// ─────────────────────────────────────────────────────────────────────────────
// EVOLUTION (user 2026-12-01, mock-up E11, reworked the same day)
//
//  1. Points of light spiral in from all sides and the old monster glows white.
//  2. It bursts into cubes — the colours the old monster really wears — which
//     fly outward.
//  3. The cubes gather again and BUILD the new monster, changing to its colours
//     on the way; the picture itself fades in over the finished cloud. The new
//     name lands on top. (No ring on the ground any more.)
//
// Pure overlay — the evolution itself is already saved when this plays.
// ─────────────────────────────────────────────────────────────────────────────

Future<void> showEvolution(
  BuildContext context, {
  required String? fromUrl,
  required String? toUrl,
  required String toName,
}) async {
  // Read both pictures into cubes first; a picture that cannot be read leaves
  // a plain blue cloud rather than delaying the scene.
  final vox = await Future.wait([
    loadMonsterVoxels(fromUrl),
    loadMonsterVoxels(toUrl),
  ]);
  if (!context.mounted) return;
  final kit = EvoKit.from(vox[0], vox[1]);
  return showFx(
    context,
    duration: const Duration(milliseconds: 7200),
    hold: const Duration(milliseconds: 1800),
    builder: (context, t, size) =>
        evolutionSceneFor(t, size, fromUrl, toUrl, toName, kit: kit),
  );
}

Widget evolutionSceneFor(
  double t,
  Size size,
  String? fromUrl,
  String? toUrl,
  String toName, {
  EvoKit? kit,
}) => _EvoScene(
  t: t,
  size: size,
  fromUrl: fromUrl,
  toUrl: toUrl,
  toName: toName,
  kit: kit ?? EvoKit.from(null, null),
);

/// Everything the scene needs that is built once: the cube cloud and the
/// colours of both monsters (every particle wears them).
class EvoKit {
  final List<EvoCube> cubes;
  final List<Color> oldPal;
  final FxBurst blast, arrive;
  EvoKit._(this.cubes, this.oldPal, this.blast, this.arrive);

  factory EvoKit.from(MonsterVoxels? from, MonsterVoxels? to) {
    const fb = Color(0xFF58A8F0);
    final oldPal = monsterPalette(from ?? to, fb);
    final newPal = monsterPalette(to ?? from, fb);
    return EvoKit._(
      buildEvoCubes(from, to),
      oldPal,
      FxBurst(
        t0: .34,
        t1: .5,
        at: const Offset(.5, .56),
        n: 40,
        dist: .44,
        size: .014,
        colors: [...oldPal, ...newPal],
        seed: 31,
      ),
      FxBurst(
        t0: .8,
        t1: .95,
        at: const Offset(.5, .56),
        n: 28,
        dist: .36,
        size: .014,
        colors: newPal,
        seed: 32,
      ),
    );
  }
}

// Sizes of the two pictures, in fractions of the scene height.
const _fromSide = .42, _toSide = .54;

class _Spiral {
  final double phase, delay, spin;
  const _Spiral(this.phase, this.delay, this.spin);
}

/// One cube of the cloud: where it sits on the old monster, where it flies to
/// and where it ends up on the new one (all in units of the scene height from
/// the monster's centre), and the colour it has at both ends.
class EvoCube {
  final double sx, sy, ox, oy, tx, ty, rot, delay;
  final double edge0, edge1;
  final Color c0, c1;
  const EvoCube(
    this.sx,
    this.sy,
    this.ox,
    this.oy,
    this.tx,
    this.ty,
    this.rot,
    this.delay,
    this.edge0,
    this.edge1,
    this.c0,
    this.c1,
  );
}

final List<_Spiral> _spirals = () {
  final r = math.Random(11);
  return List.generate(
    44,
    (i) => _Spiral(i * .52, i * .0055, 1.2 + r.nextDouble() * .5),
  );
}();

/// A plain blue blob, for when a picture could not be read.
MonsterVoxels _blob() {
  const g = 14;
  final cubes = <MonsterVoxel>[];
  const shades = [Color(0xFF8CC6F8), Color(0xFF58A8F0), Color(0xFF3B7CC0)];
  for (var y = 0; y < g; y++) {
    for (var x = 0; x < g; x++) {
      final dx = (x + .5) / g - .5, dy = (y + .5) / g - .5;
      if (dx * dx + dy * dy < .2) {
        cubes.add(
          MonsterVoxel((x + .5) / g, (y + .5) / g, shades[(x + y) % 3]),
        );
      }
    }
  }
  return MonsterVoxels(cubes, 1, g);
}

/// Pairs every cube of the old monster with a spot on the new one.
List<EvoCube> buildEvoCubes(MonsterVoxels? from, MonsterVoxels? to) {
  final a = from ?? to ?? _blob();
  final b = to ?? from ?? _blob();
  final r = math.Random(12);
  final n = math.min(520, math.max(a.cubes.length, b.cubes.length));
  final ia = List<int>.generate(a.cubes.length, (i) => i)..shuffle(r);
  final ib = List<int>.generate(b.cubes.length, (i) => i)..shuffle(r);
  final sa = a.drawnIn(_fromSide), sb = b.drawnIn(_toSide);
  double u(double k) => (r.nextDouble() - .5) * 2 * k;
  return List.generate(n, (i) {
    final p = a.cubes[ia[i % ia.length]];
    final q = b.cubes[ib[i % ib.length]];
    return EvoCube(
      (p.u - .5) * sa.width,
      (p.v - .5) * sa.height,
      u(.5),
      -.06 - r.nextDouble() * .34 + u(.04),
      (q.u - .5) * sb.width,
      (q.v - .5) * sb.height,
      r.nextDouble() * 6,
      r.nextDouble() * .05,
      a.cubeEdge(_fromSide),
      b.cubeEdge(_toSide),
      p.color,
      q.color,
    );
  });
}

class _EvoPainter extends CustomPainter {
  final double t;
  final List<EvoCube> cubes;
  final List<Color> spiralColors;
  const _EvoPainter(this.t, this.cubes, this.spiralColors);

  // The monster's centre, as a fraction of the scene.
  static const _cx = .5, _cy = .56;

  @override
  void paint(Canvas canvas, Size size) {
    final h = size.height, w = size.width;
    final c = Offset(w * _cx, h * _cy);

    // 1 — the spiral
    final inP = fxSeg(t, 0, .34);
    if (inP > 0 && t < .36) {
      for (var si = 0; si < _spirals.length; si++) {
        final s = _spirals[si];
        final k = ((inP - s.delay * 4) / .55).clamp(0.0, 1.0);
        if (k <= 0) continue;
        final e = Curves.easeIn.transform(k);
        final r = (1 - e) * h * .8;
        final a = s.phase + e * math.pi * 3.4 * s.spin;
        final p = c + Offset(math.cos(a) * r * 1.5, math.sin(a) * r);
        final sz = h * .012 * (.6 + .8 * e);
        canvas.drawRect(
          Rect.fromCenter(center: p, width: sz * 2, height: sz * 2),
          Paint()
            ..color = spiralColors[si % spiralColors.length].withValues(
              alpha: math.min(1.0, k * 3),
            ),
        );
      }
    }

    // 2/3 — the cubes, taken apart and put together as the new monster
    final out = fxSeg(t, .34, .54, Curves.easeOutCubic);
    final back = fxSeg(t, .60, .78, Curves.easeInOut);
    final gone = fxSeg(t, .8, .9);
    if (t > .34 && gone < 1) {
      final paint = Paint();
      final shade = Paint();
      for (final q in cubes) {
        final o = Curves.easeOut.transform(
          ((out * 1.15 - q.delay * 2).clamp(0.0, 1.0)),
        );
        final b = Curves.easeInOut.transform(
          ((back * 1.1 - q.delay * 2).clamp(0.0, 1.0)),
        );
        // a slow drift while they hang in the air
        final bob = o * (1 - b) * .008 * math.sin(t * 22 + q.rot * 3);
        final x = _lerp(_lerp(q.sx, q.ox, o), q.tx, b);
        final y = _lerp(_lerp(q.sy, q.oy, o), q.ty, b) + bob;
        final spin = q.rot * o * (1 - b);
        final s = _lerp(q.edge0, q.edge1, b) * h * (1 + .9 * o * (1 - b));
        final alpha = (1 - gone) * .97;
        paint.color = Color.lerp(q.c0, q.c1, b)!.withValues(alpha: alpha);
        shade.color = Colors.black.withValues(alpha: .2 * alpha);
        canvas.save();
        canvas.translate(c.dx + x * h, c.dy + y * h);
        canvas.rotate(spin);
        canvas.drawRect(
          Rect.fromCenter(center: Offset.zero, width: s, height: s),
          paint,
        );
        canvas.drawRect(Rect.fromLTWH(-s / 2, 0, s, s / 2), shade);
        canvas.restore();
      }
    }
  }

  static double _lerp(double a, double b, double k) => a + (b - a) * k;

  @override
  bool shouldRepaint(_EvoPainter old) => old.t != t;
}

class _EvoScene extends StatelessWidget {
  final double t;
  final Size size;
  final String? fromUrl, toUrl;
  final String toName;
  final EvoKit kit;

  const _EvoScene({
    required this.t,
    required this.size,
    required this.fromUrl,
    required this.toUrl,
    required this.toName,
    required this.kit,
  });

  @override
  Widget build(BuildContext context) {
    final h = size.height;
    final glow = fxSeg(t, .18, .34, Curves.easeIn);
    final newP = fxSeg(t, .76, .86, Curves.easeOut);
    final hop = fxHop(fxSeg(t, .88, .98), height: h * .06);
    final shake = fxShake(t, .34, .42, h * .02);
    final name = fxSeg(t, .86, .94, Curves.easeOutBack);

    return Transform.translate(
      offset: shake,
      child: Stack(
        fit: StackFit.expand,
        clipBehavior: Clip.none,
        children: [
          if (t < .34 && fromUrl != null)
            fxAt(
              size,
              const Offset(.5, .56),
              ColorFiltered(
                colorFilter: ColorFilter.mode(
                  Colors.white.withValues(alpha: glow * .9),
                  BlendMode.srcATop,
                ),
                child: Transform.scale(
                  scale: 1 + .08 * math.sin(glow * math.pi * 6) * glow,
                  child: SizedBox(
                    width: h * _fromSide,
                    height: h * _fromSide,
                    child: CreatureSprite(url: fromUrl!),
                  ),
                ),
              ),
            ),
          Positioned.fill(
            child: IgnorePointer(
              child: CustomPaint(
                painter: _EvoPainter(t, kit.cubes, kit.oldPal),
              ),
            ),
          ),
          if (newP > 0 && toUrl != null)
            fxAt(
              size,
              Offset(.5, .56 + hop.dy / h),
              Opacity(
                opacity: newP.clamp(0.0, 1.0),
                child: Transform(
                  alignment: Alignment.bottomCenter,
                  transform: Matrix4.diagonal3Values(
                    (.9 + .1 * newP) * hop.sx,
                    (.9 + .1 * newP) * hop.sy,
                    1,
                  ),
                  child: SizedBox(
                    width: h * _toSide,
                    height: h * _toSide,
                    child: CreatureSprite(url: toUrl!),
                  ),
                ),
              ),
            ),
          Positioned.fill(
            child: IgnorePointer(
              child: CustomPaint(
                painter: FxPainter(
                  t,
                  bursts: [kit.blast, kit.arrive],
                  rings: const [
                    FxRing(
                      t0: .34,
                      t1: .48,
                      at: Offset(.5, .56),
                      radius: .5,
                      width: .01,
                    ),
                  ],
                ),
              ),
            ),
          ),
          if (name > 0)
            fxAt(
              size,
              const Offset(.5, .13),
              Opacity(
                opacity: name.clamp(0.0, 1.0),
                child: Transform.scale(
                  scale: 1.5 - .5 * name,
                  child: Text(toName, style: fxTitle(h * .1, kFxGold)),
                ),
              ),
            ),
          IgnorePointer(
            child: ColoredBox(
              color: Colors.white.withValues(
                alpha: math.max(
                  fxFlash(t, .34, .42, peak: .95),
                  fxFlash(t, .78, .86, peak: .5),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
