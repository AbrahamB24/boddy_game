import 'package:flutter/material.dart' hide Text;

import '../../../core/theme/ui_kit.dart';
import '../../../core/theme/ui_theme.dart';
import '../../../core/theme/voxel_icons.dart';
import '../../../core/theme/voxel_kit.dart' show VoxelShape, Voxel, vr, blockBox;
import '../../../core/ui/game_text.dart';
import '../../../core/ui/pressable.dart';
import '../models/breeding_job.dart';
import '../models/creature_enums.dart';
import '../models/species_def.dart';
import '../services/creature_power.dart';
import 'card_scene.dart';
import 'rarity_frame.dart';

/// An egg as a TRADING CARD — the Bag's egg tile (user 2026-12-06: "mache mir
/// eine version mit der trading card"). Same card as the monsters'
/// [TradingCard]: a frame in the species' RARITY colours with its glow, the type
/// mosaic behind, the type emoji top left, crown + power top right, the name in
/// the dark band at the foot. Where the monster stands, the voxel egg in the
/// type's colour (assets/images/icons/egg_TYPE.webp) stands instead.
///
/// The thin bar under the name is the egg's GENE QUALITY: its power against
/// [quality]'s reference (the Bag passes the best egg it shows), so two eggs of
/// one bag rank at a glance. No bar when the egg has no frozen genes.
///
/// Not animated (no legendary shimmer): the Bag can hold dozens of these.
class EggTradingCard extends StatelessWidget {
  final BreedingJob job;
  final VoidCallback? onTap;

  /// The egg currently chosen — a gold outline around the card.
  final bool selected;

  /// 0..1, this egg's power relative to the best one in the list; null = no bar.
  final double? quality;

  const EggTradingCard({
    super.key,
    required this.job,
    this.onTap,
    this.selected = false,
    this.quality,
  });

  static const List<Shadow> _edge = [
    Shadow(color: Color(0xFF061219), offset: Offset(1, 0)),
    Shadow(color: Color(0xFF061219), offset: Offset(-1, 0)),
    Shadow(color: Color(0xFF061219), offset: Offset(0, 1)),
    Shadow(color: Color(0xFF061219), offset: Offset(0, -1)),
    Shadow(color: Color(0xAA000000), blurRadius: 3),
  ];

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, box) {
      final s = box.maxWidth.isFinite
          ? (box.maxWidth / 150).clamp(0.55, 1.3)
          : 1.0;
      return _card(s);
    },
  );

  Widget _card(double s) {
    final species = kSpeciesDefs[job.speciesId];
    final element = species?.element ?? CreatureElement.fire;
    final (light, mid, deep) = rarityFrameColors(species?.rarity);
    final legendary = species?.rarity == CreatureRarity.legendary;
    final shape = VoxelShape(notch: 3, light: Voxel.rim, smooth: true);
    final rim = (8 * s).clamp(6.0, 11.0);
    final power = job.hasChildGenes ? '${genePower(job.childBase)}' : '?';
    final q = job.hasChildGenes ? quality?.clamp(0.0, 1.0) : null;

    return Pressable(
      behavior: HitTestBehavior.opaque,
      onTap: onTap,
      child: Stack(
        clipBehavior: Clip.none,
        children: [
          Positioned.fill(
            child: Container(
              decoration: ShapeDecoration(
                shape: shape,
                gradient: LinearGradient(
                  begin: Alignment.topLeft,
                  end: Alignment.bottomRight,
                  colors: [light, mid, deep],
                  stops: const [0, 0.46, 1],
                ),
                shadows: [
                  BoxShadow(
                    color: mid.withValues(alpha: legendary ? 0.55 : 0.4),
                    blurRadius: 8,
                  ),
                  const BoxShadow(
                    color: Color(0x73000000),
                    offset: Offset(3, 3),
                  ),
                ],
              ),
              padding: EdgeInsets.all(rim),
              child: ClipRRect(
                clipBehavior: Clip.antiAlias,
                borderRadius: vr(4),
                child: DecoratedBox(
                  decoration: const BoxDecoration(color: Color(0xFF05161A)),
                  child: Stack(
                    fit: StackFit.expand,
                    children: [
                      Positioned.fill(
                        child: CardScene(
                          element: element,
                          speciesId: job.speciesId,
                        ),
                      ),
                      // The scene darkened behind the egg: a fire egg on a fire
                      // mosaic is the same orange on orange, and the shell
                      // vanished into it.
                      const Positioned.fill(
                        child: ColoredBox(color: Color(0x73000000)),
                      ),
                      // The egg, standing above the name band. Its own drop
                      // shadow is baked into the render's silhouette, so a
                      // plain image is enough.
                      Positioned(
                        left: 0,
                        right: 0,
                        top: 0,
                        bottom: 38 * s,
                        child: Padding(
                          padding: EdgeInsets.fromLTRB(
                            10 * s,
                            26 * s,
                            10 * s,
                            4 * s,
                          ),
                          child: Image.asset(
                            'assets/images/icons/egg_${element.name}.webp',
                            fit: BoxFit.contain,
                            alignment: Alignment.bottomCenter,
                            filterQuality: FilterQuality.medium,
                          ),
                        ),
                      ),
                      // Name (and gene quality) on a dark fade at the foot.
                      Positioned(
                        left: 0,
                        right: 0,
                        bottom: 0,
                        child: DecoratedBox(
                          decoration: const BoxDecoration(
                            gradient: LinearGradient(
                              begin: Alignment.topCenter,
                              end: Alignment.bottomCenter,
                              colors: [Color(0x00040E14), Color(0xF2040E14)],
                              stops: [0, 0.4],
                            ),
                          ),
                          child: Padding(
                            padding: EdgeInsets.fromLTRB(
                              8 * s,
                              16 * s,
                              8 * s,
                              6 * s,
                            ),
                            child: Column(
                              mainAxisSize: MainAxisSize.min,
                              crossAxisAlignment: CrossAxisAlignment.stretch,
                              children: [
                                FittedBox(
                                  fit: BoxFit.scaleDown,
                                  alignment: Alignment.centerLeft,
                                  child: Text(
                                    species?.name ?? job.speciesId,
                                    maxLines: 1,
                                    style: Ui.title(size: 17 * s).copyWith(
                                      color: Colors.white,
                                      shadows: _edge,
                                    ),
                                  ),
                                ),
                                if (q != null) ...[
                                  SizedBox(height: 3 * s),
                                  _QualityBar(
                                    value: q,
                                    color: element.color,
                                    height: 5 * s,
                                  ),
                                ],
                              ],
                            ),
                          ),
                        ),
                      ),
                      // The type, bare, top left.
                      Positioned(
                        left: 7 * s,
                        top: 6 * s,
                        child: Text(
                          element.emoji,
                          style: TextStyle(fontSize: 22 * s),
                        ),
                      ),
                      // The power, large, top right.
                      Positioned(
                        right: 7 * s,
                        top: 3 * s,
                        child: Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            GameIcon('crown', size: 15 * s),
                            SizedBox(width: 3 * s),
                            Text(
                              power,
                              style: Ui.value(size: 22 * s).copyWith(
                                color: const Color(0xFFFFD45A),
                                shadows: _edge,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
          if (selected)
            Positioned(
              left: -4,
              right: -4,
              top: -4,
              bottom: -4,
              child: IgnorePointer(
                child: DecoratedBox(
                  decoration: blockBox(
                    border: Border.all(color: UiPalette.gold, width: 3),
                    borderRadius: vr(6),
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }
}

/// The gene-quality bar: a dark trough with a type-coloured fill, cut into
/// blocks like the monster cards' HP bar.
class _QualityBar extends StatelessWidget {
  final double value;
  final Color color;
  final double height;

  const _QualityBar({
    required this.value,
    required this.color,
    required this.height,
  });

  @override
  Widget build(BuildContext context) => SizedBox(
    height: height,
    child: DecoratedBox(
      decoration: const BoxDecoration(color: Color(0xFF0B1A20)),
      child: FractionallySizedBox(
        alignment: Alignment.centerLeft,
        widthFactor: value,
        child: ColoredBox(color: color),
      ),
    ),
  );
}
