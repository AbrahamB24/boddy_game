import 'dart:math' as math;

import 'package:flutter/material.dart' hide Text;

import '../../../core/theme/ui_kit.dart';
import '../../../core/theme/ui_theme.dart';
import '../../../core/theme/voxel_icons.dart';
import '../../../core/theme/voxel_kit.dart'
    show VoxelBar, VoxelShape, Voxel, vr;
import '../../../core/ui/game_text.dart';
import '../../../core/ui/pressable.dart';
import '../models/creature_enums.dart';
import '../models/creature_instance.dart';
import '../services/creature_power.dart';
import '../../common/widgets/monster_tile_grid.dart' show kMonsterTileAspect;
import 'creature_card.dart' show TileValue;
import 'creature_family.dart' show CreatureFigure, creatureHpColor;
import 'creature_sprite.dart';
import 'card_scene.dart';
import 'rarity_frame.dart';

/// A monster as a TRADING CARD — the card of the Monsters library (user
/// 2026-11-10; extracted 2026-11-15 so Battle Prep can use it too): steel frame
/// tinted by the type, the monster on block tiles in its colour, level and
/// gender on the picture, a dark band with name, rarity and power, the blocky HP
/// bar. Fills whatever box it is given (aspect ≈ 0.7).
class TradingCard extends StatelessWidget {
  final CreatureInstance? creature;
  final VoidCallback? onTap;

  /// The health bar. null = only where it is relevant: the monster is hurt,
  /// knocked out or being treated. Fights and team screens say true, screens
  /// where health does not matter (breeding, catching, work) say false.
  final bool? showHp;

  /// Up to three extra figures (the stat a post reads, a breeding parent's
  /// level-1 power), as flags down the picture's right edge.
  final List<TileValue> extras;

  /// Show the level AND the power worked out AT this level (Breeding).
  final int? atLevel;

  /// Thin gold XP line above the HP bar.
  final bool showXp;

  /// Undiscovered species (Bestiary): dark card, black silhouette, "???".
  final bool shrouded;
  final String? shroudImageUrl;

  const TradingCard(
    CreatureInstance this.creature, {
    super.key,
    this.onTap,
    this.showHp,
    this.extras = const [],
    this.atLevel,
    this.showXp = false,
  }) : shrouded = false,
       shroudImageUrl = null;

  const TradingCard.shrouded({super.key, this.shroudImageUrl, this.onTap})
    : shrouded = true,
      creature = null,
      showHp = false,
      extras = const [],
      atLevel = null,
      showXp = false;

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, box) {
      final s = box.maxWidth.isFinite
          ? (box.maxWidth / 150).clamp(0.55, 1.3)
          : 1.0;
      // The card fills its box; a box with no height of its own (a tile in a
      // Wrap or a Column inside a scroll view, e.g. PickerStage's card strip)
      // gets the grid tile's shape instead of an infinite Stack, which threw
      // "A Stack requires bounded constraints" and blanked the whole picker.
      if (!box.maxHeight.isFinite) {
        return AspectRatio(aspectRatio: kMonsterTileAspect, child: _card(s));
      }
      return _card(s);
    },
  );

  /// THE FRAME SHOWS THE RARITY (user 2026-11-18, design 35 of the mock-ups): one
  /// thin frame in the rarity's colour with a glow, the type colour and its
  /// tiles behind a BIG monster that may sink behind the rim, type + gender
  /// stacked top left, the power large top right, the name large at the foot.
  /// Legendary cards carry a slow shimmer on top.
  static const List<Shadow> _edge = [
    Shadow(color: Color(0xFF061219), offset: Offset(1, 0)),
    Shadow(color: Color(0xFF061219), offset: Offset(-1, 0)),
    Shadow(color: Color(0xFF061219), offset: Offset(0, 1)),
    Shadow(color: Color(0xFF061219), offset: Offset(0, -1)),
    Shadow(color: Color(0xAA000000), blurRadius: 3),
  ];

  Widget _card(double s) {
    final c = creature;
    if (c == null) return _shroudedCard();
    final rarity = c.species?.rarity;
    final (light, mid, deep) = rarityFrameColors(rarity);
    final legendary = rarity == CreatureRarity.legendary;
    final element = c.species?.element ?? CreatureElement.fire;
    final ko = c.isKo;
    final hp = c.maxHp <= 0 ? 0.0 : (c.hp / c.maxHp).clamp(0.0, 1.0);
    final cap = xpToNextLevel(c.level);
    final xp = (showXp && cap > 0) ? (c.xp / cap).clamp(0.0, 1.0) : 0.0;
    final hpOn = showHp ?? (c.hp < c.maxHp || ko || c.isHealing);
    final power = atLevel == null ? totalPower(c) : powerAtLevel(c, atLevel!);
    final shape = VoxelShape(notch: 3, light: Voxel.rim, smooth: true);
    final rim = (8 * s).clamp(6.0, 11.0);
    return Pressable(
      behavior: HitTestBehavior.opaque,
      onTap: onTap,
      child: Stack(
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
                  // The rarity's glow, then the hard slab of shadow.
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
                          speciesId: c.speciesId,
                        ),
                      ),
                      // BIG, standing on the bottom edge and sinking a little
                      // behind it.
                      Positioned.fill(
                        child: Opacity(
                          opacity: ko ? 0.35 : 1,
                          child: Transform.scale(
                            // Bigger (user 2026-12-01), still standing on the
                            // bottom edge.
                            scale: 1.55,
                            alignment: Alignment.bottomCenter,
                            child: FractionalTranslation(
                              translation: const Offset(0, 0.12),
                              child: CreatureFigure(
                                imageUrl: c.imageUrl,
                                element: element,
                                tight: true,
                              ),
                            ),
                          ),
                        ),
                      ),
                      // Name and bars on a dark fade at the foot.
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
                              18 * s,
                              8 * s,
                              (hpOn || xp > 0 ? 5 : 7) * s,
                            ),
                            child: Column(
                              mainAxisSize: MainAxisSize.min,
                              crossAxisAlignment: CrossAxisAlignment.stretch,
                              children: [
                                // The name in the dark band just above the
                                // bars, the gender beside it.
                                Row(
                                  children: [
                                    Expanded(
                                      child: FittedBox(
                                        fit: BoxFit.scaleDown,
                                        alignment: Alignment.centerLeft,
                                        child: Text(
                                          c.displayName,
                                          maxLines: 1,
                                          style: Ui.title(size: 19 * s)
                                              .copyWith(
                                                color: Colors.white,
                                                shadows: _edge,
                                              ),
                                        ),
                                      ),
                                    ),
                                    SizedBox(width: 4 * s),
                                    GameIcon(
                                      c.gender == CreatureGender.male
                                          ? 'male'
                                          : 'female',
                                      size: 17 * s,
                                    ),
                                  ],
                                ),
                                if (xp > 0) ...[
                                  SizedBox(height: 3 * s),
                                  VoxelBar(
                                    value: xp,
                                    color: UiPalette.gold,
                                    height: 4,
                                    block: 5,
                                    onDark: true,
                                  ),
                                ],
                                if (hpOn) ...[
                                  SizedBox(height: 3 * s),
                                  VoxelBar(
                                    value: hp,
                                    color: creatureHpColor(hp),
                                    height: 8 * s,
                                    block: 6 * s,
                                    onDark: true,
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
                      // The power, large, top right — a smaller crown, the
                      // figure as big as before — and the level under it.
                      Positioned(
                        right: 7 * s,
                        top: 3 * s,
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          crossAxisAlignment: CrossAxisAlignment.end,
                          children: [
                            Row(
                              mainAxisSize: MainAxisSize.min,
                              crossAxisAlignment: CrossAxisAlignment.center,
                              children: [
                                GameIcon('crown', size: 15 * s),
                                SizedBox(width: 3 * s),
                                Text(
                                  '$power',
                                  style: Ui.value(size: 22 * s).copyWith(
                                    color: const Color(0xFFFFD45A),
                                    shadows: _edge,
                                  ),
                                ),
                              ],
                            ),
                            Transform.translate(
                              offset: Offset(0, -5 * s),
                              child: Text(
                                'Lv ${atLevel ?? c.level}',
                                style: Ui.dim(
                                  size: 11 * s,
                                ).copyWith(color: Colors.white, shadows: _edge),
                              ),
                            ),
                          ],
                        ),
                      ),
                      if (c.canEvolve)
                        Positioned(
                          right: 4,
                          bottom: hpOn ? 34 * s : 30 * s,
                          child: Semantics(
                            label: 'Can evolve',
                            child: PixelIcon(
                              Icons.arrow_upward_rounded,
                              size: 22 * s,
                              color: const Color(0xFF2FD37A),
                              shadows: const [
                                Shadow(
                                  color: Color(0xCC000000),
                                  offset: Offset(0, 1),
                                ),
                              ],
                            ),
                          ),
                        ),
                      // Flags start UNDER the power/level column. Ui text
                      // never goes below 12 px, so on a small card that column
                      // is taller than 44 * s and the "CATCH 58" flag sat on
                      // the level (UX pass 2026-11-26).
                      for (var i = 0; i < extras.length && i < 3; i++)
                        Positioned(
                          top:
                              math.max(
                                44 * s,
                                3 * s +
                                    math.max(
                                          12.0,
                                          (22 * s + 1).roundToDouble(),
                                        ) *
                                        1.15 +
                                    math.max(
                                          12.0,
                                          (11 * s + 1).roundToDouble(),
                                        ) *
                                        1.15 -
                                    5 * s +
                                    2,
                              ) +
                              i * math.max(17 * s, 14),
                          right: 0,
                          child: _flag(extras[i], s),
                        ),
                      if (ko || c.isHealing)
                        Positioned.fill(
                          child: Center(
                            child: Container(
                              padding: EdgeInsets.symmetric(
                                horizontal: 8 * s,
                                vertical: 3 * s,
                              ),
                              decoration: ShapeDecoration(
                                color: c.isHealing && !ko
                                    ? UiPalette.gold
                                    : UiPalette.warn,
                                shape: Ui.facet(radius: 6),
                              ),
                              child: Text(
                                c.isHealing && !ko
                                    ? '🩹 ${_fmtShort(c.healingRemaining)}'
                                    : 'K.O.',
                                style: Ui.title(
                                  size: 11 * s,
                                ).copyWith(color: Colors.white),
                              ),
                            ),
                          ),
                        ),
                    ],
                  ),
                ),
              ),
            ),
          ),
          // The legendary shimmer, over frame and picture, cut to the card.
          if (legendary)
            Positioned.fill(
              child: IgnorePointer(
                child: ClipPath(
                  clipper: ShapeBorderClipper(shape: shape),
                  child: const _Shimmer(),
                ),
              ),
            ),
        ],
      ),
    );
  }

  static String _fmtShort(Duration d) =>
      d.inHours > 0 ? '${d.inHours}h ${d.inMinutes % 60}m' : '${d.inMinutes}m';

  Widget _flag(TileValue v, double s) => Container(
    height: 16 * s,
    padding: EdgeInsets.fromLTRB(7 * s, 0, 6 * s, 0),
    decoration: const BoxDecoration(
      color: Color(0xD60B252A),
      borderRadius: BorderRadius.horizontal(left: Radius.circular(3)),
    ),
    child: Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Text(
          v.label.toUpperCase(),
          maxLines: 1,
          style: Ui.dim(
            size: 7 * s,
          ).copyWith(color: Colors.white.withValues(alpha: 0.7)),
        ),
        SizedBox(width: 4 * s),
        Text(
          '${v.value}',
          maxLines: 1,
          style: Ui.value(size: 9 * s).copyWith(color: Colors.white),
        ),
      ],
    ),
  );

  /// The undiscovered card: same shape, dark, black silhouette, "???".
  Widget _shroudedCard() => LayoutBuilder(
    builder: (context, box) {
      final s = box.maxWidth.isFinite
          ? (box.maxWidth / 150).clamp(0.55, 1.3)
          : 1.0;
      const dark = Color(0xFF10181D);
      return Pressable(
        behavior: HitTestBehavior.opaque,
        onTap: onTap,
        child: Container(
          decoration: ShapeDecoration(
            shape: VoxelShape(notch: 3, light: Voxel.rim, smooth: true),
            gradient: Voxel.shaded(const Color(0xFF3A4650)),
            shadows: const [
              BoxShadow(color: Color(0x73000000), offset: Offset(3, 3)),
            ],
          ),
          padding: const EdgeInsets.fromLTRB(1, 4, 1, 4),
          child: ClipRRect(
            borderRadius: vr(8),
            child: ColoredBox(
              color: dark,
              child: Column(
                children: [
                  Expanded(
                    child: Padding(
                      padding: const EdgeInsets.all(6),
                      child: shroudImageUrl == null
                          ? const Center(
                              child: PixelIcon(
                                Icons.pets,
                                color: Colors.black87,
                                size: 40,
                              ),
                            )
                          : ColorFiltered(
                              colorFilter: const ColorFilter.mode(
                                Color(0xE6000000),
                                BlendMode.srcIn,
                              ),
                              child: CreatureSprite(
                                url: shroudImageUrl!,
                                alignment: Alignment.bottomCenter,
                                fallback: const Center(
                                  child: PixelIcon(
                                    Icons.pets,
                                    color: Colors.black87,
                                    size: 40,
                                  ),
                                ),
                              ),
                            ),
                    ),
                  ),
                  Container(
                    color: const Color(0xFF0A1014),
                    padding: EdgeInsets.symmetric(vertical: 8 * s),
                    alignment: Alignment.center,
                    child: Text(
                      '???',
                      style: Ui.title(size: 14 * s).copyWith(
                        color: Colors.white.withValues(alpha: 0.55),
                        letterSpacing: 2,
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      );
    },
  );
}

/// A slow diagonal sweep of light for legendary cards: one pass of pink, gold
/// and cyan across the card, then a pause. Painted with one gradient (no
/// layers), and still when the system asks for reduced motion.
class _Shimmer extends StatefulWidget {
  const _Shimmer();

  @override
  State<_Shimmer> createState() => _ShimmerState();
}

class _ShimmerState extends State<_Shimmer>
    with SingleTickerProviderStateMixin {
  late final AnimationController _ctrl = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 5200),
  );
  bool _running = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final still = MediaQuery.maybeDisableAnimationsOf(context) ?? false;
    if (!still && !_running) {
      _running = true;
      _ctrl.repeat();
    } else if (still && _running) {
      _running = false;
      _ctrl.stop();
    }
  }

  @override
  void dispose() {
    _ctrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) =>
      CustomPaint(painter: _ShimmerPainter(_ctrl), size: Size.infinite);
}

class _ShimmerPainter extends CustomPainter {
  final Animation<double> t;
  _ShimmerPainter(this.t) : super(repaint: t);

  @override
  void paint(Canvas canvas, Size size) {
    // 0..0.7 the sweep, 0.7..1 rest.
    if (t.value >= 0.7 || size.isEmpty) return;
    final p = t.value / 0.7;
    // A slanted band ("/" leaning): the canvas is turned about the card's
    // middle, the band is drawn upright in that turned space and sweeps along
    // its x axis from beyond the left corner to beyond the right one.
    final reach = size.longestSide * 1.1;
    final band = size.width * 0.55;
    final bx = -reach + 2 * reach * p;
    final bandRect = Rect.fromLTWH(bx - band / 2, -reach, band, 2 * reach);
    final shader = const LinearGradient(
      begin: Alignment.centerLeft,
      end: Alignment.centerRight,
      colors: [
        Color(0x00FFFFFF),
        Color(0x66FF78C8),
        Color(0x80FFE678),
        Color(0x666EE6FF),
        Color(0x00FFFFFF),
      ],
      stops: [0.0, 0.3, 0.5, 0.7, 1.0],
    ).createShader(bandRect);
    canvas.save();
    canvas.clipRect(Offset.zero & size);
    canvas.translate(size.width / 2, size.height / 2);
    canvas.rotate(0.5);
    canvas.drawRect(
      bandRect,
      Paint()
        ..shader = shader
        ..blendMode = BlendMode.screen,
    );
    canvas.restore();
  }

  @override
  bool shouldRepaint(_ShimmerPainter old) => false;
}
