import 'dart:math' as math;

import 'package:flutter/material.dart' hide Text;

import '../../../core/theme/ui_kit.dart';
import '../../../core/theme/ui_theme.dart';
import '../../../core/ui/motion.dart' show FxSwap;
import '../../../core/ui/pressable.dart';
import '../models/creature_enums.dart';
import '../../../core/theme/voxel_kit.dart' show vr;
import '../../../core/theme/game_icon_data.dart' show kEmojiToIcon;
import '../../../core/theme/voxel_icons.dart' show GameIcon;
import '../../../core/ui/game_text.dart';

/// THE TYPE CHART — "Ring, auswählbar" (user 2026-09-22, replacing the German
/// "Typen-Kreis" dialog): the ring of six types with Light and Shadow inside it,
/// but with the arrows of ONE type at a time. Every arrow at once was a tangle;
/// with a type picked, green arrows leave it (what it hits hard) and red arrows
/// arrive (what hits it hard), everything else fades to a faint web. The card on
/// the right says the same in words, with the multiplier next to each name.
///
/// Every number is [CreatureElement.multiplierVs] itself — the diagram draws no
/// value of its own, so it cannot disagree with the fight.
Future<void> showTypeChart(
  BuildContext context, {
  CreatureElement? initial,
  bool tutorialBanner = false,
}) => pushMenu(
  context,
  TypeChartScreen(initial: initial, tutorialBanner: tutorialBanner),
);

/// The eight real types, in the order the ring and the matrix use.
final List<CreatureElement> kChartTypes = [
  for (final e in CreatureElement.values)
    if (e != CreatureElement.neutral) e,
];

/// What [type] hits for more than ×1, strongest first.
List<CreatureElement> typesHitHard(CreatureElement type) => _sorted(
  kChartTypes.where((o) => type.multiplierVs(o) > 1),
  (o) => type.multiplierVs(o),
);

/// What [type] hits for less than ×1, mildest first.
List<CreatureElement> typesHitWeak(CreatureElement type) => _sorted(
  kChartTypes.where((o) => type.multiplierVs(o) < 1),
  (o) => type.multiplierVs(o),
);

/// What hits [type] for more than ×1, strongest first.
List<CreatureElement> typesHittingHard(CreatureElement type) => _sorted(
  kChartTypes.where((o) => o.multiplierVs(type) > 1),
  (o) => o.multiplierVs(type),
);

List<CreatureElement> _sorted(
  Iterable<CreatureElement> types,
  double Function(CreatureElement) by,
) => types.toList()
  // One fixed element order for every list, so "Weak against" and "Beaten by"
  // line up (user 2026-12-05); [by] is kept for call-site readability only.
  ..sort((a, b) => a.index.compareTo(b.index));

class TypeChartScreen extends StatefulWidget {
  /// The type selected when the page opens — in a fight, the enemy's own.
  final CreatureElement? initial;

  /// The tutorial's own one-line explainer at the top (user 2026-09-30: "die
  /// Kamera... nachschauen kann, was gegen was effektiv ist") — reached by
  /// tapping the battle screen's spotlit type-chart key after the "Not very
  /// effective" beat. Closing this screen (however it happens — there is no
  /// separate dismiss for the banner itself) is what the tutorial is
  /// actually waiting on, so the banner never blocks the ring underneath it.
  final bool tutorialBanner;

  const TypeChartScreen({super.key, this.initial, this.tutorialBanner = false});

  @override
  State<TypeChartScreen> createState() => _TypeChartScreenState();
}

class _TypeChartScreenState extends State<TypeChartScreen> {
  late CreatureElement _sel =
      widget.initial == null || widget.initial == CreatureElement.neutral
      ? CreatureElement.fire
      : widget.initial!;

  @override
  Widget build(BuildContext context) => MenuScaffold(
    title: 'Type chart',
    // The ring is a different Gebiet from the words explaining the type it
    // has selected (user 2026-09-29, "Trennlinien und Zonen gemischt",
    // app-wide), so it gets a [zoneBox] of its own. (MenuScaffold is the
    // one card now — no [pageCard] here.)
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (widget.tutorialBanner) ...[
          uiCard(
            padding: const EdgeInsets.all(10),
            deep: UiPalette.tanShadow,
            child: Text(
              'Look up what beats what here any time you need to. Close '
              'this once you are done.',
              style: Ui.label(size: 11).copyWith(color: UiPalette.text),
            ),
          ),
          const SizedBox(height: 10),
        ],
        Expanded(
          child: LayoutBuilder(
            builder: (context, c) => Row(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                // The ring scales to fit, so on a narrow phone it gives up the
                // width the words need (UI pass 2026-12-24).
                SizedBox(
                  width: (c.maxWidth * 0.5).clamp(250.0, 392.0),
                  child: zoneBox(
                    padding: const EdgeInsets.all(6),
                    child: _Ring(
                      selected: _sel,
                      onPick: (e) => setState(() => _sel = e),
                    ),
                  ),
                ),
                const SizedBox(width: 14),
                // Cross-fades to the newly picked type instead of snapping.
                Expanded(
                  child: FxSwap(
                    id: _sel,
                    child: _InfoCard(type: _sel),
                  ),
                ),
              ],
            ),
          ),
        ),
      ],
    ),
  );
}

// ── Multiplier colours: one set for the arrows, the pills and the legend ─────
const Color _kGreen = Color(0xFF1F8A4C);
const Color _kRed = Color(0xFFC0432B);

(Color bg, Color fg) _multColors(double v) {
  if (v >= 1.5) return (_kGreen, Colors.white);
  if (v > 1) return (const Color(0xFF8CCB63), const Color(0xFF16320C));
  if (v < 0.75) return (_kRed, Colors.white);
  if (v < 1) return (const Color(0xFFEBA55A), const Color(0xFF3A1F04));
  return (UiPalette.text.withValues(alpha: 0.10), UiPalette.textSoft);
}

String _mult(double v) => '×${v % 1 == 0 ? v.toInt() : v}';

/// The element's round badge — its colour, the same dark rim the type icon and
/// the monster shadows use, and the emoji.
// Just the icon, no coloured plate behind it (user 2026-11-30).
Widget _badge(CreatureElement e, double size) => SizedBox(
  width: size,
  height: size,
  child: Center(child: _icon(e, size * 0.8)),
);

/// The type's icon as a plain picture, centred in its box (no text line).
Widget _icon(CreatureElement e, double size) {
  final name = kEmojiToIcon[e.emoji];
  if (name == null) {
    return Text(e.emoji, style: TextStyle(fontSize: size, height: 1));
  }
  return GameIcon(name, size: size);
}

// ── The ring ─────────────────────────────────────────────────────────────────
/// Design space of the diagram; a [FittedBox] scales it into its card.
const Size _kDesign = Size(360, 340);
const Offset _kCentre = Offset(180, 170);
const double _kRingRadius = 128;
const double _kHubOffset = 38;

/// Where a type sits: the first six round the ring (Fire on top, clockwise, the
/// order they beat each other in), Light and Shadow inside it.
Offset _nodePos(CreatureElement e) {
  final i = kChartTypes.indexOf(e);
  if (i < 6) {
    const angles = [-90.0, -30.0, 30.0, 90.0, 150.0, 210.0];
    final a = angles[i] * math.pi / 180;
    return _kCentre + Offset(math.cos(a), math.sin(a)) * _kRingRadius;
  }
  return _kCentre + Offset(i == 6 ? -_kHubOffset : _kHubOffset, 0);
}

double _nodeRadius(CreatureElement e) => 22;

class _Ring extends StatelessWidget {
  final CreatureElement selected;
  final ValueChanged<CreatureElement> onPick;
  const _Ring({required this.selected, required this.onPick});

  @override
  Widget build(BuildContext context) => FittedBox(
    fit: BoxFit.contain,
    child: SizedBox.fromSize(
      size: _kDesign,
      child: Stack(
        children: [
          Positioned.fill(
            child: CustomPaint(
              painter: _ArrowPainter(selected, UiPalette.text),
            ),
          ),
          for (final e in kChartTypes) _node(e),
        ],
      ),
    ),
  );

  Widget _node(CreatureElement e) {
    final pos = _nodePos(e);
    final r = _nodeRadius(e);
    final on = e == selected;
    final d = (r + (on ? 5 : 0)) * 2;
    return Positioned(
      left: pos.dx - d / 2,
      top: pos.dy - d / 2,
      width: d,
      height: d,
      child: Pressable(
        onTap: () => onPick(e),
        // The picked type: a soft gold glow ring instead of a yellow box.
        child: Container(
          alignment: Alignment.center,
          decoration: on
              ? BoxDecoration(
                  shape: BoxShape.circle,
                  color: UiPalette.gold.withValues(alpha: 0.18),
                  border: Border.all(color: UiPalette.gold, width: 2),
                  boxShadow: [
                    BoxShadow(
                      color: UiPalette.gold.withValues(alpha: 0.55),
                      blurRadius: 10,
                      spreadRadius: 1,
                    ),
                  ],
                )
              : null,
          child: Container(
            width: r * 2,
            height: r * 2,
            alignment: Alignment.center,
            // Same size for all; Light/Shadow art is sparser, so it gets a
            // small boost to carry the same visual weight.
            child: Transform.scale(
              scale: kChartTypes.indexOf(e) < 6 ? 1.5 : 1.2,
              child: _icon(e, 28),
            ),
          ),
        ),
      ),
    );
  }
}

/// The arrows. For the selected type: green out to everything it hits harder
/// than ×1, red in from everything that hits it harder than ×1. Every other
/// Only the active arrows are drawn.
/// Each arrow bows a little to its right, so the two arrows of a pair that beat
/// each other (Light and Shadow) do not lie on top of one another.
class _ArrowPainter extends CustomPainter {
  final CreatureElement selected;
  final Color ink;
  const _ArrowPainter(this.selected, this.ink);

  /// One arrow-pixel in design units: fine, so the line stays slender.
  static const double _u = 2;

  @override
  void paint(Canvas canvas, Size size) {
    final fill = Paint()..isAntiAlias = false;
    final rim = Paint()..isAntiAlias = false;

    void cell(int x, int y, int s, Paint p) =>
        canvas.drawRect(Rect.fromLTWH(x * _u, y * _u, s * _u, s * _u), p);

    // Connected grid line from [a] to [b] (Bresenham), [s] cells thick.
    void line((int, int) a, (int, int) b, int s, Paint p, int pad) {
      var (x0, y0) = a;
      final (x1, y1) = b;
      final dx = (x1 - x0).abs(), dy = -(y1 - y0).abs();
      final sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1;
      var e = dx + dy;
      while (true) {
        cell(x0 - pad, y0 - pad, s + 2 * pad, p);
        if (x0 == x1 && y0 == y1) break;
        final e2 = 2 * e;
        if (e2 >= dy) {
          e += dy;
          x0 += sx;
        }
        if (e2 <= dx) {
          e += dx;
          y0 += sy;
        }
      }
    }

    void head(Offset tip, Offset u, Paint p, double len, double wid) {
      final n = Offset(-u.dy, u.dx);
      final back = tip - u * len;
      final a = tip, b = back + n * wid, c = back - n * wid;
      double sg(Offset p1, Offset p2, Offset p3) =>
          (p1.dx - p3.dx) * (p2.dy - p3.dy) - (p2.dx - p3.dx) * (p1.dy - p3.dy);
      final minX = [a.dx, b.dx, c.dx].reduce(math.min).floor();
      final maxX = [a.dx, b.dx, c.dx].reduce(math.max).ceil();
      final minY = [a.dy, b.dy, c.dy].reduce(math.min).floor();
      final maxY = [a.dy, b.dy, c.dy].reduce(math.max).ceil();
      for (var x = minX; x <= maxX; x++) {
        for (var y = minY; y <= maxY; y++) {
          final q = Offset(x + .5, y + .5);
          final d1 = sg(q, a, b), d2 = sg(q, b, c), d3 = sg(q, c, a);
          final neg = d1 < 0 || d2 < 0 || d3 < 0;
          final pos = d1 > 0 || d2 > 0 || d3 > 0;
          if (!(neg && pos)) cell(x, y, 1, p);
        }
      }
    }

    void arrow(CreatureElement a, CreatureElement b, Color color, int w) {
      final p1 = _nodePos(a), p2 = _nodePos(b);
      final d = p2 - p1;
      final dir = d / d.distance;
      final s = (p1 + dir * (_nodeRadius(a) + 4)) / _u;
      final e = (p2 - dir * (_nodeRadius(b) + 6)) / _u;
      fill.color = color;
      rim.color = Color.lerp(color, Colors.black, 0.5)!;
      // A straight line in clean pixel steps, ending where the head begins.
      final tu = (e - s) / (e - s).distance;
      final from = (s.dx.round(), s.dy.round());
      final bodyEnd = e - tu * 5;
      final to = (bodyEnd.dx.round(), bodyEnd.dy.round());
      line(from, to, w, rim, 1);
      line(from, to, w, fill, 0);
      head(e + tu * 0.8, tu, rim, 8.4, 3.8);
      head(e, tu, fill, 7, 2.8);
    }

    for (final b in kChartTypes) {
      final out = selected.multiplierVs(b);
      if (b != selected && out > 1) {
        arrow(selected, b, _kGreen, 1);
      }
      final into = b.multiplierVs(selected);
      if (b != selected && into > 1) {
        arrow(b, selected, _kRed, 1);
      }
    }
  }

  @override
  bool shouldRepaint(_ArrowPainter old) =>
      old.selected != selected || old.ink != ink;
}

// ── The words ────────────────────────────────────────────────────────────────
class _InfoCard extends StatelessWidget {
  final CreatureElement type;
  const _InfoCard({required this.type});

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.fromLTRB(16, 14, 16, 12),
    child: SingleChildScrollView(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              _badge(type, 40),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      type.label,
                      style: Ui.value(size: 22).copyWith(color: UiPalette.text),
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          _section(
            'Strong against',
            _kGreen,
            typesHitHard(type),
            (o) => type.multiplierVs(o),
          ),
          _section(
            'Weak against',
            const Color(0xFFEBA55A),
            typesHitWeak(type),
            (o) => type.multiplierVs(o),
          ),
          _section(
            'Beaten by',
            _kRed,
            typesHittingHard(type),
            (o) => o.multiplierVs(type),
          ),
        ],
      ),
    ),
  );

  Widget _section(
    String label,
    Color dot,
    List<CreatureElement> types,
    double Function(CreatureElement) value,
  ) {
    if (types.isEmpty) return const SizedBox.shrink();
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                width: 10,
                height: 10,
                decoration: BoxDecoration(color: dot, borderRadius: vr(3)),
              ),
              const SizedBox(width: 6),
              Text(
                label.toUpperCase(),
                style: TextStyle(
                  fontSize: 11,
                  fontWeight: FontWeight.w400,
                  letterSpacing: 1.1,
                  color: UiPalette.accent,
                ),
              ),
            ],
          ),
          const SizedBox(height: 5),
          Wrap(
            spacing: 6,
            runSpacing: 5,
            children: [for (final o in types) _pill(o, value(o))],
          ),
        ],
      ),
    );
  }

  Widget _pill(CreatureElement e, double v) {
    final (bg, fg) = _multColors(v);
    return Container(
      padding: const EdgeInsets.fromLTRB(5, 4, 9, 4),
      decoration: raisedTile(radius: 14),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          _badge(e, 24),
          const SizedBox(width: 6),
          Text(
            e.label,
            style: Ui.label(size: 13).copyWith(color: UiPalette.text),
          ),
          const SizedBox(width: 6),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 1),
            decoration: BoxDecoration(color: bg, borderRadius: vr(9)),
            child: Text(
              _mult(v),
              style: Ui.value(size: 11).copyWith(color: fg),
            ),
          ),
        ],
      ),
    );
  }
}
