import 'dart:async';
import 'dart:math' as math;

import 'package:flutter/material.dart' hide Text;

import '../../../core/theme/ui_kit.dart' show UiPalette;
import '../../../core/theme/ui_theme.dart';
import '../../../core/theme/voxel_kit.dart' show VoxelBar, vr;
import '../../../core/ui/feel.dart';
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
    // The scene was silent (sound pass 2026-12-11): ONE fanfare when the
    // monster lands from its hop and "LEVEL a → b" lands with it. Cancelled
    // if the player skips the scene first, so it never sounds over the
    // screen behind.
    final cue = Timer(kLevelUpCueAt, Feel.fanfare);
    await showFx(
      context,
      duration: kLevelUpSceneDuration,
      hold: const Duration(milliseconds: 1800),
      builder: (context, t, size) => levelUpSceneFor(t, size, up, kit: kit),
    );
    cue.cancel();
  }
}

/// How long one level-up scene runs.
const Duration kLevelUpSceneDuration = Duration(milliseconds: 4600);

/// When its sound plays: the hop's landing (t ≈ .34) where the "LEVEL a → b"
/// headline finishes popping in (t .26–.36).
const Duration kLevelUpCueAt = Duration(milliseconds: 1500);

const _timberTop = Color(0xFF7A4B38);
const _timberBottom = Color(0xFF3E261D);
const _outline = Color(0xFF2A1A14);
const _cream = Color(0xFFF6E7C4);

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
                    gradient: const LinearGradient(
                      begin: Alignment.topCenter,
                      end: Alignment.bottomCenter,
                      colors: [_timberTop, _timberBottom],
                    ),
                    borderRadius: vr(8),
                    border: Border.all(color: _outline, width: h * .012),
                    boxShadow: [
                      BoxShadow(color: _outline, offset: Offset(0, h * .014)),
                      BoxShadow(
                        color: UiPalette.gold.withValues(alpha: .35),
                        blurRadius: h * .05,
                      ),
                    ],
                  ),
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      for (var i = 0; i < gains.length; i++)
                        _row(
                          gains[i].key,
                          gains[i].value,
                          fxSeg(
                            t,
                            .42 + i * .07,
                            .56 + i * .07,
                            Curves.easeOutCubic,
                          ),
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
    // blocks light up gold and turn green as the gain counts up.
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
              style: Ui.title(size: rowH * .56).copyWith(color: _cream),
            ),
          ),
          Expanded(
            child: VoxelBar(
              value: fill.clamp(0.0, 1.0),
              height: rowH * .42,
              block: rowH * .4,
              onDark: true,
              color: Color.lerp(UiPalette.gold, UiPalette.better, p)!,
            ),
          ),
          SizedBox(
            width: rowH * 2,
            child: Text(
              '+$shown',
              textAlign: TextAlign.right,
              style: Ui.title(
                size: rowH * .62 * (1 + .25 * math.sin(math.pi * p)),
              ).copyWith(color: Color.lerp(_cream, UiPalette.better, p)),
            ),
          ),
        ],
      ),
    );
  }
}
