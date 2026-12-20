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
  /// Idle: gentle bob, blinks now and then.
  calm,

  /// Leans toward the lit target — used while a step waits for a tap.
  point,

  /// Bounces with happy-closed eyes — a step or chapter was just finished.
  cheer,
}

class WickCompanion extends StatefulWidget {
  final WickMood mood;
  final double size;

  const WickCompanion({super.key, this.mood = WickMood.calm, this.size = 56});

  @override
  State<WickCompanion> createState() => _WickCompanionState();
}

class _WickCompanionState extends State<WickCompanion>
    with SingleTickerProviderStateMixin {
  late final AnimationController _c = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 2600),
  )..repeat();

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  // Where the staff's gem sits on the rendered wizard (fraction of the image).
  static const _gem = Offset(0.478, 0.439);

  @override
  Widget build(BuildContext context) {
    final w = widget.size;
    final h = widget.size * 1.15;
    return SizedBox(
      width: w,
      height: h,
      child: RepaintBoundary(
        child: AnimatedBuilder(
          animation: _c,
          builder: (context, _) {
            final tau = _c.value * math.pi * 2;
            final mood = widget.mood;
            final bob = switch (mood) {
              WickMood.calm => math.sin(tau) * h * 0.012,
              WickMood.point => math.sin(tau * 2) * h * 0.01,
              WickMood.cheer => -(math.sin(tau * 3)).abs() * h * 0.07,
            };
            final tilt = mood == WickMood.point
                ? 0.07 + math.sin(tau * 2) * 0.02
                : 0.0;
            // The image is 251:415, drawn bottom-centred at full height.
            final iw = h * 251 / 415;
            final ix = (w - iw) / 2;
            final glow = 0.55 + 0.45 * math.sin(tau * 2);
            final gx = ix + _gem.dx * iw;
            final gy = _gem.dy * h;
            return Transform.translate(
              offset: Offset(0, bob),
              child: Transform.rotate(
                angle: tilt,
                alignment: Alignment.bottomCenter,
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
                    // The live element: the staff's gem breathes light.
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
                                  alpha: 0.75 * glow,
                                ),
                                const Color(0x004FD0FF),
                              ],
                            ),
                          ),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            );
          },
        ),
      ),
    );
  }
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

  const TypewriterText({
    super.key,
    required this.text,
    required this.style,
    this.instant = false,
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
    _restart();
  }

  void _restart() {
    _c.duration = _duration;
    if (widget.instant) {
      _c.value = 1;
    } else {
      _c.forward(from: 0);
    }
  }

  @override
  void didUpdateWidget(covariant TypewriterText old) {
    super.didUpdateWidget(old);
    if (old.text != widget.text) {
      _restart();
    } else if (widget.instant && !old.instant) {
      _c.value = 1;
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
