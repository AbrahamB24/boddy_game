import 'package:flutter/material.dart' hide Text;

import '../../core/theme/ui_kit.dart';
import '../../core/theme/ui_theme.dart';
import '../../core/ui/game_text.dart';
import '../../core/ui/pressable.dart';
import '../creatures/models/creature_instance.dart';
import '../creatures/widgets/creature_card.dart';

/// The "you got your first monster" moment (tutorial pro pass 2026-11-25).
///
/// Adopting the starter used to jump straight back to an empty, dimmed map —
/// the single biggest beat of a new player's first minute passed without any
/// visual reward (the fanfare is a sound only). This is the beat: the new
/// monster's card pops in, one line says what monsters are FOR (workforce and
/// army — the one fact the rest of the tutorial leans on), and a single gold
/// button carries on. Popping the card in with a small overshoot is the
/// "reward" animation; nothing else moves, so it never competes with the text.
Future<void> showStarterWelcome(BuildContext context, CreatureInstance monster) {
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
        child: uiCard(
          padding: const EdgeInsets.all(16),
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
                        color: UiPalette.accent,
                      ),
                    ),
                    const SizedBox(height: 6),
                    Text(
                      '${monster.displayName} joins you!',
                      style: Ui.title(size: 18).copyWith(color: UiPalette.text),
                    ),
                    const SizedBox(height: 8),
                    Text(
                      'Monsters are your workforce and your army — they '
                      'build, gather and fight for your settlement.',
                      style: Ui.label(
                        size: 12,
                      ).copyWith(color: UiPalette.textSoft, height: 1.3),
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
