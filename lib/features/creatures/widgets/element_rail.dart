import 'package:flutter/material.dart' hide Text;

import '../../../core/theme/ui_kit.dart';
import '../../../core/theme/voxel_icons.dart';
import '../../../core/ui/pressable.dart';
import '../models/creature_enums.dart';
import 'picker_stage.dart' show pickerElementIconKey;

/// The type filter as a rail of pixel-icon buttons down the LEFT edge — the one
/// look every list page wears (Monsters, Hatchery). Several types can be on at
/// once; none on = everything shows. Never scrolls: the eight buttons share
/// whatever height there is, the icons shrinking with them.
class ElementRail extends StatelessWidget {
  final Set<CreatureElement> selected;
  final ValueChanged<CreatureElement> onToggle;

  const ElementRail({
    super.key,
    required this.selected,
    required this.onToggle,
  });

  @override
  Widget build(BuildContext context) {
    final elements = [
      for (final e in CreatureElement.values)
        if (e != CreatureElement.neutral) e,
    ];
    return LayoutBuilder(
      builder: (context, box) {
        const gap = 4.0;
        final n = elements.length;
        // Too low for one column of usable buttons (a 320-px phone): two
        // columns, so a button stays at least 24 px instead of running off
        // the rail onto the cards below it (UI pass 2026-12-24).
        final oneCol = (box.maxHeight - gap * (n - 1)) / n;
        final cols = oneCol < 26 ? 2 : 1;
        final rows = (n / cols).ceil();
        final side = ((box.maxHeight - gap * (rows - 1)) / rows).clamp(
          cols == 1 ? 22.0 : 18.0,
          40.0,
        );
        final icon = side >= 34 ? 24.0 : 16.0;
        Widget button(CreatureElement e) => Tooltip(
                message: e.label,
                child: Pressable(
                  onTap: () => onToggle(e),
                  child: Container(
                    width: side + 4,
                    height: side,
                    alignment: Alignment.center,
                    // The kit's stepped plate: gold while this type is on.
                    decoration: selected.contains(e)
                        ? selectedTab()
                        : menuButton(),
                    child: GameIcon(
                      pickerElementIconKey(e),
                      size: icon,
                    ),
                  ),
                ),
              );
        // Flush with the left edge of the page — the same line as the title
        // and the incubator cards under it (user 2026-12-06).
        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisAlignment: MainAxisAlignment.start,
          children: [
            for (var r = 0; r < rows; r++) ...[
              if (r > 0) const SizedBox(height: gap),
              Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  for (var c = 0; c < cols && r * cols + c < n; c++) ...[
                    if (c > 0) const SizedBox(width: gap),
                    button(elements[r * cols + c]),
                  ],
                ],
              ),
            ],
          ],
        );
      },
    );
  }
}
