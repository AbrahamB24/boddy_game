import 'package:flutter/material.dart';

import '../theme/kit_buttons.dart';
import '../theme/ui_kit.dart';

/// A LIST WITHOUT SCROLLING (user 2026-12-27): only WHOLE cells are shown, the
/// rest sits on further pages reached by the arrows at the right (or a swipe).
/// Nothing is ever cut in half by an edge.
///
/// The arrows only take their column when there is more than one page.
class KitPagedGrid extends StatefulWidget {
  final int itemCount;
  final Widget Function(BuildContext, int) itemBuilder;

  /// Either the widest a cell may be, or [columns] for a fixed number.
  final double maxItemWidth;
  final int? columns;

  /// Every cell the same width, the rest of the row stays free.
  final double? itemWidth;

  /// With [itemWidth]: that many columns, widened to fill the row.
  final bool stretch;

  /// The cell's height: fixed, or from [aspectRatio] (width / height), or -
  /// both null - measured on the first item.
  final double? itemHeight;
  final double? aspectRatio;

  /// How far an [aspectRatio] cell may shrink to win one more row.
  final double minScale;

  final double spacing;
  final double runSpacing;
  final EdgeInsets padding;

  const KitPagedGrid({
    super.key,
    required this.itemCount,
    required this.itemBuilder,
    this.maxItemWidth = double.infinity,
    this.columns,
    this.itemWidth,
    this.stretch = false,
    this.itemHeight,
    this.aspectRatio,
    this.minScale = 1,
    this.spacing = 8,
    this.runSpacing = 8,
    this.padding = EdgeInsets.zero,
  });

  /// One full-width row per item: the paged form of a ListView.
  const KitPagedGrid.rows({
    super.key,
    required this.itemCount,
    required this.itemBuilder,
    this.itemHeight,
    this.runSpacing = 6,
    this.padding = EdgeInsets.zero,
  }) : maxItemWidth = double.infinity,
       columns = 1,
       itemWidth = null,
       stretch = false,
       aspectRatio = null,
       minScale = 1,
       spacing = 0;

  @override
  State<KitPagedGrid> createState() => _KitPagedGridState();
}

class _KitPagedGridState extends State<KitPagedGrid> {
  static const double _arrow = 34;
  static const double _strip = _arrow + 6;

  /// The first item on screen, not the page number: it survives a resize.
  int _first = 0;

  final GlobalKey _probe = GlobalKey();
  double? _measured;

  ({int cols, int rows, double w, double h}) _fit(Size size) {
    final wide = size.width;
    final s = widget.spacing, r = widget.runSpacing;
    var cols = widget.columns ??
        (widget.itemWidth != null
            ? ((wide + s) / (widget.itemWidth! + s)).floor()
            : (wide / (widget.maxItemWidth + s)).ceil());
    if (cols < 1) cols = 1;
    var w = widget.itemWidth != null && !widget.stretch
        ? widget.itemWidth!
        : (wide - s * (cols - 1)) / cols;
    var h = widget.itemHeight ??
        (widget.aspectRatio != null ? w / widget.aspectRatio! : _measured ?? w);
    var rows = ((size.height + r) / (h + r)).floor();
    final aspect = widget.aspectRatio;
    if (aspect != null && widget.minScale < 1) {
      final more = ((size.height + r) / (h * widget.minScale + r)).floor();
      if (more > rows || rows < 1) {
        rows = more < 1 ? 1 : more;
        final fit = (size.height - r * (rows - 1)) / rows;
        if (fit < h) {
          h = fit;
          w = h * aspect;
          cols = ((wide + s) / (w + s)).floor();
          if (cols < 1) cols = 1;
        }
      }
    }
    if (rows < 1) {
      // Not even one row: the cell takes the height there is.
      rows = 1;
      h = size.height;
    }
    return (cols: cols, rows: rows, w: w, h: h);
  }

  void _measure() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      final h = _probe.currentContext?.size?.height;
      if (h != null && h > 0 && h != _measured) setState(() => _measured = h);
    });
  }

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, box) {
      final count = widget.itemCount;
      if (count == 0) return const SizedBox.shrink();
      final full = widget.padding.deflateSize(box.biggest);
      var f = _fit(full);
      final paged = count > f.cols * f.rows;
      if (paged) f = _fit(Size(full.width - _strip, full.height));

      final per = f.cols * f.rows;
      final pages = (count + per - 1) ~/ per;
      final page = (_first ~/ per).clamp(0, pages - 1);
      final from = page * per;
      void go(int p) => setState(() => _first = p.clamp(0, pages - 1) * per);

      final probing = widget.itemHeight == null && widget.aspectRatio == null;
      if (probing) _measure();

      Widget cell(int i) {
        final child = widget.itemBuilder(context, i);
        // Measured cells keep their own height; the first one is the ruler.
        return SizedBox(
          width: f.w,
          height: probing ? null : f.h,
          child: probing && i == from ? KeyedSubtree(key: _probe, child: child) : child,
        );
      }

      final grid = Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          for (var row = 0; row < f.rows && from + row * f.cols < count; row++)
            Padding(
              padding: EdgeInsets.only(top: row == 0 ? 0 : widget.runSpacing),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  for (var c = 0; c < f.cols; c++)
                    if (from + row * f.cols + c < count) ...[
                      if (c > 0) SizedBox(width: widget.spacing),
                      cell(from + row * f.cols + c),
                    ],
                ],
              ),
            ),
        ],
      );

      final body = Padding(
        padding: widget.padding,
        child: probing
            // The first frame only guesses the height: never an overflow.
            ? SingleChildScrollView(physics: const NeverScrollableScrollPhysics(), child: grid)
            : Align(alignment: Alignment.topLeft, child: grid),
      );

      return Stack(
        fit: StackFit.expand,
        children: [
          if (!paged)
            body
          else
            GestureDetector(
              behavior: HitTestBehavior.translucent,
              onHorizontalDragEnd: (d) {
                final v = d.primaryVelocity ?? 0;
                if (v.abs() > 100) go(v < 0 ? page + 1 : page - 1);
              },
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Expanded(child: body),
                  SizedBox(
                    width: _strip,
                    child: FittedBox(
                      fit: BoxFit.scaleDown,
                      child: Column(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          GlyphButton(
                            Icons.chevron_left,
                            size: _arrow,
                            tooltip: 'Previous page',
                            onTap: page > 0 ? () => go(page - 1) : null,
                          ),
                          Padding(
                            padding: const EdgeInsets.symmetric(vertical: 6),
                            child: Text(
                              '${page + 1}/$pages',
                              style: const TextStyle(
                                fontSize: 13,
                                color: UiPalette.text,
                                shadows: [Shadow(color: Colors.black, blurRadius: 3)],
                              ),
                            ),
                          ),
                          GlyphButton(
                            Icons.chevron_right,
                            size: _arrow,
                            tooltip: 'Next page',
                            onTap: page < pages - 1 ? () => go(page + 1) : null,
                          ),
                        ],
                      ),
                    ),
                  ),
                ],
              ),
            ),
        ],
      );
    },
  );
}
