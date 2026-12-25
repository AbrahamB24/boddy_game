import 'package:flutter/material.dart' hide Text;

import '../../../core/theme/ui_kit.dart';
import '../../../core/theme/ui_theme.dart';
import '../../../core/theme/voxel_icons.dart';
import '../../../core/theme/voxel_kit.dart' show vr;
import '../../../core/ui/game_text.dart';
import '../../../core/ui/pressable.dart';
import '../../common/widgets/monster_tile_grid.dart';
import '../models/creature_enums.dart';
import '../models/creature_instance.dart';
import '../services/creature_power.dart';
import 'picker_detail_panel.dart';

// THE monster picker, one layout for every place a monster is put into a seat
// (user 2026-11-18, mock-up "1 Raster + Detailleiste" with the Monsters
// library's type rail on the left). Left: the element rail (like the library:
// several types at once, none on = everyone), then the roster as a wrapping
// grid of trading cards. Right: a sidebar with the seat's current monster
// (small card) → the previewed one (card), its name / rarity / level / power,
// the four combat figures with their change against the seat, its best work
// roles, then the rows the screen itself adds (what THIS seat is judged on),
// and the gold button. Tapping a card only previews it; the button commits
// ([pickerChooseButton]).

/// One "old → new" line on the stage's plate, with a green/red change chip.
/// [from] null = nothing in the seat yet, so only the new figure shows.
Widget pickerCompareRow(
  String label, {
  int? from,
  required int to,
  String? note,
}) {
  final d = from == null ? null : to - from;
  return Padding(
    padding: const EdgeInsets.symmetric(vertical: 2),
    child: Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        // "Production" is wider than the old 68 px at this size and broke into
        // "Productio/n" (master run F17): one line, shrunk to fit if need be.
        SizedBox(
          width: 72,
          child: FittedBox(
            fit: BoxFit.scaleDown,
            alignment: Alignment.centerLeft,
            child: Text(
              label,
              maxLines: 1,
              softWrap: false,
              style: Ui.dim(size: 14).copyWith(color: UiPalette.textSoft),
            ),
          ),
        ),
        if (from != null) ...[
          SizedBox(
            width: 42,
            child: Text(
              '$from',
              textAlign: TextAlign.right,
              style: Ui.value(size: 14).copyWith(color: UiPalette.textFaint),
            ),
          ),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 4),
            child: PixelIcon(
              Icons.arrow_forward,
              size: 15,
              color: UiPalette.textSoft,
            ),
          ),
        ],
        SizedBox(
          width: 42,
          child: Text(
            '$to',
            style: Ui.value(size: 14).copyWith(color: UiPalette.text),
          ),
        ),
        if (d != null && d != 0) _pickerDelta(d),
        if (note != null) ...[
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 6),
            child: PixelIcon(
              Icons.arrow_forward,
              size: 15,
              color: UiPalette.textSoft,
            ),
          ),
          Text(
            note,
            style: Ui.dim(size: 14).copyWith(color: UiPalette.textSoft),
          ),
        ],
      ],
    ),
  );
}

Widget _pickerDelta(int d) {
  final c = d > 0 ? UiPalette.better : const Color(0xFFFF7A66);
  return Container(
    padding: const EdgeInsets.fromLTRB(1, 0, 6, 0),
    decoration: BoxDecoration(
      color: c.withValues(alpha: 0.16),
      borderRadius: vr(3),
    ),
    child: Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        PixelIcon(
          d > 0 ? Icons.arrow_drop_up : Icons.arrow_drop_down,
          size: 18,
          color: c,
        ),
        Text('${d.abs()}', style: Ui.value(size: 14).copyWith(color: c)),
      ],
    ),
  );
}

/// A plain "label  value" line for the plate (no change to show).
Widget pickerPlateRow(String label, String value, {Color? valueColor}) =>
    Padding(
      padding: const EdgeInsets.symmetric(vertical: 2),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          SizedBox(
            width: 68,
            child: Text(
              label,
              style: Ui.dim(size: 13).copyWith(color: UiPalette.textSoft),
            ),
          ),
          Text(
            value,
            style: Ui.value(
              size: 15,
            ).copyWith(color: valueColor ?? UiPalette.text),
          ),
        ],
      ),
    );

/// The context strip above the picker grid: a small caps [label] over the
/// [text] (what the post needs, the enemy, the route…), [trailing] on the right
/// (a figure, a progress readout).
Widget pickerBanner(String label, String text, {Widget? trailing}) => Container(
  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
  decoration: BoxDecoration(
    color: const Color(0xFF0E2A36).withValues(alpha: 0.5),
    borderRadius: vr(10),
    border: Border.all(color: UiPalette.tan.withValues(alpha: 0.7)),
  ),
  child: Row(
    children: [
      Expanded(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(
              label,
              maxLines: 1,
              style: Ui.label(size: 10).copyWith(color: UiPalette.textSoft),
            ),
            Text(
              text,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: Ui.value(size: 14).copyWith(color: UiPalette.text),
            ),
          ],
        ),
      ),
      if (trailing != null) trailing,
    ],
  ),
);

/// The library's picture key for an element's rail button.
String pickerElementIconKey(CreatureElement e) => switch (e) {
  CreatureElement.fire => 'flame',
  CreatureElement.ice => 'ice',
  CreatureElement.plant => 'sprout',
  CreatureElement.lightning => 'bolt',
  CreatureElement.water => 'drop',
  CreatureElement.stone => 'stone',
  CreatureElement.light => 'sun',
  CreatureElement.shadow => 'moon',
  CreatureElement.neutral => 'star',
};

const _kPickerElements = [
  CreatureElement.fire,
  CreatureElement.ice,
  CreatureElement.plant,
  CreatureElement.lightning,
  CreatureElement.water,
  CreatureElement.stone,
  CreatureElement.light,
  CreatureElement.shadow,
];

/// The type filter of a [PickerStage], held by the screen so the buttons can
/// stand in the screen's own header ([PickerTypeRow]) while the stage filters
/// its cards by it. Several types at once; none on = everyone.
class PickerFilter extends ChangeNotifier {
  final Set<CreatureElement> elements = {};

  void toggle(CreatureElement e) {
    if (!elements.remove(e)) elements.add(e);
    notifyListeners();
  }
}

/// The eight type buttons in one row, for a header (user 2026-12-05: "die
/// Typicons auf die gleiche Linie wie Fish Shop").
class PickerTypeRow extends StatelessWidget {
  final PickerFilter filter;
  final double size;
  const PickerTypeRow({super.key, required this.filter, this.size = 34});

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: filter,
    builder: (context, _) => Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        for (var i = 0; i < _kPickerElements.length; i++) ...[
          if (i > 0) const SizedBox(width: 4),
          Tooltip(
            message: _kPickerElements[i].label,
            child: Pressable(
              onTap: () => filter.toggle(_kPickerElements[i]),
              child: Container(
                width: size,
                height: size,
                alignment: Alignment.center,
                decoration: filter.elements.contains(_kPickerElements[i])
                    ? selectedTab()
                    : menuButton(),
                child: GameIcon(
                  pickerElementIconKey(_kPickerElements[i]),
                  size: size - 12,
                ),
              ),
            ),
          ),
        ],
      ],
    ),
  );
}

class PickerStage extends StatefulWidget {
  /// A filter the screen owns (its buttons are a [PickerTypeRow] elsewhere);
  /// the stage then draws no rail of its own.
  final PickerFilter? filter;

  /// The monster standing in the seat now, as a [CreatureCard]; null shows the
  /// dashed empty seat.
  final Widget? current;
  final String currentLabel;

  /// The previewed candidate as a [CreatureCard]; null shows an empty frame.
  final Widget? preview;
  final String previewLabel;

  /// The creatures behind [current] / [preview]. With [previewCreature] the
  /// sidebar adds name, rarity, level, power, the combat figures (against
  /// [currentCreature]) and the best work roles by itself.
  final CreatureInstance? currentCreature;
  final CreatureInstance? previewCreature;

  /// Extra lines for THIS seat (use [pickerCompareRow] / [pickerPlateRow]); null
  /// shows [placeholder] while nothing is previewed.
  final List<Widget>? rows;
  final String? plateTitle;
  final Widget? action;
  final String placeholder;

  /// Every candidate as a card (already wrapped in its tap and frame); the
  /// stage sizes them.
  final List<Widget> tiles;

  /// The element of each tile, same order as [tiles]. Switches the library's
  /// type rail on; null = no rail.
  final List<CreatureElement?>? tileElements;

  /// Search/sort pills above the grid.
  final Widget? controls;

  /// Height each tile adds BELOW its card (a caption), so the strip can size
  /// the card to leave room for it.
  final double tileExtra;

  /// Shown in the grid when [tiles] is empty.
  final String emptyText;

  /// False drops the small "now" card in the sidebar (the screen already shows
  /// its seats elsewhere).
  final bool showCurrent;

  /// Puts the type buttons in one row beside [controls] instead of a left rail.
  final bool railOnTop;

  /// Overrides the card width of the strip.
  final double? tileWidth;

  /// Width / height of the sidebar's cards ([current] and [preview]).
  final double cardAspect;

  /// What the screen needs from the pick (requirement, enemy, route…), shown
  /// above the grid. Null = nothing.
  final Widget? banner;

  /// Only a pick FOR A BATTLE shows power and the four combat figures (user
  /// 2026-12-05: "nur das festhalten, was für den Kampf wichtig ist bei einem
  /// Kampf, für das Gebäude bei einem Gebäude, für Expeditionen etc."). Every
  /// other seat — a building post, an expedition, a hauler, a breeding parent —
  /// shows what that seat reads, through [rows], and nothing else.
  final bool combat;

  /// How far the card grid's scroll area reaches up past its own top (to the
  /// divider above), with the content padded down by the same amount.
  final double gridTopBleed;

  /// Shrinks the sidebar's cards to give [rows] more room (breeding: the stat
  /// table). 1 = the usual size.
  final double cardScale;

  /// Extra lines shown after [rows], laid out at the panel's full width (not
  /// wrapped in a scale-down box, so they may use Expanded).
  final List<Widget>? wideRows;

  /// No card row in the side panel at all: [wideRows] get all of it (breeding
  /// parents, user 2026-12-06).
  final bool hideCards;

  const PickerStage({
    this.wideRows,
    this.hideCards = false,
    this.cardScale = 1,
    this.gridTopBleed = 0,
    this.banner,
    this.filter,
    this.combat = false,
    super.key,
    this.current,
    this.currentLabel = 'NOW',
    this.preview,
    this.previewLabel = 'NEW',
    this.currentCreature,
    this.previewCreature,
    this.rows,
    this.plateTitle,
    this.action,
    this.placeholder = 'Tap a card to see how it changes the seat.',
    required this.tiles,
    this.tileElements,
    this.controls,
    this.tileExtra = 0,
    this.emptyText = 'No monsters.',
    this.showCurrent = true,
    this.railOnTop = false,
    this.tileWidth,
    this.cardAspect = kMonsterTileAspect,
  });

  @override
  State<PickerStage> createState() => _PickerStageState();
}

class _PickerStageState extends State<PickerStage> {
  /// Several types at once; empty = no constraint (as in the library).
  final Set<CreatureElement> _own = {};
  Set<CreatureElement> get _filters => widget.filter?.elements ?? _own;

  static const _railElements = _kPickerElements;

  void _refilter() {
    if (mounted) setState(() {});
  }

  @override
  void initState() {
    super.initState();
    widget.filter?.addListener(_refilter);
  }

  @override
  void didUpdateWidget(PickerStage old) {
    super.didUpdateWidget(old);
    if (old.filter != widget.filter) {
      old.filter?.removeListener(_refilter);
      widget.filter?.addListener(_refilter);
    }
  }

  @override
  void dispose() {
    widget.filter?.removeListener(_refilter);
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, box) {
      final w = box.maxWidth.isFinite ? box.maxWidth : 700.0;
      final h = box.maxHeight.isFinite ? box.maxHeight : 330.0;
      final sideW = (w * 0.37).clamp(230.0, 340.0);
      final tileW = widget.tileWidth ?? (h < 300 ? 66.0 : 78.0);
      final hasRail = widget.tileElements != null && widget.filter == null;
      final above = widget.railOnTop && widget.controls != null;
      final body = Row(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (hasRail) ...[
            SizedBox(width: 38, child: _rail()),
            const SizedBox(width: 8),
          ],
          Expanded(
            child: Column(
              children: [
                if (widget.banner != null) ...[
                  widget.banner!,
                  const SizedBox(height: 8),
                ],
                if (!above && widget.controls != null) ...[
                  SizedBox(height: 36, child: widget.controls),
                  const SizedBox(height: 8),
                ],
                // The cards run on down into the menu's 8 px margin, to the
                // lighter edge of the frame (user 2026-12-05).
                // The viewport also reaches UP to the divider by
                // [gridTopBleed], the content starting that far down: at the
                // top it looks as before, scrolled the cards pass under the line.
                Expanded(
                  child: LayoutBuilder(
                    builder: (context, gb) => gb.maxHeight.isFinite
                        ? Stack(
                            clipBehavior: Clip.none,
                            children: [
                              Positioned(
                                left: 0,
                                right: 0,
                                top: -widget.gridTopBleed,
                                height: gb.maxHeight + widget.gridTopBleed + 8,
                                child: _grid(tileW),
                              ),
                            ],
                          )
                        : _grid(tileW),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(width: 10),
          SizedBox(width: sideW, child: _sidebar(sideW, h)),
        ],
      );
      // Search + sort span the full width; the type rail hangs under them in
      // the same left column (user 2026-12-05).
      if (!above) return body;
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          SizedBox(
            height: 36,
            child: Align(
              alignment: Alignment.centerLeft,
              child: widget.controls,
            ),
          ),
          const SizedBox(height: 8),
          Expanded(child: body),
        ],
      );
    },
  );

  /// The library's rail: eight pixel-icon buttons that share the height.
  Widget _rail() => LayoutBuilder(
    builder: (context, box) {
      const gap = 4.0;
      final n = _railElements.length;
      final side = ((box.maxHeight - gap * (n - 1)) / n).clamp(22.0, 40.0);
      final icon = side >= 34 ? 24.0 : 16.0;
      return Column(
        children: [
          for (var i = 0; i < n; i++) ...[
            if (i > 0) const SizedBox(height: gap),
            Tooltip(
              message: _railElements[i].label,
              child: Pressable(
                onTap: () => setState(() {
                  final e = _railElements[i];
                  if (!_filters.remove(e)) _filters.add(e);
                }),
                child: Container(
                  width: 38,
                  height: side,
                  alignment: Alignment.center,
                  decoration: _filters.contains(_railElements[i])
                      ? selectedTab()
                      : menuButton(),
                  child: GameIcon(
                    pickerElementIconKey(_railElements[i]),
                    size: icon,
                  ),
                ),
              ),
            ),
          ],
        ],
      );
    },
  );

  List<Widget> get _visibleTiles {
    final els = widget.tileElements;
    if (els == null || _filters.isEmpty) return widget.tiles;
    return [
      for (var i = 0; i < widget.tiles.length; i++)
        // A tile without an element (the "Empty" seat) stays visible.
        if (i >= els.length || els[i] == null || _filters.contains(els[i]))
          widget.tiles[i],
    ];
  }

  Widget _grid(double tileW) {
    final tiles = _visibleTiles;
    // With an explicit tile width there is no box behind the cards (user
    // 2026-12-05): the cards use the full width, split evenly per row.
    final bare = widget.tileWidth != null;
    return Container(
      padding: bare ? EdgeInsets.zero : const EdgeInsets.fromLTRB(8, 8, 8, 4),
      decoration: bare
          ? null
          : BoxDecoration(
              color: UiPalette.tan.withValues(alpha: 0.18),
              borderRadius: vr(10),
              border: Border.all(color: UiPalette.tan.withValues(alpha: 0.9)),
            ),
      child: tiles.isEmpty
          ? Center(
              child: Text(
                widget.tiles.isEmpty
                    ? widget.emptyText
                    : 'Nothing matches the filter.',
                style: Ui.dim(size: 12).copyWith(color: UiPalette.textSoft),
              ),
            )
          // No "more" tab (user 2026-12-05): the cards run down to the frame's
          // bottom edge and simply scroll.
          // LAZY rows (perf 2026-12-10): the strip used to be one Wrap in a
          // scroll view, so opening a picker built and laid out EVERY card
          // (100 owned monsters = 100 cards for ~8 on screen). The rows below
          // place the cards exactly as that Wrap did — same columns, 8 px
          // apart both ways, each row as tall as its tallest card, top-aligned
          // — but only the rows near the view are built.
          : LayoutBuilder(
              builder: (context, box) {
                var w = tileW;
                var cols = 1;
                if (box.maxWidth.isFinite) {
                  cols = ((box.maxWidth + 8) / (tileW + 8)).floor().clamp(
                    1,
                    99,
                  );
                  if (bare) w = (box.maxWidth - 8 * (cols - 1)) / cols;
                }
                final rows = (tiles.length + cols - 1) ~/ cols;
                return ListView.builder(
                  padding: EdgeInsets.only(top: widget.gridTopBleed),
                  itemCount: rows,
                  itemBuilder: (context, r) {
                    final from = r * cols;
                    final to = (from + cols).clamp(0, tiles.length);
                    return Padding(
                      padding: EdgeInsets.only(bottom: r < rows - 1 ? 8 : 0),
                      child: Row(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          for (var i = from; i < to; i++) ...[
                            if (i > from) const SizedBox(width: 8),
                            SizedBox(width: w, child: tiles[i]),
                          ],
                        ],
                      ),
                    );
                  },
                );
              },
            ),
    );
  }

  Widget _sidebar(double w, double h) {
    // Wide-row panels (the breeding stat table) use less side padding.
    final pad = widget.wideRows != null ? 5.0 : 10.0;
    final c = widget.previewCreature;
    final now = widget.currentCreature;
    final asp = widget.cardAspect;
    // Without the info column (non-combat seats) the cards take the width.
    var cardH = widget.combat
        ? (h * 0.44).clamp(104.0, 165.0)
        : (h * 0.62).clamp(120.0, 215.0);
    // Room for what appears once a monster is previewed (the compare rows and
    // the button) is kept free from the start, so the cards never shrink when
    // a pick is made (user 2026-12-05).
    {
      cardH = cardH.clamp(
        104.0,
        (h - 2 * pad - (widget.combat ? 160 : 135)).clamp(104.0, 215.0),
      );
    }
    cardH *= widget.cardScale;
    // A combat pick leaves the info column (power) at least 88 px.
    final inner = w - 2 * pad;
    double used(double ch) =>
        ch * asp + (widget.showCurrent ? ch * 0.78 * asp + 32 : 0) + 10;
    while (cardH > 70 && used(cardH) > inner - (widget.combat ? 88 : 0)) {
      cardH -= 4;
    }
    final cardW = cardH * asp;
    final miniH = cardH * 0.78;
    final miniW = miniH * asp;
    return Container(
      padding: EdgeInsets.all(pad),
      decoration: BoxDecoration(
        borderRadius: vr(12),
        border: Border.all(color: UiPalette.tan.withValues(alpha: 0.9)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          // Not scrollable (user 2026-12-05: "alles auf einer Seite"): what does
          // not fit in the height is scaled down to fit instead.
          Expanded(
            child: FittedBox(
              fit: BoxFit.scaleDown,
              alignment: Alignment.topCenter,
              child: SizedBox(
                width: inner,
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    if (!widget.hideCards)
                      _cardRow(cardW, cardH, miniW, miniH, c, now),
                    if (c != null && !widget.hideCards) ...[
                      const SizedBox(height: 8),
                      if (widget.combat) _combatGrid(c, now),
                    ],
                    if (widget.rows != null) ...[
                      const SizedBox(height: 6),
                      if (widget.plateTitle != null && c == null)
                        Padding(
                          padding: const EdgeInsets.only(bottom: 4),
                          child: Text(
                            widget.plateTitle!,
                            style: Ui.title(
                              size: 14,
                            ).copyWith(color: UiPalette.text),
                          ),
                        ),
                      if (widget.combat || c == null)
                        for (final r in widget.rows!)
                          FittedBox(
                            fit: BoxFit.scaleDown,
                            alignment: Alignment.centerLeft,
                            child: r,
                          ),
                      // Rows that fill the panel's width themselves.
                      if (widget.wideRows != null) ...widget.wideRows!,
                    ] else if (c == null)
                      Padding(
                        padding: const EdgeInsets.only(top: 8),
                        child: Text(
                          widget.placeholder,
                          textAlign: TextAlign.center,
                          style: Ui.dim(
                            size: 12,
                          ).copyWith(color: UiPalette.textFaint),
                        ),
                      ),
                  ],
                ),
              ),
            ),
          ),
          if (widget.action != null) ...[
            const SizedBox(height: 8),
            widget.action!,
          ],
        ],
      ),
    );
  }

  /// "now" card → "new" card, then who the new one is.
  Widget _cardRow(
    double cardW,
    double cardH,
    double miniW,
    double miniH,
    CreatureInstance? c,
    CreatureInstance? now,
  ) {
    final rarity = c?.species?.rarity;
    final power = c == null ? null : totalPower(c);
    final dPower = (c != null && now != null) ? power! - totalPower(now) : null;
    return Row(
      // A lone card (no "now" card, no name block beside it) sits in the
      // middle of the panel instead of hugging the left edge.
      mainAxisAlignment: MainAxisAlignment.center,
      crossAxisAlignment: CrossAxisAlignment.center,
      children: [
        if (widget.showCurrent) ...[
          Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              if (widget.currentLabel.isNotEmpty) ...[
                Text(
                  widget.currentLabel,
                  maxLines: 1,
                  style: Ui.label(size: 10).copyWith(color: UiPalette.textSoft),
                ),
                const SizedBox(height: 3),
              ],
              SizedBox(
                width: miniW,
                height: miniH,
                child: widget.current != null
                    ? FittedBox(
                        child: SizedBox(
                          width: 84,
                          height: 84 / widget.cardAspect,
                          child: widget.current,
                        ),
                      )
                    : const EmptySeat(radius: 10, label: 'Free'),
              ),
            ],
          ),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 6),
            child: PixelIcon(
              Icons.arrow_forward,
              size: 20,
              color: UiPalette.gold,
            ),
          ),
        ],
        widget.preview == null
            ? SizedBox(
                width: cardW,
                height: cardH,
                child: DecoratedBox(
                  decoration: BoxDecoration(
                    borderRadius: vr(14),
                    color: UiPalette.tan.withValues(alpha: 0.12),
                  ),
                ),
              )
            : SizedBox(width: cardW, height: cardH, child: widget.preview),
        // Non-combat seats (breeding parents): the screen's own rows (the
        // gene total) sit beside the card, so the stat table below gets the
        // full height and width (user 2026-12-06).
        if (!widget.combat && widget.rows != null && c != null) ...[
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                for (final r in widget.rows!)
                  FittedBox(
                    fit: BoxFit.scaleDown,
                    alignment: Alignment.centerLeft,
                    child: r,
                  ),
              ],
            ),
          ),
        ],
        if (widget.combat) ...[
          const SizedBox(width: 10),
          Expanded(
            child: c == null
                ? const SizedBox.shrink()
                : Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Text(
                        c.displayName,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: Ui.title(
                          size: 17,
                        ).copyWith(color: UiPalette.text),
                      ),
                      Text(
                        '${rarity?.label ?? ''} · ${c.species?.element.label ?? ''}',
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: Ui.dim(
                          size: 13,
                        ).copyWith(color: rarity?.color ?? UiPalette.textSoft),
                      ),
                      Text(
                        'Lv ${c.level}',
                        style: Ui.dim(
                          size: 13,
                        ).copyWith(color: UiPalette.textSoft),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        'POWER',
                        style: Ui.label(
                          size: 10,
                        ).copyWith(color: UiPalette.textSoft),
                      ),
                      Wrap(
                        crossAxisAlignment: WrapCrossAlignment.center,
                        spacing: 4,
                        children: [
                          Text(
                            '$power',
                            style: Ui.value(
                              size: 22,
                            ).copyWith(color: UiPalette.text),
                          ),
                          if (dPower != null && dPower != 0)
                            _pickerDelta(dPower),
                        ],
                      ),
                    ],
                  ),
          ),
        ],
      ],
    );
  }

  /// HP / Attack / Defense / Speed as a 2x2 grid with the change against the
  /// seat.
  Widget _combatGrid(CreatureInstance c, CreatureInstance? now) {
    const stats = [
      CreatureStat.hp,
      CreatureStat.attack,
      CreatureStat.defense,
      CreatureStat.speed,
    ];
    Widget cell(CreatureStat s) {
      final v = c.statValue(s);
      final d = now == null ? 0 : v - now.statValue(s);
      return Row(
        children: [
          GameIcon(s.iconKey, size: 16),
          const SizedBox(width: 4),
          Expanded(
            child: Text(
              s.label,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: Ui.dim(size: 13).copyWith(color: UiPalette.textSoft),
            ),
          ),
          Text('$v', style: Ui.value(size: 15).copyWith(color: UiPalette.text)),
          if (d != 0) ...[const SizedBox(width: 3), _pickerDelta(d)],
        ],
      );
    }

    return Column(
      children: [
        for (var i = 0; i < stats.length; i += 2)
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 1),
            child: Row(
              children: [
                Expanded(child: cell(stats[i])),
                const SizedBox(width: 12),
                Expanded(child: cell(stats[i + 1])),
              ],
            ),
          ),
      ],
    );
  }
}
