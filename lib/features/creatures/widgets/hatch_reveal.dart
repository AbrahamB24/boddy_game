import 'package:flutter/material.dart' hide Text;

import '../../../core/ui/fx_kit.dart';
import '../models/breeding_job.dart';
import '../models/creature_instance.dart';
import '../models/creature_enums.dart';
import '../models/species_def.dart';
import 'card_fly.dart';
import 'creature_family.dart';
import 'monster_voxels.dart';
import 'egg_card.dart';
import 'trading_card.dart';

// ─────────────────────────────────────────────────────────────────────────────
// HATCH REVEAL (user 2026-12-01, mock-up H11 "Splitter, dann Karte")
//
//  1. The egg rocks harder and harder, then bursts into shell shards.
//  2. The monster stands there alone and hops once.
//  3. Its TRADING CARD slides into view from BEHIND it, growing.
//  4. The monster settles into the card's picture window; gold sparks and a
//     shine sweep over the card. Tap closes.
//
// A pure overlay: the hatch has already happened by the time this plays.
// ─────────────────────────────────────────────────────────────────────────────

Future<void> showHatchReveal(
  BuildContext context, {
  required BreedingJob job,
  required CreatureInstance baby,
}) async {
  final element = kSpeciesDefs[baby.speciesId]?.element ?? CreatureElement.fire;
  final pal = await loadMonsterPalette(baby.imageUrl, element.color);
  if (!context.mounted) return;
  final shards = _eggCubes(pal);
  final gold = _goldBurst(pal);
  return showFx(
    context,
    duration: const Duration(milliseconds: 5600),
    hold: const Duration(milliseconds: 3000),
    builder: (context, t, size) => _HatchScene(
      t: t,
      size: size,
      job: job,
      baby: baby,
      cubes: shards,
      gold: gold,
    ),
  );
}

/// The scene at time [t] — exposed so a test can drive it frame by frame.
@visibleForTesting
Widget hatchSceneFor(
  double t,
  Size size,
  BreedingJob job,
  CreatureInstance baby,
) {
  final pal = monsterPalette(
    null,
    (kSpeciesDefs[baby.speciesId]?.element ?? CreatureElement.fire).color,
  );
  return _HatchScene(
    t: t,
    size: size,
    job: job,
    baby: baby,
    cubes: _eggCubes(pal),
    gold: _goldBurst(pal),
  );
}

/// The cubes that fly off when the egg opens — in the MONSTER's colours.
FxBurst _eggCubes(List<Color> pal) => FxBurst(
  t0: .20,
  t1: .50,
  at: const Offset(.5, .55),
  n: 44,
  dist: .6,
  size: .034,
  rise: .1,
  cube: true,
  colors: pal,
  seed: 4,
);

FxBurst _goldBurst(List<Color> pal) => FxBurst(
  t0: .80,
  t1: .95,
  at: const Offset(.5, .42),
  n: 18,
  dist: .24,
  size: .014,
  colors: pal,
  seed: 6,
);

class _HatchScene extends StatelessWidget {
  final double t;
  final Size size;
  final BreedingJob job;
  final CreatureInstance baby;
  final FxBurst cubes;
  final FxBurst gold;

  const _HatchScene({
    required this.t,
    required this.size,
    required this.job,
    required this.baby,
    required this.cubes,
    required this.gold,
  });

  @override
  Widget build(BuildContext context) {
    final w = size.width, h = size.height;
    final shake = fxShake(t, .20, .30, h * .03);

    // 1 — the egg
    final eggH = h * .52;
    final eggAlive = t < .20;
    final wob = fxWobble(fxSeg(t, .02, .17), n: 10, amp: .09);
    final squash = fxSeg(t, .17, .20, Curves.easeIn);

    // 2 — the monster
    final monPop = fxPop(fxSeg(t, .20, .31));
    final hop = fxHop(fxSeg(t, .33, .43), height: h * .08);
    final fly = fxSeg(t, .62, .78, Curves.easeInOut);

    // 3 — the card
    final cardP = fxSeg(t, .46, .62, Curves.easeOutBack);
    final cardOpacity = fxSeg(t, .46, .54);
    final cardH = h * .62;
    final cardW = cardH * .7;
    final shine = fxSeg(t, .80, .94);
    final cardRect = Rect.fromLTWH(
      (w - cardW) / 2,
      h * .5 - cardH / 2,
      cardW,
      cardH,
    );
    final element =
        kSpeciesDefs[baby.speciesId]?.element ?? CreatureElement.fire;

    return Transform.translate(
      offset: shake,
      child: Stack(
        fit: StackFit.expand,
        clipBehavior: Clip.none,
        children: [
          // card, BEHIND the monster
          if (cardOpacity > 0)
            Positioned(
              left: (w - cardW) / 2,
              top: h * .5 - cardH / 2 + (1 - cardP) * h * .08,
              width: cardW,
              height: cardH,
              child: Opacity(
                opacity: cardOpacity.clamp(0.0, 1.0),
                child: Transform.rotate(
                  angle: -.14 * (1 - cardP),
                  child: Transform.scale(
                    scale: .35 + .65 * cardP,
                    child: Stack(
                      fit: StackFit.expand,
                      children: [
                        DecoratedBox(
                          decoration: BoxDecoration(
                            boxShadow: [
                              BoxShadow(
                                color: Colors.black.withValues(alpha: .55),
                                blurRadius: h * .05,
                                offset: Offset(0, h * .02),
                              ),
                            ],
                          ),
                          // EMPTY until the monster has landed in it
                          child: HideCreatureArt(
                            hidden: t < .80,
                            child: TradingCard(baby, showHp: false),
                          ),
                        ),
                        if (shine > 0 && shine < 1)
                          IgnorePointer(
                            child: ClipRRect(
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
                          ),
                      ],
                    ),
                  ),
                ),
              ),
            ),
          // the egg
          if (eggAlive)
            fxAt(
              size,
              const Offset(.5, .55),
              Transform.rotate(
                angle: wob,
                alignment: Alignment.bottomCenter,
                child: Transform.scale(
                  scaleX: 1 + .2 * squash,
                  scaleY: 1 - .15 * squash,
                  child: SizedBox(
                    width: eggH * .8,
                    height: eggH,
                    child: EggGlyph(job: job),
                  ),
                ),
              ),
            ),
          // the monster — drawn exactly like the card draws its picture, so
          // the hand-over at the end is invisible
          if (t >= .20 && t < .80 && baby.imageUrl != null)
            Positioned.fill(
              child: CardFlyMonster(
                url: baby.imageUrl!,
                element: element,
                card: cardRect,
                enemy: false,
                p: fly,
                startFeet: Offset(w * .5, h * .80 + hop.dy),
                startHeight: h * .40,
                scene: size,
                sx: monPop.dx * hop.sx,
                sy: monPop.dy * hop.sy,
              ),
            ),
          Positioned.fill(
            child: IgnorePointer(
              child: CustomPaint(
                painter: FxPainter(
                  t,
                  bursts: [cubes, gold],
                  rings: const [
                    FxRing(
                      t0: .43,
                      t1: .55,
                      at: Offset(.5, .86),
                      color: kFxGold,
                      radius: .22,
                      flat: .3,
                    ),
                  ],
                ),
              ),
            ),
          ),
          // flash at the burst
          IgnorePointer(
            child: ColoredBox(
              color: Colors.white.withValues(
                alpha: fxFlash(t, .20, .28, peak: .9),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
