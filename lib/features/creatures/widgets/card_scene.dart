import 'package:flutter/material.dart';

import '../../../core/theme/game_icon_data.dart' show kGameIconKeys;
import '../../../core/theme/voxel_icons.dart' show gameIconAsset;
import '../models/creature_enums.dart';

/// The picture behind a monster on its trading card: the TYPE MOSAIC (user
/// 2026-12-01, design 2 of ten): a glow in the type's colour, dissolving at the
/// foot into square voxel tiles, light and dark. Replaces the baked scene
/// pictures (assets/images/cards/bg_*.webp, no longer read).
class CardScene extends StatelessWidget {
  final CreatureElement element;
  final String? speciesId;

  const CardScene({super.key, required this.element, this.speciesId});

  /// The mosaic itself has nothing to decode. What a card (and every other
  /// screen) does draw is the game's pixel icons: the Monsters screen's first
  /// open loaded 13 of them (crown, gender, type, filter …) while it was
  /// building (performance round 9). All 167 small icons, decoded once in the
  /// loading screen: ~1.8 MB in all (24 px art), so phones load them too.
  /// The voxel egg is left out — it is decoded per size (`cacheWidth`).
  ///
  /// Same provider as [GameIcon]'s `Image.asset` (no cacheWidth → a plain
  /// [AssetImage]), so the ImageCache key matches.
  static Future<void> precache(BuildContext context) => Future.wait([
    for (final key in kGameIconKeys)
      if (key != 'egg')
        precacheImage(
          AssetImage(gameIconAsset(key)),
          context,
          onError: (_, _) {},
        ),
  ]);

  @override
  Widget build(BuildContext context) =>
      CustomPaint(painter: _MosaicPainter(element.color), size: Size.infinite);
}

class _MosaicPainter extends CustomPainter {
  final Color base;
  _MosaicPainter(this.base);

  @override
  void paint(Canvas canvas, Size size) {
    if (size.isEmpty) return;
    final hsl = HSLColor.fromColor(base);
    final light = hsl
        .withLightness((hsl.lightness + 0.28).clamp(0.0, 0.92))
        .toColor();
    final deep = hsl
        .withLightness((hsl.lightness * 0.32).clamp(0.0, 1.0))
        .toColor();
    final rect = Offset.zero & size;
    canvas.drawRect(
      rect,
      Paint()
        ..shader = RadialGradient(
          center: const Alignment(0, -0.2),
          radius: 0.95,
          colors: [light, base, deep],
          stops: const [0, 0.55, 1],
        ).createShader(rect),
    );
    // The tiles: a checker of light and dark squares that fades out toward
    // the foot of the picture (the foot is covered by the name band anyway).
    final cell = size.width / 9;
    final fadeEnd = size.height * 0.85;
    final p = Paint();
    for (var row = 0; row * cell < fadeEnd; row++) {
      final y = row * cell;
      final a = (1 - (y + cell / 2) / fadeEnd).clamp(0.0, 1.0);
      for (var col = 0; col * cell < size.width; col++) {
        final lightTile = (row + col).isEven;
        p.color = (lightTile ? Colors.white : Colors.black).withValues(
          alpha: 0.14 * a,
        );
        canvas.drawRect(Rect.fromLTWH(col * cell, y, cell, cell), p);
      }
    }
  }

  @override
  bool shouldRepaint(_MosaicPainter old) => old.base != base;
}
