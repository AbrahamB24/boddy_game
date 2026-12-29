import 'dart:async';

import 'package:flutter/material.dart' hide Text;

import '../../../core/theme/ui_kit.dart'
    show UiPalette, goldButton, goldButtonInk;
import '../../../core/theme/ui_theme.dart';
import '../../../core/theme/voxel_icons.dart' show GameIcon;
import '../../../core/theme/voxel_kit.dart' show vr, blockBox;
import '../../../core/ui/feel.dart';
import '../../../core/ui/fx_kit.dart';
import '../../../core/ui/game_text.dart';
import '../models/creature_enums.dart';
import '../services/creatures_controller.dart' show LevelUpResult;
import 'creature_sprite.dart';
import 'monster_voxels.dart';

// ─────────────────────────────────────────────────────────────────────────────
// LEVEL-UP (user 2026-12-26, mock-up 3 "Kampfkraft im Zentrum",
// docs/mockups/levelup/)
//
//  1. Gold light and sparks; the monster hops on the left.
//  2. The crown number lands big on the right and counts from old to new power.
//  3. The four combat stats follow as small plates, then "Continue" — the
//     scene stays until the player taps.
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
      waitForTap: true,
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

const _timberTop = Color(0xFF6F4234);
const _timberBottom = Color(0xFF4B291F);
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
            at: Offset(.14 + (i % 5) * .035, .82),
            n: 3,
            dist: .02,
            size: .011,
            rise: -(.28 + (i % 4) * .07),
            colors: pal,
            seed: 20 + i,
          ),
      ],
      finish = FxBurst(
        t0: .34,
        t1: .62,
        at: const Offset(.62, .4),
        n: 30,
        dist: .34,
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

  /// The mock-up's canvas; the whole scene scales to fit the screen.
  static const _w = 932.0, _h = 430.0;

  @override
  Widget build(BuildContext context) {
    final hop = fxHop(fxSeg(t, .20, .34), height: 40);
    final head = fxSeg(t, .26, .36, Curves.easeOutBack);
    final count = fxSeg(t, .36, .62, Curves.easeOutCubic);
    final gain = fxSeg(t, .58, .68, Curves.easeOutBack);
    final button = fxSeg(t, .86, .94);
    final power =
        up.powerBefore + ((up.powerAfter - up.powerBefore) * count).round();

    return Stack(
      fit: StackFit.expand,
      children: [
        const DecoratedBox(
          decoration: BoxDecoration(
            gradient: RadialGradient(
              radius: .9,
              colors: [Color(0xF27A5A22), Color(0xF22A1A14), Color(0xF208191C)],
              stops: [0, .5, 1],
            ),
          ),
        ),
        IgnorePointer(
          child: CustomPaint(
            painter: FxPainter(
              t,
              bursts: [...kit.sparks, kit.finish],
              rings: const [
                FxRing(
                  t0: .2,
                  t1: .38,
                  at: Offset(.22, .76),
                  color: kFxGold,
                  radius: .22,
                  flat: .3,
                ),
              ],
            ),
          ),
        ),
        Center(
          child: FittedBox(
            child: SizedBox(
              width: _w,
              height: _h,
              child: Stack(
                children: [
                  if (up.imageUrl != null)
                    Positioned(
                      left: 30,
                      top: 55 + hop.dy,
                      width: 340,
                      height: 340,
                      child: Transform(
                        alignment: Alignment.bottomCenter,
                        transform: Matrix4.diagonal3Values(hop.sx, hop.sy, 1),
                        child: CreatureSprite(url: up.imageUrl!),
                      ),
                    ),
                  Positioned(
                    left: 390,
                    right: 20,
                    top: 24,
                    bottom: 12,
                    child: Column(
                      children: [
                        Text(
                          '${up.name} · Level ${up.toLevel}',
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: fxTitle(30, _cream),
                        ),
                        SizedBox(
                          height: 160,
                          child: _pop(
                            head,
                            FittedBox(
                              child: Row(
                                mainAxisSize: MainAxisSize.min,
                                children: [
                                  Image.asset(
                                    'assets/images/icons/crown.webp',
                                    width: 120,
                                    height: 120,
                                    fit: BoxFit.contain,
                                    filterQuality: FilterQuality.none,
                                  ),
                                  const SizedBox(width: 18),
                                  Text('$power', style: fxTitle(140, kFxGold)),
                                ],
                              ),
                            ),
                          ),
                        ),
                        SizedBox(
                          height: 50,
                          child: _pop(
                            gain,
                            Text(
                              '+${up.powerAfter - up.powerBefore} Power',
                              style: fxTitle(40, UiPalette.better),
                            ),
                          ),
                        ),
                        const SizedBox(height: 10),
                        // Five combat stats (catch rate is one of them).
                        Row(
                          mainAxisAlignment: MainAxisAlignment.center,
                          children: [
                            for (final (i, s) in kCombatStats.indexed)
                              _pop(
                                fxSeg(
                                  t,
                                  .64 + i * .05,
                                  .74 + i * .05,
                                  Curves.easeOutBack,
                                ),
                                _plate(s),
                              ),
                          ],
                        ),
                        const Spacer(),
                        Opacity(opacity: button, child: _continue()),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ],
    );
  }

  Widget _pop(double p, Widget child) => Opacity(
    opacity: p.clamp(0.0, 1.0),
    child: Transform.scale(scale: 1.4 - .4 * p, child: child),
  );

  Widget _plate(CreatureStat s) {
    final gain = up.statGains[s] ?? 0;
    return Container(
      width: 96,
      margin: const EdgeInsets.symmetric(horizontal: 4),
      padding: const EdgeInsets.symmetric(vertical: 6, horizontal: 4),
      decoration: blockBox(
        gradient: const LinearGradient(
          begin: Alignment.topCenter,
          end: Alignment.bottomCenter,
          colors: [_timberTop, _timberBottom],
        ),
        borderRadius: vr(8),
        border: Border.all(color: _outline, width: 3),
        boxShadow: const [BoxShadow(color: _outline, offset: Offset(0, 5))],
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          GameIcon(s.iconKey, size: 30),
          FittedBox(
            fit: BoxFit.scaleDown,
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(
                  '${up.stats[s] ?? ''}',
                  style: Ui.title(size: 24).copyWith(color: _cream),
                ),
                if (gain > 0)
                  Text(
                    ' +$gain',
                    style: Ui.title(size: 24).copyWith(color: UiPalette.better),
                  ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  // Looks like a button only: a tap anywhere closes the finished scene.
  Widget _continue() => Container(
    padding: const EdgeInsets.symmetric(horizontal: 40, vertical: 8),
    decoration: goldButton(),
    child: Text(
      'Continue',
      style: Ui.title(size: 24).copyWith(color: goldButtonInk()),
    ),
  );
}
