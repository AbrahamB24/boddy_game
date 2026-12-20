import 'dart:math' as math;

import 'package:flutter/material.dart' hide Text;

import '../../core/theme/ui_kit.dart';
import '../../core/theme/ui_theme.dart';
import '../../core/ui/pressable.dart';
import '../../core/theme/voxel_kit.dart' show vr;
import '../../core/ui/game_text.dart';

// ── Tutorial spotlight ────────────────────────────────────────
// The guided intro (user design 2026-07-17) highlights exactly ONE control at
// a time: the target stays bright and tappable, everything else is dimmed AND
// dead. That second half is the point — a tutorial that merely *suggests*
// where to tap still lets a new player wander into screens the script hasn't
// explained yet, and then the script is narrating a state it isn't in.
//
// Two layers do two different jobs now (2026-09-30 rework): a single
// CustomPainter draws the DIMMING, as one seamless fill-with-a-hole so there
// is no seam for two abutting rectangles to show (user report: "teilweise
// sieht man die Übergänge von den Boxen") — and four INVISIBLE rects around
// the hole still do the actual tap-blocking, so target hit-testing still
// needs no custom render object: the gap between them IS the interactive
// hole, and pointers over the target never meet the overlay at all.

/// Registry of spotlight anchors. Screens hang a [GlobalKey] per highlight
/// target on their widgets and look it up here by a stable name, so the
/// intro flow can say "highlight 'build-target-row'" without the two
/// screens knowing each other.
class IntroSpotlightAnchors {
  IntroSpotlightAnchors._();

  static final Map<String, GlobalKey> _keys = {};

  /// The key for [name], created on first use. Using the same name from the
  /// overlay and from the target widget is the whole contract.
  static GlobalKey of(String name) => _keys.putIfAbsent(name, GlobalKey.new);
}

/// Dims and dead-zones everything except the widget carrying
/// [IntroSpotlightAnchors.of(anchorName)]. Layer it as the LAST child of a
/// screen-level [Stack] (so it sits above the content it gates).
///
/// While the anchor hasn't been laid out yet (first frame, target off-screen
/// in a scrollable) the whole screen is dimmed-but-dead: better to briefly
/// block everything than to let a frame of unguarded taps through.
class IntroSpotlightOverlay extends StatefulWidget {
  /// Name of the anchor to highlight — see [IntroSpotlightAnchors.of].
  final String anchorName;

  /// One short line of guidance, drawn near the hole.
  final String? hint;

  /// Breathing room around the target's own bounds.
  final double padding;

  /// Draws the glow frame as a circle instead of a rounded rectangle — for a
  /// round target (the overworld's own disc nodes, user 2026-09-02: "der
  /// Button ist nicht richtig markiert" over a square glow sitting on a
  /// circular node) a facet border reads as a mismatched shape rather than a
  /// highlight.
  final bool circular;

  /// Tapping the DIMMED area (not the hole) runs this instead of doing
  /// nothing — used by a screen's own sequential callouts ("turn order →
  /// AP → actions → HP") to advance on any tap, since the highlighted
  /// target itself is sometimes a real button the callout must not trigger
  /// (see battle_screen.dart's action-row explanation). Null keeps the
  /// original behaviour: the scrim only ever blocks.
  final VoidCallback? onScrimTap;

  /// False draws no gold glow ring around the hole at all — only the hint
  /// text near it. For an explainer that has no real target to point at
  /// (battle_screen.dart's "Miss" concept explainer, anchored to
  /// 'battle-hp' purely so the text has somewhere to sit near, not because
  /// the player's own monster is actually relevant — user 2026-09-30: "Hier
  /// musst du nicht das eigene Monster highlighten"): a glow ring around it
  /// would wrongly suggest the monster itself is what the text is about.
  final bool showRing;

  /// False makes the dimming fully transparent — everywhere outside the
  /// hole is still dead (taps absorbed), just not visually darkened. For
  /// the same "Miss" explainer as [showRing] (user 2026-09-30: "nur der
  /// Text ist gehighlighted, sonst nichts") — with nothing to ring, darkening
  /// the whole screen just to show one line of text has nothing to justify
  /// it either.
  final bool dim;

  /// Puts the hint INSIDE the top of the hole instead of above/below it — for
  /// a target so big (a building on the map, zoomed in) that there is no free
  /// band beside it, where the bubble used to slide up under the narration
  /// card and half disappear (live QA 2026-11-25).
  final bool hintInside;

  /// Puts the hint BESIDE the hole (left of it, or right when there is no room
  /// there) instead of above/below — for a hole whose neighbours above and
  /// below carry text the bubble would cover (the overworld Fight button over
  /// the enemy name, the bait row over Cancel; pro pass 2026-11-26).
  final bool hintBeside;

  const IntroSpotlightOverlay({
    super.key,
    required this.anchorName,
    this.hint,
    this.padding = 6,
    this.circular = false,
    this.onScrimTap,
    this.showRing = true,
    this.dim = true,
    this.hintInside = false,
    this.hintBeside = false,
  });

  @override
  State<IntroSpotlightOverlay> createState() => _IntroSpotlightOverlayState();
}

class _IntroSpotlightOverlayState extends State<IntroSpotlightOverlay>
    with TickerProviderStateMixin {
  Rect? _hole;

  /// Drives the ring's pulse and the ghost hand's tap loop (redesign
  /// 2026-12-11). One loop, 1.6 s.
  late final AnimationController _pulse = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 1600),
  )..repeat();

  /// Runs once per target: after [kIdleNudge] without the player pressing
  /// anything (the target is still there) the cue gets louder — a bigger,
  /// faster hand and a stronger ring — so nobody sits in front of a lit
  /// button wondering what is wanted.
  static const kIdleNudge = Duration(seconds: 14);
  late final AnimationController _idle = AnimationController(
    vsync: this,
    duration: kIdleNudge,
  )..forward();

  @override
  void didUpdateWidget(covariant IntroSpotlightOverlay old) {
    super.didUpdateWidget(old);
    if (old.anchorName != widget.anchorName) _idle.forward(from: 0);
  }

  @override
  void dispose() {
    _pulse.dispose();
    _idle.dispose();
    super.dispose();
  }

  /// This overlay's OWN box, re-measured alongside [_hole] — [_hintLabel]
  /// positions the bubble against this, not [MediaQuery]'s screen size (user
  /// 2026-10-01, screenshot of the healing-hut-heal-action hint cut off at
  /// the real screen edge): this overlay sits inside the building dialog's
  /// own `Stack`, which is WIDTH-CAPPED well short of the screen
  /// (building_detail_dialog.dart's `SizedBox(width: ...clamp(360, 728))`),
  /// so `Positioned.fill` here only ever spans that narrower box. Clamping
  /// the bubble's `left` against the full screen width let it sit past this
  /// box's own right edge — still a valid position in the Stack's unclipped
  /// coordinate space, just one the dialog never actually occupies on
  /// screen.
  Size? _overlaySize;

  @override
  void initState() {
    super.initState();
    _scheduleMeasure();
  }

  /// Re-measures after EVERY rendered frame, not after every overlay build:
  /// the anchor can move without this widget rebuilding at all (panning an
  /// InteractiveViewer repaints via its own transform listenable), and a
  /// build-time measurement would leave the hole behind. Post-frame
  /// callbacks don't request frames, so an idle app costs nothing — and when
  /// nothing renders, nothing has moved.
  void _scheduleMeasure() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      _measure();
      _scheduleMeasure();
    });
  }

  @override
  Widget build(BuildContext context) {
    final hole = _hole;
    const transparent = Color(0x00000000);

    return Positioned.fill(
      child: Stack(
        children: [
          // THE DIMMING — one painted mask, hole and all, so there is no
          // seam between two abutting pieces the way four separately
          // coloured Positioned rects could show one.
          // Only a tap-anywhere callout dims; where the player has to press
          // something the hand points at it and the rest stays bright — it is
          // still dead (user 2026-12-12).
          if (widget.dim && widget.onScrimTap != null)
            Positioned.fill(
              child: IgnorePointer(
                child: CustomPaint(
                  painter: _HolePainter(hole: hole, circular: widget.circular),
                ),
              ),
            ),
          // THE TAP-BLOCKING — invisible, and still four rects around the
          // hole rather than one painted region: the gap between them is
          // what makes the hole genuinely interactive with no custom
          // hit-testing at all.
          if (hole == null)
            _Scrim(color: transparent, onTap: widget.onScrimTap)
          else ...[
            Positioned(
              left: 0,
              top: 0,
              right: 0,
              height: hole.top,
              child: _Scrim(color: transparent, onTap: widget.onScrimTap),
            ),
            Positioned(
              left: 0,
              top: hole.bottom,
              right: 0,
              bottom: 0,
              child: _Scrim(color: transparent, onTap: widget.onScrimTap),
            ),
            Positioned(
              left: 0,
              top: hole.top,
              width: hole.left,
              height: hole.height,
              child: _Scrim(color: transparent, onTap: widget.onScrimTap),
            ),
            Positioned(
              left: hole.right,
              top: hole.top,
              right: 0,
              height: hole.height,
              child: _Scrim(color: transparent, onTap: widget.onScrimTap),
            ),
            // Glow frame around the hole — draws attention without
            // intercepting the pointer. The kit's gold, and a rounded
            // rectangle rather than Ui's facet: nothing else in the
            // redesigned UI is bevelled any more, so a facet read as a
            // leftover from the old chrome (2026-09-21).
            if (widget.showRing) _pulsingRing(hole),
            // The ghost hand shows the gesture. Only where a plain tap on the
            // target is the whole job (not on a tap-anywhere callout).
            if (widget.showRing && widget.onScrimTap == null) _ghostHand(hole),
            if (widget.hint != null) _hintLabel(context, hole),
          ],
        ],
      ),
    );
  }

  /// The gold frame, breathing: a second, wider ring swells out of it and
  /// fades once per loop; after the idle nudge both get stronger and quicker.
  Widget _pulsingRing(Rect hole) => Positioned.fromRect(
    rect: hole,
    child: IgnorePointer(
      child: RepaintBoundary(
        child: AnimatedBuilder(
          animation: Listenable.merge([_pulse, _idle]),
          builder: (context, _) {
            final nudge = _idle.isCompleted;
            final t = nudge ? (_pulse.value * 1.6) % 1.0 : _pulse.value;
            final grow = Curves.easeOut.transform(t);
            final ShapeBorder Function(double w, Color c) border =
                widget.circular
                ? (w, c) => CircleBorder(
                    side: BorderSide(color: c, width: w),
                  )
                : (w, c) => RoundedRectangleBorder(
                    borderRadius: vr(12),
                    side: BorderSide(color: c, width: w),
                  );
            return Stack(
              clipBehavior: Clip.none,
              children: [
                // Outgoing wave.
                Positioned(
                  left: -grow * (nudge ? 16 : 10),
                  top: -grow * (nudge ? 16 : 10),
                  right: -grow * (nudge ? 16 : 10),
                  bottom: -grow * (nudge ? 16 : 10),
                  child: DecoratedBox(
                    decoration: ShapeDecoration(
                      shape: border(
                        2,
                        UiPalette.gold.withValues(
                          alpha: (nudge ? 0.9 : 0.6) * (1 - grow),
                        ),
                      ),
                    ),
                  ),
                ),
                // The steady frame.
                Positioned.fill(
                  child: DecoratedBox(
                    decoration: ShapeDecoration(
                      shape: border(2.5, UiPalette.gold),
                    ),
                  ),
                ),
              ],
            );
          },
        ),
      ),
    ),
  );

  /// A translucent pointing hand that taps the lower-right of the hole in a
  /// loop (press down at the middle of the loop). Bigger after the idle nudge.
  Widget _ghostHand(Rect hole) {
    final size = _idle.isCompleted ? 48.0 : 38.0;
    return AnimatedBuilder(
      animation: Listenable.merge([_pulse, _idle]),
      builder: (context, _) {
        final t = _pulse.value;
        // 0..0.5 glide in, 0.5..0.65 press, rest glide out.
        final press = t < 0.5
            ? Curves.easeInOut.transform(t / 0.5)
            : t < 0.65
            ? 1.0
            : 1 - Curves.easeInOut.transform((t - 0.65) / 0.35);
        final target = Offset(
          hole.center.dx + math.min(hole.width * 0.18, 22),
          hole.center.dy + math.min(hole.height * 0.18, 16),
        );
        final pos = target + Offset(14, 18) * (1 - press);
        final pressed = t >= 0.5 && t < 0.65;
        return Positioned(
          left: pos.dx - size * 0.3,
          top: pos.dy - size * 0.1,
          child: IgnorePointer(
            child: Opacity(
              opacity: 0.35 + 0.55 * press,
              child: Transform.scale(
                scale: pressed ? 0.88 : 1,
                child: Icon(
                  Icons.touch_app,
                  size: size,
                  color: Colors.white,
                  shadows: const [
                    Shadow(color: Color(0xCC000000), blurRadius: 6),
                  ],
                ),
              ),
            ),
          ),
        );
      },
    );
  }

  void _measure() {
    if (!mounted) return;
    final targetContext = IntroSpotlightAnchors.of(
      widget.anchorName,
    ).currentContext;
    final box = targetContext?.findRenderObject() as RenderBox?;
    final overlayBox = context.findRenderObject() as RenderBox?;
    Rect? next;
    if (box != null &&
        box.hasSize &&
        overlayBox != null &&
        overlayBox.hasSize) {
      // Map BOTH corners through localToGlobal rather than taking the
      // target's own (unscaled) box.size — every other anchor in the game
      // sits in a 1:1 layout, where those are the same rect, but the
      // overworld's nodes live inside an InteractiveViewer's zoom (user
      // 2026-09-03: "Die Markierung ist an der falschen Position"). Taking
      // box.size there under-measured the node at whatever the viewer's
      // scale was, leaving the hole sized for the UNZOOMED node and
      // anchored only at its top-left corner.
      final topLeft = box.localToGlobal(Offset.zero, ancestor: overlayBox);
      final bottomRight = box.localToGlobal(
        Offset(box.size.width, box.size.height),
        ancestor: overlayBox,
      );
      next = Rect.fromPoints(topLeft, bottomRight).inflate(widget.padding);
    }
    final nextSize = overlayBox != null && overlayBox.hasSize
        ? overlayBox.size
        : null;
    if (next != _hole || nextSize != _overlaySize) {
      setState(() {
        _hole = next;
        _overlaySize = nextSize;
      });
    }
  }

  /// Hint below the hole, or above it when the hole is in the bottom half —
  /// wherever there's room to read. PINNED to the hole horizontally (user
  /// 2026-09-30: "an den Button anheften (mit etwas space) und nicht
  /// zentriert") rather than centred across the full screen width — for a
  /// target off to one side (the Map tile in a bottom corner, say) a
  /// screen-centred bubble used to float nowhere near what it's talking
  /// about.
  Widget _hintLabel(BuildContext context, Rect hole) {
    // This overlay's OWN box, not the screen's — see [_overlaySize]'s doc
    // comment on why the two differ for an overlay drawn inside a
    // width-capped dialog.
    final size = _overlaySize ?? MediaQuery.sizeOf(context);
    final below = hole.bottom < size.height * 0.6;
    const margin = 16.0;
    final maxWidth = math.min(260.0, size.width - margin * 2);
    var left = (hole.center.dx - maxWidth / 2).clamp(
      margin,
      size.width - maxWidth - margin,
    );
    var bubbleW = maxWidth;
    if (widget.hintBeside) {
      final roomLeft = hole.left - margin - 10;
      final roomRight = size.width - hole.right - margin - 10;
      if (roomLeft >= 120 || roomLeft >= roomRight) {
        bubbleW = math.min(maxWidth, roomLeft);
        left = hole.left - 10 - bubbleW;
      } else {
        bubbleW = math.min(maxWidth, roomRight);
        left = hole.right + 10;
      }
    }
    return Positioned(
      left: left,
      width: bubbleW,
      top: widget.hintBeside
          ? (hole.center.dy - 22).clamp(8.0, size.height - 60)
          : widget.hintInside
          // On a short screen the narration card pinned above hides the top of
          // the hole, so the bubble sits in its lower part instead.
          ? (size.height < 380
                ? (hole.bottom - 70).clamp(hole.top + 12, size.height - 70)
                : hole.top + 12)
          : below
          ? hole.bottom + 10
          : null,
      bottom: widget.hintBeside || widget.hintInside || below
          ? null
          : size.height - hole.top + 10,
      child: IgnorePointer(
        // The same paper the guide card is made of, so the hint reads as
        // the card still talking rather than as a second voice
        // (2026-09-21). A [raisedTile] and not a full [uiCard]: it is
        // one line, and the card's iso-grid pattern under that much
        // whitespace looks like a card that failed to fill.
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 9),
          decoration: raisedTile(lit: true, radius: 12),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(
                widget.hint!,
                textAlign: TextAlign.center,
                style: Ui.label(size: 12).copyWith(color: UiPalette.text),
              ),
              // A callout dismissed by tapping the dimmed area used to say
              // nothing about that, so a new player had no way to know how to
              // move on (live QA 2026-11-25) — the cue only appears where a
              // scrim tap really does advance.
              if (widget.onScrimTap != null) ...[
                const SizedBox(height: 4),
                Text(
                  'Tap anywhere to continue',
                  textAlign: TextAlign.center,
                  style: Ui.label(size: 9).copyWith(
                    color: UiPalette.textSoft,
                    fontStyle: FontStyle.italic,
                  ),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}

/// A screen-wide dead zone with NO hole and NO darkening — blocks every tap
/// without hiding anything underneath. For a moment with nothing to press
/// and nothing to point at (user 2026-09-30, battle_screen's own enemy-turn
/// window while its scripted fight runs: "während den Attacken soll der
/// ganze Screen frei sein (nicht abgedunkelt) aber ich kann nichts anwählen,
/// bis der nächste Tutorialschritt kommt") — [IntroSpotlightOverlay] would
/// have nothing to anchor a hole to here, and darkening the screen just to
/// show nothing would hide the very animation the player is meant to watch.
class IntroBlockOverlay extends StatelessWidget {
  const IntroBlockOverlay({super.key});

  @override
  Widget build(BuildContext context) =>
      const Positioned.fill(child: _Scrim(color: Color(0x00000000)));
}

/// Paints [UiPalette.dim] everywhere in the widget's bounds EXCEPT [hole]
/// (a plain rect, or a circle when [circular]) — ONE fill with a hole erased
/// out of it via `saveLayer` + `BlendMode.clear`, so there is no seam for two
/// separately-drawn pieces to ever show at their shared edge the way the
/// previous four-rectangle scrim could.
///
/// NOT `Path.combine(PathOperation.difference, …)` — tried first, since it's
/// the obvious one-call way to cut a hole in a path. It compiles and runs
/// with no error, but on this Flutter/CanvasKit web build it does not
/// reliably return "outer minus hole": across otherwise-identical runs it
/// was observed to return the unmodified outer path (hole not cut, like
/// there were no hole at all) AND, separately, something that painted
/// nothing at all — confirmed with a debugPrint of the actual masked path
/// landing in Chrome's own console, not just inferred from the screenshot.
/// `saveLayer`/`BlendMode.clear` needs no path-ops support at all — it is
/// the standard, broadly-supported technique for this exact "dim everything
/// except a hole" shape, used by most spotlight/coach-mark packages.
class _HolePainter extends CustomPainter {
  final Rect? hole;
  final bool circular;
  const _HolePainter({required this.hole, required this.circular});

  @override
  void paint(Canvas canvas, Size size) {
    final rect = Offset.zero & size;
    canvas.saveLayer(rect, Paint());
    canvas.drawRect(rect, Paint()..color = UiPalette.dim);
    final h = hole;
    if (h != null) {
      final erase = Paint()..blendMode = BlendMode.clear;
      if (circular) {
        canvas.drawOval(h, erase);
      } else {
        canvas.drawRect(h, erase);
      }
    }
    canvas.restore();
  }

  @override
  bool shouldRepaint(covariant _HolePainter oldDelegate) =>
      oldDelegate.hole != hole || oldDelegate.circular != circular;
}

/// One dimming rectangle that eats every pointer that lands on it. A bare
/// colored box would let taps fall through to the UI beneath; an
/// [AbsorbPointer] would need a gesture arena entry to win drags. Opaque
/// hit-test behavior with no recognizers swallows both.
class _Scrim extends StatelessWidget {
  final Color color;
  final VoidCallback? onTap;
  const _Scrim({required this.color, this.onTap});

  @override
  Widget build(BuildContext context) {
    // A pure dead zone (no real [onTap] — most spotlit steps) must not
    // animate as if it did something. `Pressable` keys its press feedback on
    // "onTap != null", and the old `onTap ?? () {}` here always satisfied
    // that, so tapping anywhere in the dimmed area played the same
    // darken+depth animation a real button gives, whether or not anything
    // happened (user report 2026-09-30: "Ich kann die abgedunkelten
    // Flächen anwählen. Es passiert nichts, ausser dass es einen Klickeffekt
    // gibt."). A bare GestureDetector still swallows the tap — nothing under
    // the scrim is reachable either way — it just gives no feedback when
    // there is nothing to give feedback ABOUT. Only the battle screen's
    // sequential callouts and its info hints pass a real [onTap], and keep
    // Pressable's animation, since tapping there genuinely advances them.
    if (onTap == null) {
      return GestureDetector(
        behavior: HitTestBehavior.opaque,
        onTap: () {},
        child: ColoredBox(color: color),
      );
    }
    return Pressable(
      behavior: HitTestBehavior.opaque,
      onTap: onTap!,
      child: ColoredBox(color: color),
    );
  }
}
