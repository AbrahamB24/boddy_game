import 'package:flutter/material.dart' hide Text;

import '../../../core/theme/ui_kit.dart';
import '../../../core/theme/ui_theme.dart';
import '../../../core/theme/voxel_kit.dart';
import '../../../core/ui/game_text.dart';
import '../../../core/theme/voxel_icons.dart';
import '../models/combatant.dart';
import '../models/creature_enums.dart';
import 'creature_family.dart' show CreatureFigure;
import 'card_scene.dart';
import 'rarity_frame.dart';
import 'trading_card.dart' show kCardShift, kCardZoom;
import 'versus_kit.dart' show combatantPower;
import 'type_chart_screen.dart' show typesHittingHard, typesHitHard;
import '../../common/widgets/flip_card.dart';
import '../../../core/ui/pressable.dart';
import '../../../core/ui/feel.dart';

/// A foe as a TRADING CARD — the very card of the Monsters library
/// (collection_screen.dart's `_tradingCard`: steel frame tinted by the type,
/// the monster on block tiles in its colour, level and gender on the picture,
/// a dark band with name and rarity, the blocky HP bar), built from a
/// [Combatant] instead of a CreatureInstance (user 2026-11-15: "ich meinte so
/// eine trading card"). A foe about to be fought is at full HP.
///
/// A TAP TURNS IT OVER (UX pass 2026-11-25): the back says what the player
/// needs to pick a team against it — which types beat it, which types it hits
/// hard, its four combat stats and its moves. That used to cost a trip to the
/// type chart. The card has no other tap, so turning it cannot collide with a
/// pick; a small turn badge on the front says it can be turned. Pass
/// `flippable: false` where a card must stay still.
class EnemyCard extends StatefulWidget {
  final Combatant enemy;
  final bool flippable;
  const EnemyCard(this.enemy, {super.key, this.flippable = true});

  @override
  State<EnemyCard> createState() => _EnemyCardState();
}

class _EnemyCardState extends State<EnemyCard> {
  bool _flipped = false;

  @override
  void didUpdateWidget(EnemyCard old) {
    super.didUpdateWidget(old);
    // Another foe in the same slot (the overworld's prev/next) starts face up.
    if (old.enemy.id != widget.enemy.id) _flipped = false;
  }

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, box) {
      final s = box.maxWidth.isFinite
          ? (box.maxWidth / 150).clamp(0.55, 1.3)
          : 1.0;
      final card = _EnemyCardFace(widget.enemy, s, turnable: widget.flippable);
      if (!widget.flippable) return card;
      return Pressable(
        behavior: HitTestBehavior.opaque,
        onTap: () {
          Feel.tap();
          setState(() => _flipped = !_flipped);
        },
        child: FlipCard(
          flipped: _flipped,
          frontLabel: '${widget.enemy.name}, tap to see how to beat it',
          backLabel: '${widget.enemy.name}, matchups and stats',
          front: card,
          back: (_) => EnemyCardBack(widget.enemy, s),
        ),
      );
    },
  );
}

/// The face of [EnemyCard].
class _EnemyCardFace extends StatelessWidget {
  final Combatant enemy;
  final double s;
  final bool turnable;
  const _EnemyCardFace(this.enemy, this.s, {required this.turnable});

  @override
  Widget build(BuildContext context) => _card(s);

  static const List<Shadow> _edge = [
    Shadow(color: Color(0xFF061219), offset: Offset(1, 0)),
    Shadow(color: Color(0xFF061219), offset: Offset(-1, 0)),
    Shadow(color: Color(0xFF061219), offset: Offset(0, 1)),
    Shadow(color: Color(0xFF061219), offset: Offset(0, -1)),
    Shadow(color: Color(0xAA000000), blurRadius: 3),
  ];

  /// Built exactly like the player's own [TradingCard] (user 2026-11-30): the
  /// rarity frame, the type's scene behind a big monster, the type top left,
  /// the power large top right with the level under it, name and gender at the
  /// foot — only without the health bar (a foe about to be fought is full).
  Widget _card(double s) {
    final e = enemy;
    final element = e.element;
    final (light, mid, deep) = rarityFrameColors(e.rarity);
    final legendary = e.rarity == CreatureRarity.legendary;
    final shape = VoxelShape(notch: 3, light: Voxel.rim, smooth: true);
    final rim = (8 * s).clamp(6.0, 11.0);
    return Container(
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
          const BoxShadow(color: Color(0x73000000), offset: Offset(3, 3)),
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
                child: CardScene(element: element, speciesId: e.speciesId),
              ),
              Positioned.fill(
                child: Transform.scale(
                  scale: kCardZoom,
                  alignment: Alignment.bottomCenter,
                  child: FractionalTranslation(
                    translation: const Offset(0, kCardShift),
                    child: CreatureFigure(
                      imageUrl: e.imageUrl,
                      element: element,
                      tight: true,
                    ),
                  ),
                ),
              ),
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
                    padding: EdgeInsets.fromLTRB(8 * s, 18 * s, 8 * s, 7 * s),
                    child: Row(
                      children: [
                        Expanded(
                          child: FittedBox(
                            fit: BoxFit.scaleDown,
                            alignment: Alignment.centerLeft,
                            child: Text(
                              e.name,
                              maxLines: 1,
                              style: Ui.title(
                                size: 19 * s,
                              ).copyWith(color: Colors.white, shadows: _edge),
                            ),
                          ),
                        ),
                        SizedBox(width: 4 * s),
                        GameIcon(
                          e.gender == CreatureGender.male ? 'male' : 'female',
                          size: 17 * s,
                        ),
                      ],
                    ),
                  ),
                ),
              ),
              Positioned(
                left: 7 * s,
                top: 6 * s,
                child: Text(element.emoji, style: TextStyle(fontSize: 22 * s)),
              ),
              Positioned(
                right: 7 * s,
                top: 3 * s,
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.end,
                  children: [
                    Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        GameIcon('crown', size: 15 * s),
                        SizedBox(width: 3 * s),
                        Text(
                          '${combatantPower(e)}',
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
                        'Lv ${e.level}',
                        style: Ui.dim(
                          size: 11 * s,
                        ).copyWith(color: Colors.white, shadows: _edge),
                      ),
                    ),
                  ],
                ),
              ),
              // "This card turns": a gold button at the picture's foot.
              if (turnable)
                Positioned(
                  right: 5 * s,
                  bottom: 34 * s,
                  child: _turnBadge(s * 1.6),
                ),
            ],
          ),
        ),
      ),
    );
  }
}

/// The round "turn me" button on a turnable card: solid gold with a dark
/// glyph, so it reads as a button (user 2026-11-30).
Widget _turnBadge(double s) => Container(
  width: 22 * s + 4,
  height: 22 * s + 4,
  alignment: Alignment.center,
  decoration: BoxDecoration(
    color: UiPalette.gold,
    shape: BoxShape.circle,
    border: Border.all(color: const Color(0xFF061219), width: 1.5),
    boxShadow: const [
      BoxShadow(color: Color(0x99000000), offset: Offset(0, 2)),
    ],
  ),
  child: PixelIcon(
    Icons.swap_horiz,
    size: 14 * s + 2,
    color: const Color(0xFF061219),
  ),
);

/// The BACK of an [EnemyCard]: what beats this foe, what it hits hard, its
/// combat stats and its moves — the few facts that decide a team. Fills the
/// same box as the face and scales its text with the card ([s]).
class EnemyCardBack extends StatelessWidget {
  final Combatant enemy;
  final double s;
  const EnemyCardBack(this.enemy, this.s, {super.key});

  @override
  Widget build(BuildContext context) {
    final e = enemy;
    final element = e.element;
    final dark = Color.lerp(element.color, Colors.black, 0.72)!;
    final beatBy = typesHittingHard(element);
    final hits = typesHitHard(element);
    Widget label(String t, Color color) => FittedBox(
      fit: BoxFit.scaleDown,
      alignment: Alignment.centerLeft,
      child: Text(
        t.toUpperCase(),
        maxLines: 1,
        style: Ui.label(size: 10).copyWith(color: color, letterSpacing: 0.6),
      ),
    );
    Widget types(List<CreatureElement> list, Color ring) => list.isEmpty
        ? Text(
            '—',
            style: Ui.value(size: 13).copyWith(color: UiPalette.textFaint),
          )
        : Wrap(
            spacing: 3,
            runSpacing: 3,
            children: [
              for (final t in list.take(4))
                Container(
                  width: 24,
                  height: 24,
                  alignment: Alignment.center,
                  decoration: BoxDecoration(
                    color: t.color.withValues(alpha: 0.85),
                    shape: BoxShape.circle,
                    border: Border.all(color: ring, width: 1.5),
                  ),
                  child: Text(t.emoji, style: const TextStyle(fontSize: 13)),
                ),
            ],
          );
    Widget stat(CreatureStat st) => Row(
      children: [
        GameIcon(st.iconKey, size: 14),
        const SizedBox(width: 3),
        Expanded(
          child: Text(
            '${e.stats[st] ?? 0}',
            maxLines: 1,
            style: Ui.value(size: 13).copyWith(color: UiPalette.text),
          ),
        ),
      ],
    );
    return Container(
      decoration: ShapeDecoration(
        shape: VoxelShape(notch: 3, light: Voxel.rim, smooth: true),
        gradient: Voxel.shaded(
          Color.lerp(UiPalette.tileTop, element.color, 0.55)!,
        ),
        shadows: const [
          BoxShadow(color: Color(0x73000000), offset: Offset(3, 3)),
        ],
      ),
      padding: const EdgeInsets.fromLTRB(1, 4, 1, 4),
      child: ClipRRect(
        borderRadius: vr(8),
        child: ColoredBox(
          color: dark,
          // A fixed design size scaled into the card, so the back stays
          // legible and never overflows on the small prep cards.
          child: FittedBox(
            fit: BoxFit.contain,
            alignment: Alignment.topCenter,
            child: SizedBox(
              width: 150,
              height: 236,
              child: Padding(
                padding: const EdgeInsets.fromLTRB(9, 7, 9, 6),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Row(
                      children: [
                        Expanded(
                          child: Text(
                            e.name,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: Ui.title(
                              size: 15,
                            ).copyWith(color: UiPalette.text),
                          ),
                        ),
                        const SizedBox(width: 4),
                        // The type icon, top right.
                        Text(
                          element.emoji,
                          style: const TextStyle(fontSize: 17),
                        ),
                      ],
                    ),
                    const SizedBox(height: 6),
                    // Said from the player's side (user 2026-12-26: a bare
                    // "Strong / Weak" could be read either way).
                    label('Strong vs. it: use', UiPalette.better),
                    const SizedBox(height: 2),
                    types(beatBy, UiPalette.better),
                    const SizedBox(height: 6),
                    label('Weak vs. it: avoid', UiPalette.warn),
                    const SizedBox(height: 2),
                    types(hits, UiPalette.warn),
                    const SizedBox(height: 7),
                    Row(
                      children: [
                        Expanded(child: stat(CreatureStat.hp)),
                        Expanded(child: stat(CreatureStat.attack)),
                      ],
                    ),
                    const SizedBox(height: 3),
                    Row(
                      children: [
                        Expanded(child: stat(CreatureStat.defense)),
                        Expanded(child: stat(CreatureStat.speed)),
                      ],
                    ),
                    const Spacer(),
                    Align(
                      alignment: Alignment.centerRight,
                      child: _turnBadge(1.6),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
