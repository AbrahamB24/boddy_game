import 'dart:math' as math;

import 'package:flutter/material.dart' hide Text;

import '../../core/theme/ui_kit.dart';
import '../../core/theme/ui_theme.dart';
import '../../core/ui/feel.dart';
import '../../core/ui/game_text.dart';
import 'intro_flow.dart';

// ── Wick, the tutorial's guide (now a little wizard, user pick 2026-12-12) ───────────────────────────────
// (redesign 2026-12-11) A small candle-wisp that talks the player through the
// guided start, instead of an anonymous text box. Its LIVE element is the
// flame on top: it flickers and the glow around it breathes — drawn in
// Flutter, never baked, like every monster's live element (see
// docs/monster_standard.md).

/// How Wick carries itself while it speaks.
enum WickMood {
  /// Idle: breathes, sways gently, a few motes rise from the staff's gem.
  calm,

  /// Talking: nods in short phrases, the gem pulses with the words.
  talk,

  /// Leans toward the lit target and sends signal rings out of the gem — used
  /// while a step waits for a tap.
  point,

  /// Hops with a squash on landing and a ring of sparks — a step or chapter
  /// was just finished.
  cheer,
}

class WickCompanion extends StatefulWidget {
  final WickMood mood;
  final double size;

  /// Bump this number to make Wick hop once with a spark burst (a step was
  /// just completed) without changing its mood.
  final int hopTick;

  /// Pop in with a puff of sparks when first shown.
  final bool popIn;

  const WickCompanion({
    super.key,
    this.mood = WickMood.calm,
    this.size = 56,
    this.hopTick = 0,
    this.popIn = true,
  });

  @override
  State<WickCompanion> createState() => _WickCompanionState();
}

enum _Shot { appear, hop }

class _WickCompanionState extends State<WickCompanion>
    with TickerProviderStateMixin {
  late final AnimationController _c = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 2600),
  )..repeat();

  /// One-shot reactions (pop-in, hop). Finite, so tests never wait on it.
  late final AnimationController _shot = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 900),
  );
  _Shot _kind = _Shot.appear;

  @override
  void initState() {
    super.initState();
    if (widget.popIn) _shot.forward(from: 0);
  }

  @override
  void didUpdateWidget(covariant WickCompanion old) {
    super.didUpdateWidget(old);
    if (old.hopTick != widget.hopTick) {
      _kind = _Shot.hop;
      _shot.forward(from: 0);
    }
  }

  @override
  void dispose() {
    _c.dispose();
    _shot.dispose();
    super.dispose();
  }

  // Where the staff's gem sits on the rendered wizard (fraction of the image).
  static const _gem = Offset(0.478, 0.439);

  @override
  Widget build(BuildContext context) {
    final w = widget.size;
    final h = widget.size * 1.15;
    final reduce = MediaQuery.maybeDisableAnimationsOf(context) ?? false;
    return SizedBox(
      width: w,
      height: h,
      child: RepaintBoundary(
        child: AnimatedBuilder(
          animation: Listenable.merge([_c, _shot]),
          builder: (context, _) {
            final tau = reduce ? 0.0 : _c.value * math.pi * 2;
            final mood = widget.mood;
            final st = reduce ? 1.0 : _shot.value;
            final shotOn = _shot.isAnimating && !reduce;

            var bob = 0.0, tilt = 0.0, sx = 1.0, sy = 1.0, dx = 0.0;
            var glow = 0.55 + 0.45 * math.sin(tau * 2);
            switch (mood) {
              case WickMood.calm:
                // Breathing: the robe stretches up as the chest fills.
                final b = math.sin(tau);
                bob = b * h * 0.008;
                sy = 1 + b * 0.012;
                sx = 1 - b * 0.006;
                tilt = math.sin(tau * 0.5 + 1) * 0.012;
              case WickMood.talk:
                // Phrases: a short nod on each "syllable", louder in the
                // middle of a phrase, never the same two beats in a row.
                final env = 0.55 + 0.45 * math.sin(tau * 3);
                final beat = math.sin(tau * 7).abs();
                bob = -beat * env * h * 0.022;
                sy = 1 + beat * env * 0.012;
                sx = 1 - beat * env * 0.006;
                tilt = math.sin(tau * 3 + 0.6) * 0.035;
                dx = math.sin(tau * 3) * w * 0.01;
                glow = 0.55 + 0.45 * beat * env + 0.15 * math.sin(tau * 2);
              case WickMood.point:
                // A nudge toward the card every cycle, then a rest.
                final p = math.pow(math.max(0, math.sin(tau * 3)), 2).toDouble();
                tilt = 0.055 + p * 0.05;
                dx = p * w * 0.035;
                bob = math.sin(tau * 2) * h * 0.006;
                glow = 0.4 + 0.6 * p;
              case WickMood.cheer:
                // Hop, squash on landing.
                final ph = (tau * 3 / (math.pi * 2)) % 1.0;
                bob = -math.sin(math.pi * ph) * h * 0.1;
                final land = ph < 0.18 ? 1 - ph / 0.18 : 0.0;
                sy = 1 - 0.07 * land;
                sx = 1 + 0.05 * land;
                tilt = math.sin(tau * 3) * 0.07;
                glow = 0.8 + 0.2 * math.sin(tau * 6);
            }

            double scale = 1, opacity = 1;
            if (shotOn) {
              if (_kind == _Shot.appear) {
                scale = 0.55 + 0.45 * Curves.easeOutBack.transform(st);
                opacity = (st / 0.35).clamp(0.0, 1.0);
              } else {
                bob -= math.sin(math.pi * st) * h * 0.14;
                final land = st > 0.8 ? (st - 0.8) / 0.2 : 0.0;
                sy *= 1 - 0.06 * math.sin(math.pi * land);
                sx *= 1 + 0.05 * math.sin(math.pi * land);
                tilt += math.sin(st * math.pi * 2) * 0.08;
              }
              glow = (glow + (1 - st) * 0.8).clamp(0.0, 1.4);
            }

            // The image is 251:415, drawn bottom-centred at full height.
            final iw = h * 251 / 415;
            final ix = (w - iw) / 2;
            final gx = ix + _gem.dx * iw;
            final gy = _gem.dy * h;
            return Opacity(
              opacity: opacity,
              child: Transform.translate(
                offset: Offset(dx, bob),
                child: Transform(
                  alignment: Alignment.bottomCenter,
                  transform: Matrix4.identity()
                    ..rotateZ(tilt)
                    ..scaleByDouble(sx * scale, sy * scale, 1, 1),
                  child: Stack(
                    clipBehavior: Clip.none,
                    children: [
                      Positioned(
                        left: ix,
                        top: 0,
                        width: iw,
                        height: h,
                        child: Image.asset(
                          'assets/images/ui/wizard.png',
                          fit: BoxFit.contain,
                          filterQuality: FilterQuality.none,
                        ),
                      ),
                      // The live element: the staff's gem breathes light…
                      Positioned(
                        left: gx - w * 0.25,
                        top: gy - w * 0.25,
                        width: w * 0.5,
                        height: w * 0.5,
                        child: IgnorePointer(
                          child: DecoratedBox(
                            decoration: BoxDecoration(
                              shape: BoxShape.circle,
                              gradient: RadialGradient(
                                colors: [
                                  const Color(0xFFBFF0FF).withValues(
                                    alpha: (0.75 * glow).clamp(0.0, 1.0),
                                  ),
                                  const Color(0x004FD0FF),
                                ],
                              ),
                            ),
                          ),
                        ),
                      ),
                      // …and throws motes, rings and bursts, per mood.
                      if (!reduce)
                        Positioned.fill(
                          child: IgnorePointer(
                            child: CustomPaint(
                              painter: _WickFxPainter(
                                tau: tau,
                                mood: mood,
                                gem: Offset(gx, gy),
                                unit: w,
                                shot: shotOn ? st : null,
                              ),
                            ),
                          ),
                        ),
                    ],
                  ),
                ),
              ),
            );
          },
        ),
      ),
    );
  }
}

/// Square pixel sparks around the staff's gem (square on purpose — the game's
/// pixel look has no round particles).
class _WickFxPainter extends CustomPainter {
  final double tau;
  final WickMood mood;
  final Offset gem;
  final double unit;
  final double? shot;

  const _WickFxPainter({
    required this.tau,
    required this.mood,
    required this.gem,
    required this.unit,
    required this.shot,
  });

  static const _ice = Color(0xFFBFF0FF);

  @override
  void paint(Canvas canvas, Size size) {
    final px = (unit / 100).clamp(0.6, 2.0);
    final turn = tau / (math.pi * 2);
    final paint = Paint();

    // Rising motes: more and faster the more Wick has to say.
    final (n, speed, strength) = switch (mood) {
      WickMood.calm => (4, 1, 0.55),
      WickMood.talk => (7, 2, 0.9),
      WickMood.point => (5, 2, 0.8),
      WickMood.cheer => (9, 3, 1.0),
    };
    for (var i = 0; i < n; i++) {
      final ph = (turn * speed + i / n) % 1.0;
      final side = math.sin(i * 2.399) * 0.14 * unit;
      final pos = gem.translate(
        side + math.sin(ph * math.pi * 2 + i) * 0.03 * unit,
        -ph * 0.38 * unit - 0.03 * unit,
      );
      final s = (2.0 + (i % 3)) * px;
      paint.color = (i.isEven ? _ice : Colors.white).withValues(
        alpha: (math.sin(ph * math.pi) * strength).clamp(0.0, 1.0),
      );
      canvas.drawRect(Rect.fromCenter(center: pos, width: s, height: s), paint);
    }

    // Signal rings while pointing: two square outlines grow out of the gem.
    if (mood == WickMood.point) {
      for (var k = 0; k < 2; k++) {
        final ph = (turn * 3 + k * 0.5) % 1.0;
        final r = (0.04 + 0.26 * Curves.easeOut.transform(ph)) * unit;
        canvas.drawRect(
          Rect.fromCircle(center: gem, radius: r),
          Paint()
            ..style = PaintingStyle.stroke
            ..strokeWidth = 1.6 * px
            ..color = _ice.withValues(alpha: (1 - ph) * 0.7),
        );
      }
    }

    // One-shot burst (pop-in / hop): sparks fly out in a ring and fade.
    final t = shot;
    if (t != null) {
      final e = Curves.easeOutCubic.transform(t);
      for (var i = 0; i < 12; i++) {
        final a = i / 12 * math.pi * 2 + 0.3;
        final d = (0.06 + (i.isEven ? 0.5 : 0.34) * e) * unit;
        final s = (4.5 - 3 * t) * px;
        paint.color = (i % 3 == 0 ? const Color(0xFFFFE08A) : _ice).withValues(
          alpha: (1 - t).clamp(0.0, 1.0),
        );
        canvas.drawRect(
          Rect.fromCenter(
            center: gem.translate(math.cos(a) * d, math.sin(a) * d),
            width: s,
            height: s,
          ),
          paint,
        );
      }
    }
  }

  @override
  bool shouldRepaint(covariant _WickFxPainter old) =>
      old.tau != tau ||
      old.mood != mood ||
      old.shot != shot ||
      old.gem != gem ||
      old.unit != unit;
}

// ── Typewriter ───────────────────────────────────────────────

/// Reveals [text] letter by letter. [instant] shows it whole at once (a tap
/// on the card, or the platform's reduce-motion setting). Driven by an
/// [AnimationController], not a Timer, so widget tests can step it and no
/// timer is left pending.
class TypewriterText extends StatefulWidget {
  final String text;
  final TextStyle style;
  final bool instant;

  /// Told when the words start arriving (true) and when the last one is
  /// there (false) — the guide talks only while this is true.
  final ValueChanged<bool>? onTalking;

  const TypewriterText({
    super.key,
    required this.text,
    required this.style,
    this.instant = false,
    this.onTalking,
  });

  /// Milliseconds per character.
  static const msPerChar = 16;

  @override
  State<TypewriterText> createState() => _TypewriterTextState();
}

class _TypewriterTextState extends State<TypewriterText>
    with SingleTickerProviderStateMixin {
  late final AnimationController _c = AnimationController(vsync: this);

  Duration get _duration => Duration(
    milliseconds: (widget.text.length * TypewriterText.msPerChar).clamp(
      200,
      2200,
    ),
  );

  @override
  void initState() {
    super.initState();
    _c.addStatusListener((st) {
      if (st == AnimationStatus.completed) _talk(false);
    });
    _restart();
  }

  void _restart() {
    _c.duration = _duration;
    if (widget.instant) {
      _c.value = 1;
    } else {
      _c.forward(from: 0);
      _talk(true);
    }
  }

  bool _talking = false;

  /// Reported after the frame: the first call comes from initState, while the
  /// parent is still building, and must not call its setState then.
  void _talk(bool on) {
    if (_talking == on) return;
    _talking = on;
    final cb = widget.onTalking;
    if (cb == null) return;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) cb(on);
    });
  }

  @override
  void didUpdateWidget(covariant TypewriterText old) {
    super.didUpdateWidget(old);
    if (old.text != widget.text) {
      _restart();
    } else if (widget.instant && !old.instant) {
      _c.value = 1;
      _talk(false);
    }
  }

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final reduce = MediaQuery.maybeDisableAnimationsOf(context) ?? false;
    return AnimatedBuilder(
      animation: _c,
      builder: (context, _) {
        final n = (reduce || widget.instant)
            ? widget.text.length
            : (widget.text.length * _c.value).round();
        // ONE Text holding the whole string, the unrevealed tail merely
        // transparent: the card never grows line by line while the words
        // arrive, and the full text is always in the tree (finders, screen
        // readers).
        return Text.rich(
          TextSpan(
            style: widget.style,
            children: [
              TextSpan(text: widget.text.substring(0, n)),
              TextSpan(
                text: widget.text.substring(n),
                style: const TextStyle(color: Color(0x00000000)),
              ),
            ],
          ),
        );
      },
    );
  }
}

// ── Chapter-complete banner ──────────────────────────────────

/// The reward beat when a chapter ends: fanfare, a burst of gold sparks, Wick
/// cheering, the chapter ticked off. Purely celebratory — it hands out
/// nothing, so it cannot touch the Era-I economy (docs/balancing.md).
/// Dismisses itself after [hold]; a tap dismisses it early.
class IntroChapterBanner extends StatefulWidget {
  final IntroChapter chapter;
  final VoidCallback onDone;
  final Duration hold;

  const IntroChapterBanner({
    super.key,
    required this.chapter,
    required this.onDone,
    this.hold = const Duration(milliseconds: 2800),
  });

  @override
  State<IntroChapterBanner> createState() => _IntroChapterBannerState();
}

class _IntroChapterBannerState extends State<IntroChapterBanner>
    with SingleTickerProviderStateMixin {
  late final AnimationController _c;
  bool _done = false;

  @override
  void initState() {
    super.initState();
    _c = AnimationController(vsync: this, duration: widget.hold)
      ..addStatusListener((s) {
        if (s == AnimationStatus.completed) _finish();
      })
      ..forward();
    Feel.fanfare();
    Feel.snap(fits: true);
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

  @override
  Widget build(BuildContext context) {
    final next = widget.chapter.index + 1 < IntroChapter.count
        ? IntroChapter.values[widget.chapter.index + 1]
        : null;
    return Positioned.fill(
      child: GestureDetector(
        behavior: HitTestBehavior.opaque,
        onTap: _finish,
        child: AnimatedBuilder(
          animation: _c,
          builder: (context, _) {
            final v = _c.value;
            // In over the first 14 %, out over the last 14 %.
            final slide = Curves.easeOutBack.transform(
              (v / 0.14).clamp(0.0, 1.0),
            );
            final fade = (1 - ((v - 0.86) / 0.14)).clamp(0.0, 1.0);
            return Opacity(
              opacity: fade,
              child: Stack(
                children: [
                  Positioned.fill(
                    child: IgnorePointer(
                      child: CustomPaint(painter: _SparkPainter(v)),
                    ),
                  ),
                  Align(
                    alignment: Alignment.topCenter,
                    child: Transform.translate(
                      offset: Offset(0, (1 - slide) * -120 + 56),
                      child: ConstrainedBox(
                        constraints: const BoxConstraints(maxWidth: 420),
                        child: uiCard(
                          padding: const EdgeInsets.fromLTRB(14, 10, 18, 12),
                          child: Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              const WickCompanion(
                                mood: WickMood.cheer,
                                size: 50,
                              ),
                              const SizedBox(width: 12),
                              Flexible(
                                child: Column(
                                  mainAxisSize: MainAxisSize.min,
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text(
                                      'CHAPTER ${widget.chapter.number} COMPLETE',
                                      style: TextStyle(
                                        fontSize: 10,
                                        letterSpacing: 1.1,
                                        color: UiPalette.accent,
                                      ),
                                    ),
                                    const SizedBox(height: 3),
                                    Text(
                                      widget.chapter.title,
                                      style: Ui.title(
                                        size: 17,
                                      ).copyWith(color: UiPalette.text),
                                    ),
                                    if (next != null) ...[
                                      const SizedBox(height: 3),
                                      Text(
                                        'Next: ${next.title}',
                                        style: Ui.label(
                                          size: 11,
                                        ).copyWith(color: UiPalette.textSoft),
                                      ),
                                    ],
                                  ],
                                ),
                              ),
                            ],
                          ),
                        ),
                      ),
                    ),
                  ),
                ],
              ),
            );
          },
        ),
      ),
    );
  }
}

/// Square gold sparks flying up and out from the banner's position — square
/// on purpose, the game's pixel look has no round confetti.
class _SparkPainter extends CustomPainter {
  final double v;
  const _SparkPainter(this.v);

  @override
  void paint(Canvas canvas, Size size) {
    final rng = math.Random(7);
    final origin = Offset(size.width / 2, 100);
    final t = (v / 0.6).clamp(0.0, 1.0);
    if (t >= 1) return;
    for (var i = 0; i < 22; i++) {
      final ang =
          -math.pi * (0.1 + rng.nextDouble() * 0.8) * (i.isEven ? 1 : -1);
      final speed = 90 + rng.nextDouble() * 170;
      final dx = math.cos(ang) * speed * t;
      final dy = math.sin(ang).abs() * -speed * t * 0.55 + 260 * t * t * 0.5;
      final s = 4.0 + rng.nextDouble() * 4;
      canvas.drawRect(
        Rect.fromCenter(center: origin.translate(dx, dy), width: s, height: s),
        Paint()
          ..color =
              (i % 3 == 0
                      ? Color.lerp(UiPalette.gold, Colors.white, 0.4)!
                      : UiPalette.gold)
                  .withValues(alpha: 1 - t),
      );
    }
  }

  @override
  bool shouldRepaint(covariant _SparkPainter old) => old.v != v;
}
