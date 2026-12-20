import 'package:flutter/material.dart';

import 'building_life.dart' show AmbientClock;
import 'day_night.dart' show nightK;

/// A few soft cloud shadows drifting slowly across the map (motion kit,
/// 2026-12-06). By day only: at night the moonlight tint takes over.
///
/// Three flat radial-gradient ellipses on the one shared [AmbientClock], in
/// ONE layer — no blur filter, no per-building cost. Each crosses the whole
/// canvas in about four minutes, so you notice the light change rather than
/// the movement.
class CloudShadows extends StatefulWidget {
  const CloudShadows({super.key});

  @override
  State<CloudShadows> createState() => _CloudShadowsState();
}

class _CloudShadowsState extends State<CloudShadows> {
  bool _retained = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final visible = TickerMode.valuesOf(context).enabled;
    if (visible && !_retained) {
      _retained = true;
      AmbientClock.instance.retain();
    } else if (!visible && _retained) {
      _retained = false;
      AmbientClock.instance.release();
    }
  }

  @override
  void dispose() {
    if (_retained) AmbientClock.instance.release();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (MediaQuery.maybeDisableAnimationsOf(context) ?? false) {
      return const SizedBox.shrink();
    }
    return Positioned.fill(
      child: IgnorePointer(
        child: RepaintBoundary(
          child: CustomPaint(
            painter: _CloudPainter(AmbientClock.instance),
          ),
        ),
      ),
    );
  }
}

class _CloudPainter extends CustomPainter {
  final AmbientClock clock;
  _CloudPainter(this.clock) : super(repaint: clock);

  // x phase, y (fraction of height), radius (fraction of width), speed (1 = 4 min)
  static const _clouds = [
    (0.10, 0.30, 0.10, 1.0),
    (0.55, 0.62, 0.13, 0.8),
    (0.85, 0.15, 0.08, 1.2),
  ];

  @override
  void paint(Canvas canvas, Size size) {
    final day = 1 - (nightK() * 2).clamp(0.0, 1.0);
    if (day <= 0.01 || size.isEmpty) return;
    final t = clock.seconds;
    for (final (phase, fy, fr, speed) in _clouds) {
      final r = size.width * fr;
      final span = size.width + 4 * r;
      final x = ((phase * span + t / 240 * span * speed) % span) - 2 * r;
      final centre = Offset(x, size.height * fy);
      // Isometric ground: twice as wide as it is deep.
      final rect = Rect.fromCenter(center: centre, width: r * 2, height: r);
      canvas.drawOval(
        rect,
        Paint()
          ..shader = RadialGradient(
            colors: [
              Color.fromRGBO(20, 30, 60, 0.10 * day),
              const Color(0x00141E3C),
            ],
          ).createShader(rect),
      );
    }
  }

  @override
  bool shouldRepaint(_CloudPainter old) => false;
}
