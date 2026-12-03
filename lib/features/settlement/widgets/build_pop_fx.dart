import 'package:flutter/material.dart';

import '../../../core/ui/fx_kit.dart';

// ─────────────────────────────────────────────────────────────────────────────
// BUILDING FINISHED (user 2026-12-01, mock-up B1 "Staub und Pop")
//
// The moment a building under construction flips to complete while the map is
// on screen: dust puffs up round its base, then the building squashes, springs
// up past its size and settles, with gold sparks (no ring any more).
//
// It only plays on the TRANSITION (done false → true while mounted). A building
// that is already finished when the map opens, or one finished offline, simply
// stands there — nobody wants a hundred pops on load.
// ─────────────────────────────────────────────────────────────────────────────

final _dust = FxBurst(
  t0: 0,
  t1: .55,
  at: const Offset(.5, .86),
  n: 18,
  dist: .16,
  size: .05,
  rise: -.02,
  colors: const [Color(0x99E8D6B0), Color(0x77CDBA8E)],
  seed: 51,
);
final _sparks = FxBurst(
  t0: .38,
  t1: .85,
  at: const Offset(.5, .5),
  n: 16,
  dist: .3,
  size: .05,
  seed: 52,
);

class BuildPopFx extends StatefulWidget {
  final bool done;
  final Widget child;

  const BuildPopFx({super.key, required this.done, required this.child});

  @override
  State<BuildPopFx> createState() => _BuildPopFxState();
}

class _BuildPopFxState extends State<BuildPopFx>
    with SingleTickerProviderStateMixin {
  late final AnimationController _c = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 1500),
  );

  @override
  void didUpdateWidget(BuildPopFx old) {
    super.didUpdateWidget(old);
    if (!old.done && widget.done) {
      if (MediaQuery.maybeDisableAnimationsOf(context) ?? false) return;
      _c.forward(from: 0);
    }
  }

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  /// (scaleX, scaleY) of the building itself: still while the dust rises, then
  /// squash, spring and settle.
  static Offset _scale(double t) {
    if (t < .3 || t >= 1) return const Offset(1, 1);
    final p = (t - .3) / .7;
    if (p < .25) {
      final k = Curves.easeOut.transform(p / .25);
      return Offset(1 + .15 * k, 1 - .12 * k);
    }
    if (p < .6) {
      final k = Curves.easeInOut.transform((p - .25) / .35);
      return Offset(1.15 - .2 * k, .88 + .18 * k);
    }
    final k = Curves.easeOut.transform((p - .6) / .4);
    return Offset(.95 + .05 * k, 1.06 - .06 * k);
  }

  @override
  Widget build(BuildContext context) => AnimatedBuilder(
    animation: _c,
    child: widget.child,
    builder: (context, child) {
      if (!_c.isAnimating) return child!;
      final t = _c.value;
      final s = _scale(t);
      return Stack(
        fit: StackFit.passthrough,
        clipBehavior: Clip.none,
        children: [
          Transform(
            alignment: Alignment.bottomCenter,
            transform: Matrix4.diagonal3Values(s.dx, s.dy, 1),
            child: child,
          ),
          Positioned.fill(
            child: IgnorePointer(
              // CustomPaint does not clip, so the dust and sparks may spill
              // past the tile's box — no OverflowBox needed (and one with
              // infinite limits here is a layout assertion).
              child: CustomPaint(
                painter: FxPainter(
                  t,
                  bursts: [_dust, _sparks],
                ),
              ),
            ),
          ),
        ],
      );
    },
  );
}
