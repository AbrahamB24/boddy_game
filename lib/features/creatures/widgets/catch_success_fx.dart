import 'dart:math' as math;

import 'package:flutter/material.dart' hide Text;

import '../../../core/ui/fx_kit.dart';
import '../../../core/ui/game_text.dart';
import '../models/combatant.dart';
import 'card_fly.dart';
import 'creature_family.dart';
import 'monster_voxels.dart';
import 'enemy_card.dart';
import '../../../core/theme/voxel_kit.dart';

// ─────────────────────────────────────────────────────────────────────────────
// CATCH SUCCESS (user 2026-12-01, mock-ups C10 + C8 + N7)
//
//  1. Points of light stream in from all sides into the wild monster, which
//     flares white.
//  2. An EMPTY card (no picture) slides out from behind it.
//  3. The monster flies into the card's picture window and the picture appears.
//  4. A first catch of a species stamps NEW! into the card's corner and the
//     Bestiary entry slides in; a repeat catch stamps CAUGHT!.
//
// A miss keeps the old [CatchStamp] ("GOT AWAY"). This is a pure overlay on the
// catch screen; tapping it skips to the end.
// ─────────────────────────────────────────────────────────────────────────────

class CatchSuccessFx extends StatefulWidget {
  final Combatant wild;

  /// No monster of this species in the collection yet.
  final bool isNew;
  final VoidCallback onDone;

  const CatchSuccessFx({
    super.key,
    required this.wild,
    required this.isNew,
    required this.onDone,
  });

  @override
  State<CatchSuccessFx> createState() => _CatchSuccessFxState();
}

class _CatchSuccessFxState extends State<CatchSuccessFx> {
  late List<Color> _pal = monsterPalette(null, widget.wild.element.color);

  @override
  void initState() {
    super.initState();
    loadMonsterPalette(widget.wild.imageUrl, widget.wild.element.color).then((
      p,
    ) {
      if (mounted) setState(() => _pal = p);
    });
  }

  @override
  Widget build(BuildContext context) => FxScene(
    duration: const Duration(milliseconds: 6600),
    hold: const Duration(milliseconds: 1600),
    onDone: widget.onDone,
    builder: (context, t, size) =>
        catchSceneFor(t, size, widget.wild, widget.isNew, palette: _pal),
  );
}

final _dots = <({double a, double delay, bool gold})>[
  for (var i = 0; i < 54; i++)
    (
      a: (i * 2.399963) % (math.pi * 2), // golden-angle spread, no clumps
      delay: i * .0042,
      gold: i.isOdd,
    ),
];
FxBurst _landBurst(double x, int seed, List<Color> pal) => FxBurst(
  t0: .78,
  t1: .94,
  at: Offset(x, .4),
  n: 22,
  dist: .22,
  size: .013,
  colors: pal,
  seed: seed,
);

Widget catchSceneFor(
  double t,
  Size size,
  Combatant wild,
  bool isNew, {
  List<Color>? palette,
}) => _CatchScene(
  t: t,
  size: size,
  wild: wild,
  isNew: isNew,
  palette: palette ?? monsterPalette(null, wild.element.color),
);

class _DotsPainter extends CustomPainter {
  final double t;
  final List<Color> pal;
  const _DotsPainter(this.t, this.pal);

  @override
  void paint(Canvas canvas, Size size) {
    final h = size.height;
    final c = Offset(size.width * .5, h * .62);
    final inP = fxSeg(t, 0, .3);
    if (inP <= 0 || t > .34) return;
    for (var i = 0; i < _dots.length; i++) {
      final d = _dots[i];
      final k = ((inP - d.delay * 2) / .6).clamp(0.0, 1.0);
      if (k <= 0) continue;
      final e = Curves.easeIn.transform(k);
      final r = (1 - e) * h * 1.1;
      final p = c + Offset(math.cos(d.a) * r * 1.6, math.sin(d.a) * r);
      final sz = h * .011 * (.5 + e);
      canvas.drawRect(
        Rect.fromCenter(center: p, width: sz * 2, height: sz * 2),
        Paint()
          ..color = pal[i % pal.length].withValues(alpha: math.min(1.0, k * 3)),
      );
    }
  }

  @override
  bool shouldRepaint(_DotsPainter old) => old.t != t || old.pal != pal;
}

class _CatchScene extends StatelessWidget {
  final double t;
  final Size size;
  final Combatant wild;
  final bool isNew;
  final List<Color> palette;

  const _CatchScene({
    required this.t,
    required this.size,
    required this.wild,
    required this.isNew,
    required this.palette,
  });

  @override
  Widget build(BuildContext context) {
    final h = size.height;
    final w = size.width;
    final flare = fxSeg(t, .22, .34, Curves.easeIn);

    final cardX = isNew ? .4 : .5;
    final cardP = fxSeg(t, .40, .54, Curves.easeOutBack);
    final cardOpacity = fxSeg(t, .40, .48);
    final cardH = h * .6;
    final cardW = cardH * .7;
    final shine = fxSeg(t, .78, .9);

    // The monster: stands in the middle, then flies into the card's window.
    final fly = fxSeg(t, .56, .72, Curves.easeInOut);
    final cardRect = Rect.fromLTWH(
      cardX * w - cardW / 2,
      .54 * h - cardH / 2,
      cardW,
      cardH,
    );

    final stamp = fxSeg(t, .8, .86, Curves.easeIn);
    final tag = fxSeg(t, .88, .96, Curves.easeOut);

    return Stack(
      fit: StackFit.expand,
      clipBehavior: Clip.none,
      children: [
        const Positioned.fill(child: ColoredBox(color: Color(0xA6000000))),
        Positioned.fill(
          child: IgnorePointer(
            child: CustomPaint(painter: _DotsPainter(t, palette)),
          ),
        ),
        // the empty card, BEHIND the monster
        if (cardOpacity > 0)
          fxAt(
            size,
            Offset(cardX, .54 + (1 - cardP.clamp(0.0, 1.0)) * .05),
            Opacity(
              opacity: cardOpacity.clamp(0.0, 1.0),
              child: Transform.scale(
                scale: .45 + .55 * cardP,
                child: SizedBox(
                  width: cardW,
                  height: cardH,
                  child: Stack(
                    fit: StackFit.expand,
                    children: [
                      // The picture appears the moment the monster has landed.
                      HideCreatureArt(
                        hidden: t < .76,
                        child: EnemyCard(wild, flippable: false),
                      ),
                      if (shine > 0 && shine < 1)
                        ClipRRect(
                          borderRadius: BorderRadius.circular(cardW * .06),
                          child: FractionalTranslation(
                            translation: Offset(-1.2 + 2.4 * shine, 0),
                            child: DecoratedBox(
                              decoration: BoxDecoration(
                                gradient: LinearGradient(
                                  colors: [
                                    Colors.white.withValues(alpha: 0),
                                    Colors.white.withValues(alpha: .6),
                                    Colors.white.withValues(alpha: 0),
                                  ],
                                  stops: const [.35, .5, .65],
                                ),
                              ),
                            ),
                          ),
                        ),
                    ],
                  ),
                ),
              ),
            ),
          ),
        // The monster is drawn exactly like the card draws its picture, so the
        // hand-over to the card's own picture at .76 is invisible.
        if (t < .76 && wild.imageUrl != null)
          Positioned.fill(
            child: ColorFiltered(
              colorFilter: ColorFilter.mode(
                Colors.white.withValues(
                  alpha: math.max(0, flare * .85 - fxSeg(t, .36, .44) * .85),
                ),
                BlendMode.srcATop,
              ),
              child: CardFlyMonster(
                url: wild.imageUrl!,
                element: wild.element,
                card: cardRect,
                enemy: true,
                p: fly,
                startFeet: Offset(w * .5, h * .81),
                startHeight: h * .34,
                scene: size,
              ),
            ),
          ),
        Positioned.fill(
          child: IgnorePointer(
            child: CustomPaint(
              painter: FxPainter(t, bursts: [_landBurst(cardX, 41, palette)]),
            ),
          ),
        ),
        if (stamp > 0)
          fxAt(
            size,
            Offset(isNew ? .58 : .5, isNew ? .32 : .2),
            Opacity(
              opacity: stamp.clamp(0.0, 1.0),
              child: Transform.rotate(
                angle: -.17,
                child: Transform.scale(
                  scale: 3 - 2 * stamp,
                  child: Container(
                    padding: EdgeInsets.symmetric(
                      horizontal: h * .04,
                      vertical: h * .012,
                    ),
                    decoration: blockBox(
                      color: const Color(0xF0F1E6CF),
                      border: Border.all(
                        color: const Color(0xFFC24E33),
                        width: h * .012,
                      ),
                      borderRadius: BorderRadius.circular(h * .016),
                    ),
                    child: Text(
                      isNew ? 'NEW!' : 'CAUGHT!',
                      style: TextStyle(
                        fontSize: h * .1,
                        fontWeight: FontWeight.w900,
                        color: const Color(0xFFC24E33),
                      ),
                    ),
                  ),
                ),
              ),
            ),
          ),
        if (isNew && tag > 0)
          fxAt(
            size,
            const Offset(.76, .68),
            Opacity(
              opacity: tag.clamp(0.0, 1.0),
              child: Transform.translate(
                offset: Offset((1 - tag) * h * .08, 0),
                child: Container(
                  padding: EdgeInsets.symmetric(
                    horizontal: h * .04,
                    vertical: h * .025,
                  ),
                  decoration: blockBox(
                    color: const Color(0xFF241810),
                    border: Border.all(color: kFxGold, width: h * .007),
                    borderRadius: BorderRadius.circular(h * .025),
                  ),
                  child: Text(
                    '📖 Added to the Bestiary ✔',
                    style: TextStyle(
                      fontSize: h * .055,
                      fontWeight: FontWeight.w800,
                      color: Colors.white,
                    ),
                  ),
                ),
              ),
            ),
          ),
        IgnorePointer(
          child: ColoredBox(
            color: Colors.white.withValues(
              alpha: fxFlash(t, .3, .38, peak: .6),
            ),
          ),
        ),
      ],
    );
  }
}
