import 'dart:math' as math;

import 'package:flutter/material.dart';

/// The wild on the catch screen while it runs from the zone: a galloping hop,
/// leaning into the run, with dust and speed lines behind it and a sweat drop
/// while the zone is on it. Drawn for a creature that FACES LEFT — the caller
/// mirrors the whole thing when it runs to the right. Works for every monster,
/// with or without its own run sheet: one that brings its own gallop passes
/// [gallop] false and keeps only the dust and the sweat.
class FleeingFigure extends StatelessWidget {
  const FleeingFigure({
    super.key,
    required this.time,
    required this.running,
    required this.panic,
    required this.child,
    this.gallop = true,
  });

  /// Seconds on the screen's own ticker; drives the gait.
  final double time;
  final bool running;
  final bool panic;
  final Widget child;

  /// Hop, lean and stretch [child] here — off for a baked run sheet.
  final bool gallop;

  @override
  Widget build(BuildContext context) {
    if (!running) return child;
    final hop = math.sin(time * math.pi * 6.4).abs(); // ~6 strides a second
    if (!gallop) {
      return CustomPaint(
        painter: _DustPainter(time),
        foregroundPainter: panic ? _SweatPainter(time) : null,
        child: child,
      );
    }
    return LayoutBuilder(
      builder: (context, c) {
        final h = c.maxHeight;
        return CustomPaint(
          painter: _DustPainter(time),
          foregroundPainter: panic ? _SweatPainter(time) : null,
          child: Transform.translate(
            offset: Offset(0, -hop * h * 0.09),
            child: Transform(
              alignment: Alignment.bottomCenter,
              transform: Matrix4.identity()
                ..rotateZ(-0.10 - 0.05 * math.sin(time * math.pi * 6.4))
                ..scaleByDouble(1.04 - 0.05 * hop, 0.95 + 0.08 * hop, 1, 1),
              child: child,
            ),
          ),
        );
      },
    );
  }
}

/// Square dust puffs kicked up behind the feet, and three speed lines.
class _DustPainter extends CustomPainter {
  const _DustPainter(this.time);
  final double time;

  @override
  void paint(Canvas canvas, Size size) {
    final w = size.width, h = size.height;
    final paint = Paint();
    for (var i = 0; i < 6; i++) {
      final p = (time * 2.6 + i / 6) % 1.0;
      final r = h * (0.035 + 0.05 * p);
      paint.color = const Color(0xFFE9D9B4).withValues(alpha: 0.75 * (1 - p));
      canvas.drawRect(
        Rect.fromCenter(
          center: Offset(
            w * (0.62 + 0.45 * p),
            h * (0.93 - 0.14 * p * (i.isEven ? 1 : 0.4)),
          ),
          width: r,
          height: r,
        ),
        paint,
      );
    }
    for (var i = 0; i < 3; i++) {
      final p = (time * 3.4 + i * 0.37) % 1.0;
      paint.color = Colors.white.withValues(alpha: 0.55 * (1 - p));
      canvas.drawRect(
        Rect.fromLTWH(w * (0.74 + 0.3 * p), h * (0.34 + 0.18 * i), w * 0.16, 3),
        paint,
      );
    }
  }

  @override
  bool shouldRepaint(_DustPainter old) => old.time != time;
}

/// A blocky sweat drop popping off the head.
class _SweatPainter extends CustomPainter {
  const _SweatPainter(this.time);
  final double time;

  @override
  void paint(Canvas canvas, Size size) {
    final u = math.max(3.0, size.height * 0.028);
    final p = (time * 2.2) % 1.0;
    final at = Offset(
      size.width * (0.60 + 0.08 * p),
      size.height * (0.14 + 0.1 * p),
    );
    final paint = Paint()
      ..color = const Color(0xFF9FE0FF).withValues(alpha: 1 - p * 0.6);
    canvas.drawRect(Rect.fromLTWH(at.dx, at.dy, u, u), paint);
    canvas.drawRect(
      Rect.fromLTWH(at.dx - u / 2, at.dy + u, u * 2, u * 1.4),
      paint,
    );
  }

  @override
  bool shouldRepaint(_SweatPainter old) => old.time != time;
}
