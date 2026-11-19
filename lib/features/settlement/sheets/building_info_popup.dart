import 'package:flutter/material.dart' hide Text;

import '../../../core/theme/ui_kit.dart';
import '../../../core/theme/ui_theme.dart';
import '../data/building_definitions.dart';
import '../models/placed_building.dart';
import '../widgets/building_icon.dart';
import '../../../core/ui/game_text.dart';

/// A minimal, DISPLAY-ONLY building popup for the read-only "visit a
/// friend's city" screen — modelled on creature_detail_screen.dart's
/// `previewCreature`/`_isPreview` pattern: a plain data snapshot in, no
/// action footer out. Deliberately NOT `building_detail_dialog.dart` (2440
/// lines, tightly wired to the live, mutable SettlementController for pause/
/// upgrade/manage-workers/etc.) — retrofitting a read-only flag through that
/// file would be threading a needle through code built for the opposite job.
///
/// Wears the building dialog's template (user 2026-09-18, Holz palette 2026-09-19): a cream card, brown
/// ink, a gold Close button.
Future<void> showBuildingInfoPopup(
  BuildContext context,
  PlacedBuilding building,
  BuildingDef def,
) => showDialog<void>(
  context: context,
  barrierColor: UiPalette.dim,
  builder: (_) => Dialog(
    backgroundColor: Colors.transparent,
    elevation: 0,
    child: SizedBox(
      width: 280,
      child: uiCard(
        padding: const EdgeInsets.all(18),
        corner: const KitCloseButton(),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            BuildingIcon(imageUrl: def.imageUrl, defId: def.id, size: 96),
            const SizedBox(height: 8),
            Text(
              def.name,
              style: Ui.title(size: 16).copyWith(color: UiPalette.text),
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: 4),
            Text(
              building.isComplete
                  ? 'Level ${building.level}'
                  : 'Under construction',
              style: Ui.label(size: 12).copyWith(color: UiPalette.textSoft),
            ),
            if (building.isComplete && building.isPaused) ...[
              const SizedBox(height: 4),
              Text(
                'Paused',
                style: Ui.label(size: 11).copyWith(color: UiPalette.warn),
              ),
            ],
            if (def.population > 0) ...[
              const SizedBox(height: 6),
              Text(
                'Shelters ${def.population} monsters',
                style: Ui.dim(size: 11).copyWith(color: UiPalette.textSoft),
              ),
            ],
          ],
        ),
      ),
    ),
  ),
);
