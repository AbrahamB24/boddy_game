import 'package:flutter/material.dart' hide Text;

import '../../core/theme/ui_kit.dart';
import '../../core/theme/ui_theme.dart';
import '../../core/ui/game_text.dart';
import '../../core/ui/pressable.dart';
import '../creatures/models/creature_instance.dart';
import '../creatures/widgets/creature_card.dart';
import '../../core/theme/voxel_kit.dart';

/// The "you got your first monster" moment (tutorial pro pass 2026-11-25).
///
/// Adopting the starter used to jump straight back to an empty, dimmed map —
/// the single biggest beat of a new player's first minute passed without any
/// visual reward (the fanfare is a sound only). This is the beat: the new
/// monster's card pops in, one line says what monsters are FOR (workforce and
/// army — the one fact the rest of the tutorial leans on), and a single gold
/// button carries on. Popping the card in with a small overshoot is the
/// "reward" animation; nothing else moves, so it never competes with the text.
Future<void> showStarterWelcome(
  BuildContext context,
  CreatureInstance monster,
) {
  return showDialog<void>(
    context: context,
    barrierColor: UiPalette.dim,
    barrierDismissible: false,
    builder: (ctx) => Dialog(
      backgroundColor: Colors.transparent,
      elevation: 0,
      insetPadding: const EdgeInsets.symmetric(horizontal: 24, vertical: 12),
      child: StarterWelcomeCard(
        monster: monster,
        onContinue: () => Navigator.pop(ctx),
      ),
    ),
  );
}

class StarterWelcomeCard extends StatelessWidget {
  final CreatureInstance monster;
  final VoidCallback onContinue;

  const StarterWelcomeCard({
    super.key,
    required this.monster,
    required this.onContinue,
  });

  @override
  Widget build(BuildContext context) {
    return Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 520),
        // The box wears the starter's type colour (user 2026-12-06).
        child: Container(
          padding: const EdgeInsets.all(16),
          decoration: blockBox(
            gradient: LinearGradient(
              begin: Alignment.topCenter,
              end: Alignment.bottomCenter,
              colors: [
                Color.lerp(
                  monster.species?.element.color ?? UiPalette.gold,
                  Colors.black,
                  0.35,
                )!,
                Color.lerp(
                  monster.species?.element.color ?? UiPalette.gold,
                  Colors.black,
                  0.6,
                )!,
              ],
            ),
            borderRadius: BorderRadius.circular(4),
            border: Border.all(
              color: (monster.species?.element.color ?? UiPalette.gold)
                  .withValues(alpha: 0.9),
              width: 2,
            ),
          ),
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              TweenAnimationBuilder<double>(
                tween: Tween(begin: 0.4, end: 1),
                duration: const Duration(milliseconds: 520),
                curve: Curves.elasticOut,
                builder: (context, scale, child) => Opacity(
                  opacity: scale.clamp(0.0, 1.0),
                  child: Transform.scale(scale: scale, child: child),
                ),
                child: SizedBox(
                  width: 108,
                  height: 180,
                  child: CreatureCard(creature: monster, showHp: false),
                ),
              ),
              const SizedBox(width: 18),
              Flexible(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'YOUR FIRST MONSTER',
                      style: TextStyle(
                        fontSize: 10,
                        letterSpacing: 1.1,
                        color: UiPalette.textFaint,
                      ),
                    ),
                    const SizedBox(height: 6),
                    Text(
                      '${monster.displayName} joins you!',
                      style: Ui.title(size: 18).copyWith(color: Colors.white),
                    ),
                    const SizedBox(height: 8),
                    Text(
                      monster.species == null
                          ? 'It is ready for its first battle.'
                          : '${monster.species!.element.label} type. It will fight your '
                                'first battle next.',
                      style: Ui.label(
                        size: 12,
                      ).copyWith(color: UiPalette.textFaint, height: 1.3),
                    ),
                    const SizedBox(height: 16),
                    Pressable(
                      onTap: onContinue,
                      child: Container(
                        width: double.infinity,
                        constraints: const BoxConstraints(
                          minHeight: Ui.tapTarget,
                        ),
                        alignment: Alignment.center,
                        decoration: goldButton(),
                        child: Text(
                          'Great!',
                          style: Ui.title(
                            size: 13,
                          ).copyWith(color: goldButtonInk()),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
