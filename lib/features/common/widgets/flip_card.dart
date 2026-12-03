import 'dart:math' as math;

import 'package:flutter/material.dart';

/// A card that turns over around its vertical axis (UX pass 2026-11-25).
///
/// The FRONT is for looking (art, name, stage); the BACK carries the few facts
/// a player needs to decide. The card does NOT flip on its own tap — the screen
/// decides what turns it (a "Turn" button, a long press), so a card that is
/// already tappable never gets two meanings on one tap.
///
/// * [flipped] is owned by the caller; [onFlip] is called by [FlipCard.toggle]
///   helpers such as [FlipCardTurnButton].
/// * The back is built lazily: [back] runs only once the card is past 90°
///   (and while it stays turned), so a grid of unturned cards pays nothing.
/// * The back is never mirrored — it is counter-rotated by 180°.
/// * Wrapped in a [RepaintBoundary] so the turn repaints only the card.
class FlipCard extends StatefulWidget {
  final Widget front;
  final WidgetBuilder back;
  final bool flipped;
  final Duration duration;
  final Curve curve;

  /// Read out by screen readers for the side currently shown.
  final String? frontLabel;
  final String? backLabel;

  const FlipCard({
    super.key,
    required this.front,
    required this.back,
    required this.flipped,
    this.duration = const Duration(milliseconds: 400),
    this.curve = Curves.easeInOutCubic,
    this.frontLabel,
    this.backLabel,
  });

  @override
  State<FlipCard> createState() => _FlipCardState();
}

class _FlipCardState extends State<FlipCard>
    with SingleTickerProviderStateMixin {
  late final AnimationController _c = AnimationController(
    vsync: this,
    duration: widget.duration,
    value: widget.flipped ? 1 : 0,
  );

  @override
  void didUpdateWidget(FlipCard old) {
    super.didUpdateWidget(old);
    _c.duration = widget.duration;
    if (widget.flipped != old.flipped) {
      widget.flipped ? _c.forward() : _c.reverse();
    }
  }

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => RepaintBoundary(
    child: AnimatedBuilder(
      animation: _c,
      builder: (context, _) {
        final t = widget.curve.transform(_c.value);
        final angle = t * math.pi;
        final showBack = angle > math.pi / 2;
        final m = Matrix4.identity()
          ..setEntry(3, 2, 0.0012) // perspective
          ..rotateY(angle);
        if (showBack) m.rotateY(math.pi); // un-mirror the back
        return Transform(
          alignment: Alignment.center,
          transform: m,
          child: Semantics(
            label: showBack ? widget.backLabel : widget.frontLabel,
            child: showBack
                ? KeyedSubtree(
                    key: const ValueKey('flip-back'),
                    child: widget.back(context),
                  )
                : KeyedSubtree(
                    key: const ValueKey('flip-front'),
                    child: widget.front,
                  ),
          ),
        );
      },
    ),
  );
}
