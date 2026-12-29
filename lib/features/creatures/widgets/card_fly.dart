import 'package:flutter/material.dart';

import '../models/creature_enums.dart';
import 'creature_family.dart';
import 'trading_card.dart' show kCardShift, kCardZoom;

// ─────────────────────────────────────────────────────────────────────────────
// A monster that flies into a card's picture window (user 2026-12-01: "wenn ein
// Monster in eine Karte geht, dann soll es ohne Übergang an die richtige
// Position und Grösse erhalten").
//
// It is drawn with the very same widgets and numbers the card itself uses for
// its picture (rim, [kCardZoom], [kCardShift]) — only moved by a transform that
// is the identity at the end of the flight. So when the card then shows its own
// picture, the two are the same pixels: nothing jumps, nothing resizes.
// ─────────────────────────────────────────────────────────────────────────────

class CardFlyMonster extends StatelessWidget {
  final String url;
  final CreatureElement element;

  /// The finished card, in scene coordinates.
  final Rect card;

  /// An [EnemyCard] rather than a [TradingCard].
  final bool enemy;

  /// 0 = standing at [startFeet], 1 = in the card.
  final double p;
  final Offset startFeet;
  final double startHeight;
  final Size scene;

  /// Extra squash/pop about the feet (scene effects).
  final double sx, sy;

  const CardFlyMonster({
    super.key,
    required this.url,
    required this.element,
    required this.card,
    required this.enemy,
    required this.p,
    required this.startFeet,
    required this.startHeight,
    required this.scene,
    this.sx = 1,
    this.sy = 1,
  });

  @override
  Widget build(BuildContext context) {
    final s = (card.width / 150).clamp(0.55, 1.3);
    final rim = (8 * s).clamp(6.0, 11.0);
    final inner = card.deflate(rim);
    const scale = kCardZoom;
    const shift = kCardShift;
    final feet = Offset(
      inner.center.dx,
      inner.bottom + shift * inner.height * scale,
    );
    final visible = inner.height * scale * .85; // rough height of the figure
    final k = startHeight / visible + (1 - startHeight / visible) * p;
    final f = Offset.lerp(startFeet, feet, p)!;
    final m = Matrix4.identity()
      ..translateByDouble(f.dx, f.dy, 0, 1)
      ..scaleByDouble(k * sx, k * sy, 1, 1)
      ..translateByDouble(-feet.dx, -feet.dy, 0, 1);
    // Clipped to the picture window only at the very end, like the card does.
    final clip = Rect.lerp(Offset.zero & scene, inner, p * p * p)!;
    return ClipRect(
      clipper: _RectClipper(clip),
      child: Transform(
        transform: m,
        alignment: Alignment.topLeft,
        child: SizedBox(
          width: scene.width,
          height: scene.height,
          child: Stack(
            clipBehavior: Clip.none,
            children: [
              Positioned.fromRect(
                rect: inner,
                child: Transform.scale(
                  scale: scale,
                  alignment: Alignment.bottomCenter,
                  child: FractionalTranslation(
                    translation: Offset(0, shift),
                    child: CreatureFigure(
                      imageUrl: url,
                      element: element,
                      tight: true,
                    ),
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _RectClipper extends CustomClipper<Rect> {
  final Rect rect;
  _RectClipper(this.rect);
  @override
  Rect getClip(Size size) => rect;
  @override
  bool shouldReclip(_RectClipper old) => old.rect != rect;
}
