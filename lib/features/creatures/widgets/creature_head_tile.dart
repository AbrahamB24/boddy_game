import 'package:flutter/material.dart' hide Text;

import '../../../core/theme/cream_kit.dart' show CreamPalette;
import '../../../core/theme/voxel_kit.dart'
    show Voxel, VoxelBackdrop, VoxelBar, VoxelShape, vr;
import '../../../core/ui/game_text.dart';
import 'creature_family.dart' show CreatureFace, CreatureFigure, creatureHpColor;
import 'rarity_frame.dart';

/// THE SMALLEST MONSTER TILE (user 2026-11-18, design 52 "Kopfbild" and 53
/// "Rundenleiste"): a square with the rarity frame, the type's block tiles, the
/// monster big and standing on the lower edge. Nothing else unless asked:
///
///  * [corner] replaces the type glyph in the top left — a building seat puts the
///    value its post needs there (the type is not what matters in a building);
///  * [showHp] draws the health bar INSIDE the tile along its foot — the battle's
///    turn order, where it is wanted; elsewhere the tile stays bare;
///  * [sideColor] is the stripe under the tile (mine / the enemy's) and [glow]
///    the gold shine of the one whose turn it is.
class CreatureHeadTile extends StatelessWidget {
  final CreatureFace face;
  final double size;
  final Widget? corner;
  final bool showHp;
  final Color? sideColor;
  final bool glow;

  const CreatureHeadTile({
    super.key,
    required this.face,
    this.size = 44,
    this.corner,
    this.showHp = false,
    this.sideColor,
    this.glow = false,
  });

  @override
  Widget build(BuildContext context) {
    final rim = (size * 0.07).clamp(2.0, 4.0);
    final hpH = (size * 0.075).clamp(3.0, 5.0);
    return SizedBox(
      width: size,
      height: size,
      child: Stack(
        clipBehavior: Clip.none,
        children: [
          Positioned.fill(
            child: DecoratedBox(
              decoration: ShapeDecoration(
                shape: VoxelShape(
                  notch: size < 40 ? 1 : 2,
                  light: Voxel.rim,
                ),
                gradient: rarityFrameGradient(face.rarity),
                shadows: [
                  if (glow)
                    BoxShadow(
                      color: CreamPalette.gold.withValues(alpha: 0.85),
                      blurRadius: 9,
                    ),
                  const BoxShadow(
                    color: Color(0x73000000),
                    offset: Offset(2, 2),
                  ),
                ],
              ),
              child: Padding(
                padding: EdgeInsets.all(rim),
                child: ClipRRect(
                  borderRadius: vr(2),
                  child: DecoratedBox(
                    decoration: const BoxDecoration(color: Color(0xFF05161A)),
                    child: Stack(
                      fit: StackFit.expand,
                      children: [
                        Positioned.fill(
                          child: VoxelBackdrop(
                            color: face.element.color,
                            vignette: 0.7,
                            darken: 0.22,
                            cell: (size * 0.26).clamp(8.0, 18.0),
                          ),
                        ),
                        Positioned.fill(
                          child: IgnorePointer(
                            child: Opacity(
                              opacity: face.ko ? 0.35 : 1,
                              child: Transform.scale(
                                scale: 1.55,
                                alignment: Alignment.bottomCenter,
                                child: FractionalTranslation(
                                  translation: const Offset(0, 0.13),
                                  child: CreatureFigure(
                                    imageUrl: face.imageUrl,
                                    element: face.element,
                                    decodeSize: size * 1.6,
                                    tight: true,
                                  ),
                                ),
                              ),
                            ),
                          ),
                        ),
                        if (showHp)
                          Positioned(
                            left: 0,
                            right: 0,
                            bottom: 0,
                            child: DecoratedBox(
                              decoration: const BoxDecoration(
                                gradient: LinearGradient(
                                  begin: Alignment.topCenter,
                                  end: Alignment.bottomCenter,
                                  colors: [
                                    Color(0x00040E14),
                                    Color(0xE6040E14),
                                  ],
                                ),
                              ),
                              child: Padding(
                                padding: EdgeInsets.fromLTRB(1, 6, 1, 1),
                                child: VoxelBar(
                                  value: face.hp,
                                  color: creatureHpColor(face.hp),
                                  height: hpH,
                                  block: 4,
                                  onDark: true,
                                ),
                              ),
                            ),
                          ),
                        Positioned(
                          left: 2,
                          top: 1,
                          child:
                              corner ??
                              Text(
                                face.element.emoji,
                                style: TextStyle(fontSize: size * 0.26),
                              ),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            ),
          ),
          if (sideColor != null)
            Positioned(
              left: 2,
              right: 2,
              bottom: -3,
              height: 3,
              child: ColoredBox(color: sideColor!),
            ),
        ],
      ),
    );
  }
}

/// The outlined white number a corner chip prints on a tile: legible on any
/// type colour without a plate behind it.
const List<Shadow> kTileTextEdge = [
  Shadow(color: Color(0xFF061219), offset: Offset(1, 0)),
  Shadow(color: Color(0xFF061219), offset: Offset(-1, 0)),
  Shadow(color: Color(0xFF061219), offset: Offset(0, 1)),
  Shadow(color: Color(0xFF061219), offset: Offset(0, -1)),
];
