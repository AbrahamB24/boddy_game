import 'package:flutter/rendering.dart';
import 'package:flutter/widgets.dart';

/// THE LAYOUT SCALE of the whole app (UI pass 2026-12-24): one set of spacing
/// steps, one set of breakpoints, one minimum touch size. Screens read these
/// instead of inventing 7s and 13s, and every "small phone" decision hangs off
/// the same three numbers.
///
/// The game is landscape-only. The reference is 932x430; the smallest phone it
/// has to work on is 568x320 (iPhone SE 1st gen, small Androids), where pages
/// may scroll but must never clip, overlap or become unusable.

/// Spacing steps. Padding, gaps and margins come from this list.
abstract final class UiSpace {
  static const double xxs = 2;
  static const double xs = 4;
  static const double s = 6;
  static const double m = 8;
  static const double l = 12;
  static const double xl = 16;
  static const double xxl = 24;
}

/// Breakpoints, measured on the AVAILABLE size (a [LayoutBuilder]'s
/// constraints, or [MediaQuery.sizeOf] for screen-level chrome), never on a
/// device name.
abstract final class UiBreak {
  /// Below this width a layout is COMPACT: two columns get narrower, side
  /// panels shrink, header extras scale down. (568-699 px phones.)
  static const double compactWidth = 700;

  /// Above this width a layout is WIDE (a tablet, an unframed window): grids
  /// add columns, content is capped by `maxWidth` instead of stretching.
  static const double wideWidth = 1000;

  /// Below this height a layout is LOW (568x320, 640x360 at the border):
  /// headers and gaps shrink, bodies scroll, the primary button stays pinned.
  static const double lowHeight = 360;

  /// The height a menu BODY is laid out at, at least: below it the body
  /// scrolls instead of squeezing its Expanded children into overflow. It is
  /// the body height of a 360-px-high phone, the size every page was checked
  /// at before the 568x320 floor.
  static const double minBodyHeight = 240;
}

/// Touch targets. A tappable thing is at least [min] square; on a LOW screen
/// it may drop to [minLow], never below.
abstract final class UiTouch {
  static const double min = 44;
  static const double minLow = 40;

  /// The kit's button height (GoldButton, TileButton, GlyphButton,
  /// KitCloseButton). Visual 38 px; [KitHitBox] widens what a finger can hit
  /// to [min] wherever the surrounding layout has the room.
  static const double button = 38;
}

/// Widens the area that hits [child] to at least [minSize] square WITHOUT
/// changing the layout or the look: a tap up to a few pixels outside the
/// plate is clamped onto its edge. The parent still decides where it hit-tests
/// at all (a tap outside the parent's own box never reaches here), and among
/// siblings the later one wins an overlap, so two buttons a gap apart split
/// the gap between them.
class KitHitBox extends SingleChildRenderObjectWidget {
  final double minSize;

  const KitHitBox({super.key, this.minSize = UiTouch.min, super.child});

  @override
  RenderObject createRenderObject(BuildContext context) =>
      RenderKitHitBox(minSize);

  @override
  void updateRenderObject(BuildContext context, RenderKitHitBox renderObject) =>
      renderObject.minSize = minSize;
}

class RenderKitHitBox extends RenderProxyBox {
  RenderKitHitBox(this.minSize);

  double minSize;

  @override
  bool hitTest(BoxHitTestResult result, {required Offset position}) {
    final s = size;
    final dx = s.width < minSize ? (minSize - s.width) / 2 : 0.0;
    final dy = s.height < minSize ? (minSize - s.height) / 2 : 0.0;
    if (!Rect.fromLTRB(-dx, -dy, s.width + dx, s.height + dy).contains(position)) {
      return false;
    }
    final inside = Offset(
      position.dx.clamp(0.0, s.width > 0 ? s.width - 0.01 : 0.0),
      position.dy.clamp(0.0, s.height > 0 ? s.height - 0.01 : 0.0),
    );
    final c = child;
    if (c != null && c.hitTest(result, position: inside)) {
      result.add(BoxHitTestEntry(this, position));
      return true;
    }
    return false;
  }
}

extension UiLayoutContext on BuildContext {
  /// The screen is LOW ([UiBreak.lowHeight]).
  bool get uiLowHeight => MediaQuery.sizeOf(this).height < UiBreak.lowHeight;

  /// The screen is COMPACT ([UiBreak.compactWidth]).
  bool get uiCompactWidth => MediaQuery.sizeOf(this).width < UiBreak.compactWidth;
}

/// Lays [child] out at a height of at least [minHeight]; when the space it is
/// given is lower, the child keeps that height and scrolls instead. For a page
/// body built of Expanded/Spacer parts that would otherwise overflow on a
/// small phone. Costs nothing when there is room: the child gets the parent's
/// constraints untouched.
class KitMinHeight extends StatelessWidget {
  final double minHeight;
  final Widget child;

  const KitMinHeight({
    super.key,
    this.minHeight = UiBreak.minBodyHeight,
    required this.child,
  });

  @override
  Widget build(BuildContext context) {
    // Larger system text needs a taller page: the floor grows with the text
    // scale beyond the app's own 1.12 step.
    final grow = (MediaQuery.textScalerOf(context).scale(100) / 112).clamp(1.0, 2.0);
    final floor = minHeight * grow;
    return LayoutBuilder(
      builder: (context, c) {
        if (!c.hasBoundedHeight || c.maxHeight >= floor) return child;
        return SingleChildScrollView(
          child: SizedBox(height: floor, child: child),
        );
      },
    );
  }
}
