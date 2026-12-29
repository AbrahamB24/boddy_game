import 'package:flutter/material.dart' hide Text;
import '../../../core/theme/ui_kit.dart';
import '../../../core/theme/ui_theme.dart';
import '../../../core/theme/voxel_kit.dart' show Voxel, blockBox;
import '../../../core/ui/game_text.dart';
import '../../../core/ui/motion.dart';
import '../../../core/ui/pressable.dart';

/// The one compact tile for a building or a resource (user 2026-12-05, mock-up
/// 6 of ten): the picture stands out over the top edge of a slim plate, the
/// plate carries the name and one line of figures, and the level sits in the
/// plate's top-right corner as a gold badge.
///
/// Height follows the content, so a bar or any other [footer] can sit below
/// the figures without a fixed height to outgrow.
class PopTile extends StatelessWidget {
  /// The picture — a [BuildingIcon], a glyph. Drawn [artSize] square.
  final Widget art;
  final double artSize;
  final String name;

  /// The line under the name (the rate, the stock, "+300").
  final String line;
  final Color lineColor;

  /// Replaces [line] with any widget (e.g. two figures side by side).
  final Widget? lineWidget;

  /// Shown as a gold badge in the top-right corner of the plate; null = none.
  final String? badge;

  /// Greys the badge (a building that is building or paused).
  final bool badgeOff;
  final Widget? footer;

  /// The chosen one wears a gold rim (the Bag's drawers).
  final bool selected;
  final double? width;
  final VoidCallback? onTap;

  /// Font size of the name (the compact default suits dense grids).
  final double nameSize;

  const PopTile({
    super.key,
    required this.art,
    required this.name,
    required this.line,
    this.artSize = 56,
    this.lineColor = UiPalette.textSoft,
    this.lineWidget,
    this.badge,
    this.badgeOff = false,
    this.footer,
    this.selected = false,
    this.width,
    this.onTap,
    this.nameSize = 11,
  });

  @override
  Widget build(BuildContext context) {
    // Half the picture hangs over the plate's top edge.
    final over = artSize / 2;
    final body = SizedBox(
      width: width,
      child: Stack(
        clipBehavior: Clip.none,
        children: [
          Padding(
            padding: EdgeInsets.only(top: over),
            child: Container(
              width: double.infinity,
              padding: EdgeInsets.fromLTRB(4, over + 3, 4, 5),
              decoration: raisedTile(
                radius: 10,
                edge: selected ? UiPalette.gold : null,
                lines: selected ? 2 : 1,
              ),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(
                    name,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: Ui.label(
                      size: nameSize,
                    ).copyWith(color: UiPalette.text, fontWeight: FontWeight.w400),
                  ),
                  lineWidget ??
                      Text(
                        line,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: Ui.value(size: 12).copyWith(color: lineColor),
                      ),
                  if (footer != null) ...[const SizedBox(height: 3), footer!],
                ],
              ),
            ),
          ),
          if (badge != null)
            Positioned(
              right: 5,
              top: over + 5,
              child: Container(
                padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 1),
                decoration: blockBox(
                  color: badgeOff ? UiPalette.textFaint : UiPalette.gold,
                  border: Border.all(color: Voxel.outline, width: 1.5),
                ),
                child: Text(
                  badge!,
                  style: Ui.label(size: 10).copyWith(color: UiPalette.ink),
                ),
              ),
            ),
          Positioned(
            left: 0,
            right: 0,
            top: 0,
            child: Center(
              child: SizedBox(width: artSize, height: artSize, child: art),
            ),
          ),
        ],
      ),
    );
    // Fades in and rises a little when it first appears (motion kit).
    if (onTap == null) return FxAppear(child: body);
    return FxAppear(
      child: Pressable(
        behavior: HitTestBehavior.opaque,
        onTap: onTap,
        child: body,
      ),
    );
  }
}
