import 'package:flutter/material.dart' hide Text;

import '../../core/theme/ui_kit.dart';
import '../../core/theme/ui_theme.dart';
import '../../core/theme/voxel_icons.dart';
import '../../core/ui/game_text.dart';
import 'guild_service.dart';
import '../../core/theme/voxel_kit.dart';

/// THE GUILD BONUS, WHERE IT ACTS (user 2026-12-26: "den Bonus der Gilde in den
/// entsprechenden Menüs anzeigen … alles ersichtlich"). One small plate that
/// says how much the guild adds to [what] ('wood', 'build speed', 'battle XP'),
/// and [extra] for the amount it comes to. Nothing outside a guild.
///
/// The bonus acts on wood and stone production, build speed and battle XP —
/// not on storage, goods or gold.
class GuildBonusChip extends StatelessWidget {
  final String what;
  final String? extra;
  const GuildBonusChip(this.what, {super.key, this.extra});

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: GuildMembership.instance,
    builder: (context, _) {
      final g = GuildMembership.instance;
      if (!g.inGuild) return const SizedBox.shrink();
      final pct = (g.bonus * 100).round();
      return Container(
        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
        decoration: blockBox(
          color: UiPalette.gold.withValues(alpha: 0.18),
          border: Border.all(color: UiPalette.gold, width: 1.5),
          borderRadius: BorderRadius.circular(6),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            const GameIcon('guild', size: 14),
            const SizedBox(width: 5),
            Flexible(
              child: Text(
                'Guild +$pct % $what${extra == null ? '' : ' · $extra'}',
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: Ui.label(size: 11).copyWith(color: UiPalette.text),
              ),
            ),
          ],
        ),
      );
    },
  );
}
