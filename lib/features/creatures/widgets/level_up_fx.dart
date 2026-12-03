import 'dart:math' as math;

import 'package:flutter/material.dart' hide Text;

import '../../../core/ui/fx_kit.dart';
import '../../../core/ui/game_text.dart';
import '../models/creature_enums.dart';
import '../services/creatures_controller.dart' show LevelUpResult;
import 'creature_sprite.dart';
import 'monster_voxels.dart';

// ─────────────────────────────────────────────────────────────────────────────
// LEVEL-UP (user 2026-12-01, mock-up L11 "Funkenflug, dann Balken")
//
//  1. The monster stands on the left and glows gold while sparks rise round it.
//  2. A ring runs along the ground, the monster hops.
//  3. "LEVEL a → b" lands on the right with a parchment panel; each stat that
//     grew fills a green bar and counts up.
//
// Pure overlay, fed by a [LevelUpResult] the fight has already applied.
// ─────────────────────────────────────────────────────────────────────────────

/// Plays the scene for each result in turn (at most [max], so a team of six
/// does not hold the player hostage).
Future<void> showLevelUps(
  BuildContext context,
  List<LevelUpResult> ups, {
  int max = 3,
}) async {
  for (final up in ups.take(max)) {
    if (!context.mounted) return;
    final pal = await loadMonsterPalette(up.imageUrl, kFxGold);
    if (!context.mounted) return;
    final kit = LevelFxKit(pal);
    await showFx(
      context,
      duration: const Duration(milliseconds: 4600),
      hold: const Duration(milliseconds: 1800),
      builder: (context, t, size) => levelUpSceneFor(t, size, up, kit: kit),
    );
  }
}

const _green = Color(0xFF1F9A30);
const _ink = Color(0xFF3B2414);
const _parch = Color(0xFFF1E6CF);

/// The sparks, built once per scene — in the MONSTER's colours.
class LevelFxKit {
  final List<FxBurst> sparks;
  final FxBurst finish;
  LevelFxKit(List<Color> pal)
    : sparks = [
        for (var i = 0; i < 16; i++)
          FxBurst(
            t0: .02 + i * .018,
            t1: .12 + i * .018 + .2,
            at: Offset(.2 + (i % 5) * .018, .84),
            n: 3,
            dist: .02,
            size: .011,
            rise: -(.28 + (i % 4) * .07),
            colors: pal,
            seed: 20 + i,
          ),
      ],
      finish = FxBurst(
        t0: .8,
        t1: .98,
        at: const Offset(.24, .62),
        n: 18,
        dist: .22,
        size: .013,
        colors: pal,
        seed: 77,
      );
}

@visibleForTesting
Widget levelUpSceneFor(
  double t,
  Size size,
  LevelUpResult up, {
  LevelFxKit? kit,
}) => _LevelUpScene(
  t: t,
  size: size,
  up: up,
  kit: kit ?? LevelFxKit(monsterPalette(null, kFxGold)),
);

class _LevelUpScene extends StatelessWidget {
  final double t;
  final Size size;
  final LevelUpResult up;
  final LevelFxKit kit;

  const _LevelUpScene({
    required this.t,
    required this.size,
    required this.up,
    required this.kit,
  });

  static String _abbrev(CreatureStat s) => switch (s) {
    CreatureStat.hp => 'HP',
    CreatureStat.attack => 'ATK',
    CreatureStat.defense => 'DEF',
    CreatureStat.speed => 'SPD',
    CreatureStat.catchRate => 'CATCH',
    _ => s.label,
  };

  @override
  Widget build(BuildContext context) {
    final h = size.height;
    final monH = h * .46;
    final hop = fxHop(fxSeg(t, .20, .34), height: h * .1);

    final head = fxSeg(t, .26, .36, Curves.easeOutBack);
    final panel = fxSeg(t, .34, .44, Curves.easeOutBack);
    final gains = up.statGains.entries.take(5).toList();
    final rowH = h * .105;
    final panelW = math.min(size.width * .5, h * 1.15);

    return Stack(
      fit: StackFit.expand,
      clipBehavior: Clip.none,
      children: [
        if (up.imageUrl != null)
          fxAt(
            size,
            Offset(.24, .62 + hop.dy / h),
            Transform(
              alignment: Alignment.bottomCenter,
              transform: Matrix4.diagonal3Values(hop.sx, hop.sy, 1),
              child: SizedBox(
                width: monH,
                height: monH,
                child: CreatureSprite(url: up.imageUrl!),
              ),
            ),
          ),
        Positioned.fill(
          child: IgnorePointer(
            child: CustomPaint(
              painter: FxPainter(
                t,
                bursts: [...kit.sparks, kit.finish],
                rings: const [
                  FxRing(
                    t0: .2,
                    t1: .38,
                    at: Offset(.24, .88),
                    color: kFxGold,
                    radius: .3,
                    flat: .3,
                  ),
                ],
              ),
            ),
          ),
        ),
        // "LEVEL a → b"
        if (head > 0)
          fxAt(
            size,
            const Offset(.68, .17),
            Opacity(
              opacity: head.clamp(0.0, 1.0),
              child: Transform.scale(
                scale: 1.4 - .4 * head,
                child: Text(
                  'LEVEL ${up.fromLevel} → ${up.toLevel}',
                  style: fxTitle(h * .1, kFxGold),
                ),
              ),
            ),
          ),
        // the stat panel
        if (panel > 0 && gains.isNotEmpty)
          fxAt(
            size,
            const Offset(.68, .58),
            Opacity(
              opacity: panel.clamp(0.0, 1.0),
              child: Transform.scale(
                scale: .8 + .2 * panel,
                child: Container(
                  width: panelW,
                  padding: EdgeInsets.symmetric(
                    horizontal: h * .045,
                    vertical: h * .035,
                  ),
                  decoration: BoxDecoration(
                    color: _parch.withValues(alpha: .96),
                    borderRadius: BorderRadius.circular(h * .03),
                    border: Border.all(
                      color: const Color(0xFF58412E),
                      width: h * .014,
                    ),
                  ),
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      for (var i = 0; i < gains.length; i++)
                        _row(
                          gains[i].key,
                          gains[i].value,
                          fxSeg(t, .42 + i * .07, .56 + i * .07, Curves.easeOutCubic),
                          rowH,
                        ),
                    ],
                  ),
                ),
              ),
            ),
          ),
      ],
    );
  }

  Widget _row(CreatureStat stat, int gain, double p, double rowH) {
    // Bars read "how far along the old level's value the new one reaches": the
    // old part stays gold, the gain fills green on top of it.
    final shown = (gain * p).round();
    final fill = (.55 + .4 * (gain / (gain + 6))) * p;
    return SizedBox(
      height: rowH,
      child: Row(
        children: [
          SizedBox(
            width: rowH * 2.1,
            child: Text(
              _abbrev(stat),
              style: TextStyle(
                fontSize: rowH * .5,
                fontWeight: FontWeight.w800,
                color: _ink,
              ),
            ),
          ),
          Expanded(
            child: Container(
              height: rowH * .3,
              decoration: BoxDecoration(
                color: _ink.withValues(alpha: .15),
                borderRadius: BorderRadius.circular(rowH),
              ),
              alignment: Alignment.centerLeft,
              child: FractionallySizedBox(
                widthFactor: fill.clamp(0.0, 1.0),
                child: DecoratedBox(
                  decoration: BoxDecoration(
                    color: Color.lerp(const Color(0xFFC9962C), _green, p),
                    borderRadius: BorderRadius.circular(rowH),
                  ),
                ),
              ),
            ),
          ),
          SizedBox(
            width: rowH * 2,
            child: Text(
              '+$shown',
              textAlign: TextAlign.right,
              style: TextStyle(
                fontSize: rowH * .55 * (1 + .25 * math.sin(math.pi * p)),
                fontWeight: FontWeight.w900,
                color: Color.lerp(_ink, _green, p),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
