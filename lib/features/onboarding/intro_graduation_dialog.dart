import 'package:flutter/material.dart' hide Text;

import '../../core/theme/ui_kit.dart';
import '../../core/theme/ui_theme.dart';
import '../../core/ui/game_text.dart';
import '../../core/theme/kit_buttons.dart';

/// The tutorial's closing beat (pro pass 2026-11-25). The chain used to end
/// with a line in an event log nobody opens — one moment the player was being
/// led by the hand, the next the guide card was simply gone and nothing said
/// what to do. This says the guided start is over and names the next goals.
Future<void> showIntroGraduation(BuildContext context) => showDialog<void>(
  context: context,
  barrierColor: UiPalette.dim,
  barrierDismissible: false,
  // No Dialog wrapper: its Material/padding drew a glass rectangle around the
  // card (user 2026-12-12). A bare transparent Material is just the card.
  builder: (ctx) => Material(
    type: MaterialType.transparency,
    child: Padding(
      padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 12),
      child: IntroGraduationCard(onDone: () => Navigator.pop(ctx)),
    ),
  ),
);

class IntroGraduationCard extends StatelessWidget {
  final VoidCallback onDone;

  const IntroGraduationCard({super.key, required this.onDone});

  static const goals = <(String, String)>[
    (
      'Grow your settlement',
      'Build resource buildings from the Build menu and station monsters '
          'in them.',
    ),
    (
      'Keep climbing',
      'The next battles on the map are tougher — and pay better.',
    ),
    ('Catch more monsters', 'Send hunts from Expedition to grow your team.'),
  ];

  @override
  Widget build(BuildContext context) => Center(
    child: ConstrainedBox(
      constraints: const BoxConstraints(maxWidth: 440),
      child: uiCard(
        padding: const EdgeInsets.all(18),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'GUIDED START COMPLETE',
              style: Ui.label(
                size: 11,
              ).copyWith(letterSpacing: 1.1, color: UiPalette.accent),
            ),
            const SizedBox(height: 6),
            Text(
              "You're on your own now!",
              style: Ui.title(size: 18).copyWith(color: UiPalette.text),
            ),
            const SizedBox(height: 10),
            // The goals scroll on a low phone; the button stays pinned (UI
            // pass 2026-12-24: it was pushed off a 568x320 screen).
            Flexible(
              child: SingleChildScrollView(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    for (final g in goals) ...[
                      Text(
                        g.$1,
                        style: Ui.title(size: 12).copyWith(color: UiPalette.text),
                      ),
                      const SizedBox(height: 2),
                      Text(
                        g.$2,
                        style: Ui.label(
                          size: 12,
                        ).copyWith(color: UiPalette.textSoft, height: 1.3),
                      ),
                      const SizedBox(height: 8),
                    ],
                  ],
                ),
              ),
            ),
            const SizedBox(height: 6),
            GoldButton("Let's build", expand: true, onTap: onDone),
          ],
        ),
      ),
    ),
  );
}
