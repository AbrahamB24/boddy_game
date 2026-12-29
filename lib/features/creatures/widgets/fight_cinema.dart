import 'dart:math' as math;

import 'package:flutter/material.dart' hide Text;

import '../../../core/theme/ui_kit.dart' show UiPalette;
import '../../../core/theme/ui_theme.dart';
import '../../../core/ui/game_text.dart';
import '../models/combatant.dart';
import '../services/creatures_controller.dart';
import 'enemy_card.dart';
import 'trading_card.dart';
import '../../../core/theme/voxel_kit.dart';

// ─────────────────────────────────────────────────────────────────────────────
// FIGHT CINEMA (user 2026-11-30, mockups 7 + 8 + 9)
//
//  * [FightIntro]  – black cinema bars slide in, the two lead monsters' cards
//    slam together from diagonally above and below, VS, the foe's name types
//    itself in. Tap skips it.
//  * [FightOutro]  – bars close, the verdict spreads across the screen, then
//    the existing result card turns into view.
//  * [CatchCountdown] / [CatchStamp] – 3-2-1-CATCH! before the catch bar runs,
//    and a CAUGHT!/GOT AWAY stamp slamming in after it.
//
// All of them are pure overlays: they own one controller each and touch no game
// state, so the fight underneath stays exactly what it was.
// ─────────────────────────────────────────────────────────────────────────────

const _ink = Color(0xFF3C2410);
const _cream = Color(0xFFF3E6C4);
const _roof = Color(0xFFB8402A);

/// 0..1 progress of [t] between [a] and [b], shaped by [curve].
double _seg(double t, double a, double b, [Curve curve = Curves.linear]) =>
    curve.transform(((t - a) / (b - a)).clamp(0.0, 1.0));

TextStyle _big(double size, Color color) => Ui.title(size: size).copyWith(
  fontSize: size,
  color: color,
  shadows: [
    Shadow(color: _ink, offset: Offset(0, size * .06)),
    Shadow(color: _ink, offset: Offset(size * .04, size * .04)),
    Shadow(color: _ink, offset: Offset(-size * .04, size * .04)),
  ],
);

class FightIntro extends StatefulWidget {
  final Combatant mine;
  final Combatant foe;
  final bool wild;
  final VoidCallback onDone;

  /// PvP only (user 2026-12-01, mock-up V11): both players' rating, counted up
  /// above their cards once the cards have clashed. Null = not shown, and a
  /// rating that arrives after the intro began simply starts counting late.
  final int? mineRating;
  final int? foeRating;

  /// PvP only (user 2026-12-01: "nimm die startenden 3 von jedem Spieler"):
  /// the three monsters each side starts with. The lead ([mine]/[foe]) stands
  /// in front, the others fan out behind it. Empty = just the lead.
  final List<Combatant> mineTeam;
  final List<Combatant> foeTeam;

  const FightIntro({
    super.key,
    required this.mine,
    required this.foe,
    required this.onDone,
    this.wild = false,
    this.mineRating,
    this.foeRating,
    this.mineTeam = const [],
    this.foeTeam = const [],
  });

  @override
  State<FightIntro> createState() => _FightIntroState();
}

class _FightIntroState extends State<FightIntro>
    with SingleTickerProviderStateMixin {
  late final AnimationController _c;
  bool _done = false;

  @override
  void initState() {
    super.initState();
    _c =
        AnimationController(
          vsync: this,
          duration: const Duration(milliseconds: 2600),
        )..addStatusListener((s) {
          if (s == AnimationStatus.completed) _finish();
        });
    _c.forward();
  }

  void _finish() {
    if (_done) return;
    _done = true;
    widget.onDone();
  }

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  /// The lead first, then the rest of its side, three at most.
  static List<Combatant> _lineup(Combatant lead, List<Combatant> team) =>
      [lead, ...team.where((c) => c.id != lead.id)].take(3).toList();

  /// The real TRADING CARDS (user 2026-11-30: "beim Kampfintro sollen die
  /// Monster Trading Cards benutzt werden"): yours is the card of the Monsters
  /// library, the foe's is the enemy card of Battle Prep. A fighter with no
  /// backing creature (a guest in PvP) gets the enemy-style card too.
  Widget _card(Combatant c, double w, double h) {
    final mine = c.instanceId == null
        ? null
        : CreaturesController().byId(c.instanceId!);
    return SizedBox(
      width: w,
      height: h,
      child: mine != null
          ? TradingCard(mine, showHp: false)
          : EnemyCard(c, flippable: false),
    );
  }

  @override
  Widget build(BuildContext context) {
    final label =
        '${widget.wild ? 'WILD ' : ''}${widget.foe.name.toUpperCase()} · Lv ${widget.foe.level}';
    return GestureDetector(
      behavior: HitTestBehavior.opaque,
      onTap: _finish,
      child: LayoutBuilder(
        builder: (context, box) {
          final w = box.maxWidth, h = box.maxHeight;
          final mineCards = _lineup(widget.mine, widget.mineTeam);
          final foeCards = _lineup(widget.foe, widget.foeTeam);
          final many = mineCards.length > 1 || foeCards.length > 1;
          final cardH = many
              ? math.min(h * .58, w * .25)
              : math.min(h * .62, w * .3);
          final cardW = cardH * .7;
          final gap = cardW * .12;
          final top = (h - cardH) / 2;
          return AnimatedBuilder(
            animation: _c,
            builder: (context, _) {
              final t = _c.value;
              final bar =
                  _seg(t, 0, .14, Curves.easeOut) -
                  _seg(t, .86, 1, Curves.easeIn);
              final scrim = .45 * (_seg(t, 0, .1) - _seg(t, .85, 1));
              final x = _seg(t, .84, 1, Curves.easeIn);
              final punch = 1 + .08 * math.sin(math.pi * _seg(t, .30, .42));
              Widget fly(Widget card, double dir, [int i = 0]) {
                // the cards behind the lead arrive a beat later
                final ei = _seg(
                  t,
                  .06 + .035 * i,
                  .34 + .035 * i,
                  Curves.easeOutCubic,
                );
                final dx = dir * (1 - ei) * w * .7 - dir * x * w * .25;
                final dy = -dir * (1 - ei) * h * .9 - x * h * .9;
                final rot = dir * (1 - ei) * .7 + dir * .05 + dir * .05 * i;
                final sc = (1 + (1 - ei) * .6 - x * .5) * punch;
                return Opacity(
                  opacity: (1 - x).clamp(0.0, 1.0),
                  child: Transform.translate(
                    offset: Offset(dx, dy),
                    child: Transform.rotate(
                      angle: rot,
                      child: Transform.scale(scale: sc, child: card),
                    ),
                  ),
                );
              }

              final ring = _seg(t, .30, .55);
              final vs = _seg(t, .30, .42, Curves.easeOutBack);
              final vsOpacity = (_seg(t, .30, .34) - _seg(t, .78, .88));
              final typed = (_seg(t, .28, .55) * label.length).floor();
              final plate = 1 - _seg(t, .84, .95);
              return Stack(
                fit: StackFit.expand,
                children: [
                  ColoredBox(color: Colors.black.withValues(alpha: scrim)),
                  // back cards first, so the lead is on top
                  for (var i = mineCards.length - 1; i >= 0; i--)
                    Positioned(
                      left: w / 2 - cardW - gap / 2 - i * cardW * .55,
                      top: top + i * h * .025,
                      child: fly(_card(mineCards[i], cardW, cardH), -1, i),
                    ),
                  for (var i = foeCards.length - 1; i >= 0; i--)
                    Positioned(
                      left: w / 2 + gap / 2 + i * cardW * .55,
                      top: top + i * h * .025,
                      child: fly(_card(foeCards[i], cardW, cardH), 1, i),
                    ),
                  // Ratings over the cards, counting up (PvP only).
                  for (final side in [
                    (widget.mineRating, w / 2 - cardW - gap / 2),
                    (widget.foeRating, w / 2 + gap / 2),
                  ])
                    if (side.$1 != null && _seg(t, .42, .5) > 0)
                      Positioned(
                        left: side.$2,
                        width: cardW,
                        top: math.max(2, top - h * .13),
                        child: Opacity(
                          opacity: (_seg(t, .42, .5) * plate).clamp(0.0, 1.0),
                          child: Column(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              Text(
                                'RATING',
                                style: Ui.title(
                                  size: h * .035,
                                ).copyWith(color: UiPalette.textFaint),
                              ),
                              Text(
                                '${(side.$1! * _seg(t, .42, .72, Curves.easeOutCubic)).round()}',
                                style: _big(h * .07, UiPalette.gold),
                              ),
                            ],
                          ),
                        ),
                      ),
                  if (ring > 0 && ring < 1)
                    Center(
                      child: Container(
                        width: w * .6 * ring,
                        height: w * .6 * ring,
                        decoration: BoxDecoration(
                          shape: BoxShape.circle,
                          border: Border.all(
                            color: Colors.white.withValues(
                              alpha: (1 - ring) * .85,
                            ),
                            width: 2 + 8 * (1 - ring),
                          ),
                        ),
                      ),
                    ),
                  if (vsOpacity > 0)
                    Center(
                      child: Opacity(
                        opacity: vsOpacity.clamp(0.0, 1.0),
                        child: Transform.scale(
                          scale: vs.clamp(0.0, 1.4),
                          child: Text(
                            'VS',
                            style: _big(h * .16, UiPalette.gold),
                          ),
                        ),
                      ),
                    ),
                  Positioned(
                    left: 0,
                    right: 0,
                    top: 0,
                    height: h * .14 * bar,
                    child: const ColoredBox(color: Colors.black),
                  ),
                  Positioned(
                    left: 0,
                    right: 0,
                    bottom: 0,
                    height: h * .14 * bar,
                    child: const ColoredBox(color: Colors.black),
                  ),
                  if (typed > 0 && plate > 0)
                    Positioned(
                      left: w * .05,
                      bottom: h * .14 + 10,
                      child: Opacity(
                        opacity: plate,
                        child: Container(
                          padding: const EdgeInsets.only(left: 10),
                          decoration: const BoxDecoration(
                            border: Border(
                              left: BorderSide(color: _roof, width: 4),
                            ),
                          ),
                          child: Text(
                            label.substring(0, typed.clamp(0, label.length)),
                            style: Ui.title(size: 14).copyWith(
                              color: Colors.white,
                              shadows: const [
                                Shadow(
                                  color: Colors.black,
                                  offset: Offset(1, 2),
                                ),
                              ],
                            ),
                          ),
                        ),
                      ),
                    ),
                ],
              );
            },
          );
        },
      ),
    );
  }
}

/// Wraps the existing result overlay: bars close, [label] spreads across the
/// screen, then [child] turns into view. The child takes no taps until it has.
class FightOutro extends StatefulWidget {
  final String label;
  final bool win;
  final Widget child;

  /// Called once the result card has turned into view (the outro's end) — the
  /// moment to start anything that must not play over the verdict, such as the
  /// level-up scene (user 2026-12-01).
  final VoidCallback? onRevealed;

  const FightOutro({
    super.key,
    required this.label,
    required this.win,
    required this.child,
    this.onRevealed,
  });

  @override
  State<FightOutro> createState() => _FightOutroState();
}

class _FightOutroState extends State<FightOutro>
    with SingleTickerProviderStateMixin {
  late final AnimationController _c =
      AnimationController(
          vsync: this,
          duration: const Duration(milliseconds: 2100),
        )
        ..addStatusListener((s) {
          if (s == AnimationStatus.completed) widget.onRevealed?.call();
        })
        ..forward();

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final color = widget.win ? UiPalette.gold : const Color(0xFF9AA3B5);
    return LayoutBuilder(
      builder: (context, box) {
        final h = box.maxHeight;
        return AnimatedBuilder(
          animation: _c,
          builder: (context, _) {
            final t = _c.value;
            final bar =
                _seg(t, 0, .15, Curves.easeOut) -
                _seg(t, .82, 1, Curves.easeIn);
            final cp = _seg(t, .5, .92, Curves.easeOutCubic);
            final text = _seg(t, 0, .12) - _seg(t, .6, .78);
            return Stack(
              fit: StackFit.expand,
              children: [
                ColoredBox(
                  color: Colors.black.withValues(
                    alpha: .55 * (_seg(t, 0, .2) - _seg(t, .7, .92)),
                  ),
                ),
                if (cp > 0)
                  IgnorePointer(
                    ignoring: t < .95,
                    child: Opacity(
                      opacity: cp,
                      child: Transform(
                        alignment: Alignment.center,
                        transform: Matrix4.identity()
                          ..setEntry(3, 2, .0008)
                          ..rotateY((1 - cp) * .6),
                        child: widget.child,
                      ),
                    ),
                  ),
                Positioned(
                  left: 0,
                  right: 0,
                  top: 0,
                  height: h * .15 * bar,
                  child: const ColoredBox(color: Colors.black),
                ),
                Positioned(
                  left: 0,
                  right: 0,
                  bottom: 0,
                  height: h * .15 * bar,
                  child: const ColoredBox(color: Colors.black),
                ),
                if (text > 0)
                  IgnorePointer(
                    child: Center(
                      child: Opacity(
                        opacity: text.clamp(0.0, 1.0),
                        child: Text(
                          widget.label,
                          style: _big(h * .18, color).copyWith(
                            letterSpacing:
                                h * .08 * _seg(t, .04, .6, Curves.easeOut),
                          ),
                        ),
                      ),
                    ),
                  ),
              ],
            );
          },
        );
      },
    );
  }
}

/// 3 – 2 – 1 – CATCH! over the catch screen. [onGo] fires the moment "CATCH!"
/// appears (start the bar then); [onDone] when the overlay has faded.
class CatchCountdown extends StatefulWidget {
  final VoidCallback onGo;
  final VoidCallback onDone;
  const CatchCountdown({super.key, required this.onGo, required this.onDone});

  @override
  State<CatchCountdown> createState() => _CatchCountdownState();
}

class _CatchCountdownState extends State<CatchCountdown>
    with SingleTickerProviderStateMixin {
  late final AnimationController _c;
  bool _went = false;

  @override
  void initState() {
    super.initState();
    _c =
        AnimationController(
            vsync: this,
            duration: const Duration(milliseconds: 2300),
          )
          ..addListener(() {
            if (!_went && _c.value >= .78) {
              _went = true;
              widget.onGo();
            }
          })
          ..addStatusListener((s) {
            if (s == AnimationStatus.completed) widget.onDone();
          });
    _c.forward();
  }

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, box) {
      final h = box.maxHeight;
      return AnimatedBuilder(
        animation: _c,
        builder: (context, _) {
          final t = _c.value;
          const slot = .26;
          Widget? body;
          if (t < slot * 3) {
            final i = (t / slot).floor();
            final p = (t - i * slot) / slot;
            final s =
                2.2 -
                1.2 * Curves.easeOut.transform((p / .22).clamp(0.0, 1.0)) -
                .45 * _seg(p, .72, 1);
            body = Opacity(
              opacity: (_seg(p, 0, .12) - _seg(p, .78, 1)).clamp(0.0, 1.0),
              child: Transform.scale(
                scale: s,
                child: Text(
                  '${3 - i}',
                  style: _big(h * .45, const Color(0xFFFFF3D6)),
                ),
              ),
            );
          } else if (t >= .78) {
            final p = (t - .78) / .22;
            body = Opacity(
              opacity: (1 - _seg(p, .55, 1)).clamp(0.0, 1.0),
              child: Transform.scale(
                scale:
                    .3 +
                    .9 * Curves.easeOutBack.transform(_seg(p, 0, .4)) +
                    .5 * _seg(p, .55, 1),
                child: Text('CATCH!', style: _big(h * .26, UiPalette.gold)),
              ),
            );
          }
          final burst = _seg(t, .78, 1);
          return IgnorePointer(
            ignoring: t >= .8,
            child: Stack(
              fit: StackFit.expand,
              children: [
                ColoredBox(
                  color: Colors.black.withValues(
                    alpha: .55 * (_seg(t, 0, .06) - _seg(t, .9, 1)),
                  ),
                ),
                if (burst > 0 && burst < 1)
                  Center(
                    child: Container(
                      width: h * 1.6 * burst,
                      height: h * 1.6 * burst,
                      decoration: BoxDecoration(
                        shape: BoxShape.circle,
                        border: Border.all(
                          color: UiPalette.gold.withValues(alpha: 1 - burst),
                          width: 14 * (1 - burst) + 1,
                        ),
                      ),
                    ),
                  ),
                if (body != null) Center(child: body),
              ],
            ),
          );
        },
      );
    },
  );
}

/// The verdict stamp that slams onto the catch screen, then fades so the Done
/// button underneath stays reachable.
class CatchStamp extends StatelessWidget {
  final String label;
  final bool good;
  const CatchStamp({super.key, required this.label, required this.good});

  @override
  Widget build(BuildContext context) => IgnorePointer(
    child: LayoutBuilder(
      builder: (context, box) => TweenAnimationBuilder<double>(
        tween: Tween(begin: 0, end: 1),
        duration: const Duration(milliseconds: 1900),
        builder: (context, t, _) {
          final s = 4 - 3 * Curves.easeOut.transform(_seg(t, 0, .2));
          final flash = (_seg(t, .17, .2) - _seg(t, .2, .4)).clamp(0.0, 1.0);
          final fade = 1 - _seg(t, .72, 1);
          final color = good ? UiPalette.better : const Color(0xFFD63B25);
          return Stack(
            fit: StackFit.expand,
            children: [
              ColoredBox(color: Colors.white.withValues(alpha: .8 * flash)),
              Center(
                child: Opacity(
                  opacity: (_seg(t, 0, .08) * fade).clamp(0.0, 1.0),
                  child: Transform.rotate(
                    angle: -.14,
                    child: Transform.scale(
                      scale: s,
                      child: Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 22,
                          vertical: 6,
                        ),
                        decoration: blockBox(
                          color: _cream.withValues(alpha: .9),
                          border: Border.all(color: color, width: 4),
                        ),
                        child: Text(
                          label,
                          style: _big(math.min(box.maxHeight * .2, 54), color),
                        ),
                      ),
                    ),
                  ),
                ),
              ),
            ],
          );
        },
      ),
    ),
  );
}
