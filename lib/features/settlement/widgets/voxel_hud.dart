import 'package:flutter/material.dart';
import '../../../core/theme/ui_kit.dart';

import '../../../core/theme/ui_art.dart';
import '../../../core/theme/voxel_icons.dart' show PixelIcon;
import '../../../core/theme/voxel_kit.dart';
import '../../../core/ui/pressable.dart';

/// THE SETTLEMENT HUD IN THE VOXEL KIT (user 2026-11-08, "Voxel-Block mit
/// Pixel-Icons"): the same stepped corners, dark outline, lit top edge, hard
/// offset shadow, flat fills and block bars as the monster detail screen, so the
/// map's chrome and that screen read as one app.
abstract final class VoxelHud {
  /// The one plate colour every cell shares, and the deeper one behind the
  /// energy block.
  /// The lit rim: the loading bar's blue (3FD0D0), translucent so it stays
  /// close to the plate.
  static const Color rim = Voxel.rim;

  /// The loading screen's blue, pushed harder: a bright teal top falling to
  /// near-black navy.
  static const LinearGradient gradient = LinearGradient(
    begin: Alignment.topCenter,
    end: Alignment.bottomCenter,
    colors: [Color(0xFF855040), Color(0xFF6A3D30), Color(0xFF46261D)],
    stops: [0.0, 0.5, 1.0],
  );

  /// The BUTTONS' plate (user 2026-11-30: "Buttons im Rot der Dachziegel"): the
  /// roof tiles of the buildings ([Fachwerk.tile] family), lit at the top and
  /// falling to the dark tile. The resource bar keeps the teal [gradient].
  static const LinearGradient tileGradient = LinearGradient(
    begin: Alignment.topCenter,
    end: Alignment.bottomCenter,
    colors: [Color(0xFFDC7A3E), Color(0xFFC9622E), Color(0xFF8E3B1C)],
    stops: [0.0, 0.5, 1.0],
  );
  static const Color tileRim = Color(0x99F0A468);

  static const Color plate = Color(0xFF6A3D30);
  static const Color plateDeep = Color(0xFF532E23);

  /// Text on the plates: bright ink, a quieter weight, and the two states.
  static const Color ink = Color(0xFFF5F0EB);
  static const Color inkSoft = Color(0xFFCDC2B6);
  static const Color warn = Color(0xFFFF8A5C);
  static const Color good = Color(0xFF4AE08F);

  /// A pixel glyph from assets/images/ui_px/, drawn [size] logical px on its
  /// longer side and never smoothed.
  static Widget px(String name, double size) => Image.asset(
    UiArt.px(name),
    width: size,
    height: size,
    fit: BoxFit.contain,
    filterQuality: FilterQuality.none,
    isAntiAlias: false,
    gaplessPlayback: true,
  );

  /// The colour of a resource's stock bar (the store's fill under its figure).
  static Color stockColor(String resourceId) => switch (resourceId) {
    'wood' => const Color(0xFFD8A060),
    'stone' => const Color(0xFFCCC3B9),
    'fish' => const Color(0xFF7FC8E8),
    'gold' => const Color(0xFFFFD96A),
    'housing' => const Color(0xFFC9A0E8),
    _ => const Color(0xFFCDBCA8),
  };
}

/// One block of the HUD: a stepped plate with the kit's outline and a hard
/// shadow. Tappable when [onTap] is given.
class VoxelCell extends StatelessWidget {
  final Widget child;
  final VoidCallback? onTap;

  /// A flat fill, or null for the loading screen's blue gradient
  /// ([kMenuGround], user 2026-11-09: "Farbverlauf vom Ladescreen inkl. der
  /// Farbe übernehmen").
  final Color? color;
  final EdgeInsetsGeometry padding;
  final int notch;

  /// A BUTTON: the roof-tile red instead of the teal of the info cells.
  final bool tile;

  const VoxelCell({
    super.key,
    required this.child,
    this.onTap,
    this.color,
    this.padding = const EdgeInsets.symmetric(horizontal: 6, vertical: 5),
    this.notch = 2,
    this.tile = false,
  });

  @override
  Widget build(BuildContext context) {
    final block = DecoratedBox(
      decoration: ShapeDecoration(
        color: color,
        gradient: color == null
            ? (tile ? VoxelHud.tileGradient : VoxelHud.gradient)
            : null,
        shape: VoxelShape(
          notch: notch,
          light: tile ? VoxelHud.tileRim : VoxelHud.rim,
          shade: color != null,
        ),
        shadows: voxelDrop(depth: 2),
      ),
      child: Padding(padding: padding, child: child),
    );
    return onTap == null ? block : Pressable(onTap: onTap, child: block);
  }
}

/// ENERGY, THE BIGGEST THING ON THE BAR (user 2026-11-08): a big percentage and
/// a wide block bar in the middle, the time it will last on the right and the
/// treasure chest only a small button on the corner.
class VoxelEnergyBlock extends StatelessWidget {
  /// The pool in percent, 0..[maxPercent].
  final double percent;
  final double maxPercent;

  /// "2 h 54 min" — how long the pool lasts at the steady drain.
  final String timeLeft;
  final VoidCallback onTap;

  const VoxelEnergyBlock({
    super.key,
    required this.percent,
    required this.maxPercent,
    required this.timeLeft,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    final over = percent > 100;
    // A small phone has no room for the word: the battery already says it.
    const bar = Color(0xFFFFD96A); // always gold (user 2026-11-17)
    return Stack(
      clipBehavior: Clip.none,
      children: [
        Semantics(
          label: 'Energy',
          button: true,
          child: VoxelCell(
            onTap: onTap,
            padding: const EdgeInsets.fromLTRB(8, 4, 8, 5),
            child: Row(
              children: [
                // The glossy battery picture did not fit the pixel UI (user
                // 2026-11-30): the pixel bolt, like every other cell's glyph.
                const PixelIcon(Icons.bolt, size: 30, color: bar),
                const SizedBox(width: 6),
                Expanded(
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        crossAxisAlignment: CrossAxisAlignment.baseline,
                        textBaseline: TextBaseline.alphabetic,
                        children: [
                          Text(
                            '${percent.round()}%',
                            style: Voxel.text(
                              size: 22,
                              color: over ? bar : UiPalette.text,
                            ).copyWith(height: 1.0),
                          ),
                          const SizedBox(width: 8),
                          // Gives way on a small phone (667 px: it ran 2 px
                          // into "23 h left"); the figure and time matter more.
                          // (The word "Energy" is gone: the bolt says it, and the
                          // box now matches the cells beside it, user 2026-11-30.)
                          // "left" now stands in the top row, next to the time
                          // (user 2026-11-17), the bar runs full width below.
                          const Spacer(),
                          // An empty pool said "— left" (UX pass 2026-11-25):
                          // it now says so in words, in the warning colour,
                          // since this is the state that slows everything.
                          if (percent < 0.5)
                            const SizedBox.shrink()
                          else ...[
                            Text(
                              timeLeft,
                              style: Voxel.text(
                                size: 16,
                                color: UiPalette.text,
                              ),
                            ),
                            const SizedBox(width: 5),
                            Text(
                              'left',
                              style: Voxel.text(
                                size: 13,
                                color: UiPalette.textSoft,
                              ),
                            ),
                          ],
                        ],
                      ),
                      const SizedBox(height: 1),
                      VoxelBar(
                        value: percent / maxPercent,
                        color: bar,
                        height: 10,
                        block: 7,
                        onDark: true,
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }
}
