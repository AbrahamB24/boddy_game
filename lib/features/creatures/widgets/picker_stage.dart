import 'package:flutter/material.dart' hide Text;

import '../../../core/theme/ui_kit.dart';
import '../../../core/theme/ui_theme.dart';
import '../../../core/theme/voxel_icons.dart';
import '../../../core/theme/voxel_kit.dart' show vr;
import '../../../core/ui/game_text.dart';
import '../../../core/ui/pressable.dart';
import '../../../core/ui/scroll_cue.dart';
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
Widget pickerCompareRow(String label, {int? from, required int to}) {
  final d = from == null ? null : to - from;
  return Padding(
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
            child: PixelIcon(Icons.arrow_forward, size: 15, color: UiPalette.textSoft),
          ),
        ],
        SizedBox(
          width: 42,
          child: Text(
            '$to',
            style: Ui.value(size: 16).copyWith(color: UiPalette.text),
          ),
        ),
        if (d != null && d != 0) _pickerDelta(d),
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
            style: Ui.value(size: 15).copyWith(color: valueColor ?? UiPalette.text),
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

class PickerStage extends StatefulWidget {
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

  /// What the screen needs from the pick (requirement, enemy, route…), shown
  /// above the grid. Null = nothing.
  final Widget? banner;

  const PickerStage({
    this.banner,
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
  });

  @override
  State<PickerStage> createState() => _PickerStageState();
}

class _PickerStageState extends State<PickerStage> {
  /// Several types at once; empty = no constraint (as in the library).
  final Set<CreatureElement> _filters = {};

  static const _railElements = [
    CreatureElement.fire,
    CreatureElement.ice,
    CreatureElement.plant,
    CreatureElement.lightning,
    CreatureElement.water,
    CreatureElement.stone,
    CreatureElement.light,
    CreatureElement.shadow,
  ];

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, box) {
      final w = box.maxWidth.isFinite ? box.maxWidth : 700.0;
      final h = box.maxHeight.isFinite ? box.maxHeight : 330.0;
      final sideW = (w * 0.37).clamp(230.0, 340.0);
      final tileW =
          widget.tileWidth ?? (h < 300 ? 66.0 : 78.0);
      final hasRail = widget.tileElements != null;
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
                Expanded(child: _grid(tileW)),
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
          : ScrollCue(
              axis: Axis.vertical,
              builder: (context, controller) => SingleChildScrollView(
                controller: controller,
                child: LayoutBuilder(
                  builder: (context, box) {
                    var w = tileW;
                    if (bare && box.maxWidth.isFinite) {
                      final cols = ((box.maxWidth + 8) / (tileW + 8))
                          .floor()
                          .clamp(1, 99);
                      w = (box.maxWidth - 8 * (cols - 1)) / cols;
                    }
                    return Wrap(
                      spacing: 8,
                      runSpacing: 8,
                      children: [
                        for (final t in tiles) SizedBox(width: w, child: t),
                      ],
                    );
                  },
                ),
              ),
            ),
    );
  }

  Widget _sidebar(double w, double h) {
    const pad = 10.0;
    final c = widget.previewCreature;
    final now = widget.currentCreature;
    var cardH = (h * 0.40).clamp(96.0, 150.0);
    // Leave the info column (name, power) at least 88 px beside the cards.
    final inner = w - 2 * pad;
    double used(double ch) =>
        ch * kMonsterTileAspect +
        (widget.showCurrent ? ch * 0.7 * kMonsterTileAspect + 32 : 0) +
        10;
    while (cardH > 70 && used(cardH) > inner - 88) {
      cardH -= 4;
    }
    final cardW = cardH * kMonsterTileAspect;
    final miniH = cardH * 0.7;
    final miniW = miniH * kMonsterTileAspect;
    return Container(
      padding: const EdgeInsets.all(pad),
      decoration: BoxDecoration(
        borderRadius: vr(12),
        border: Border.all(color: UiPalette.tan.withValues(alpha: 0.9)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Expanded(
            child: SingleChildScrollView(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  _cardRow(cardW, cardH, miniW, miniH, c, now),
                  if (c != null) ...[
                    const SizedBox(height: 8),
                    _combatGrid(c, now),
                    const SizedBox(height: 6),
                    _bestRoles(c),
                  ],
                  if (widget.rows != null) ...[
                    const SizedBox(height: 6),
                    if (widget.plateTitle != null && c == null)
                      Padding(
                        padding: const EdgeInsets.only(bottom: 4),
                        child: Text(
                          widget.plateTitle!,
                          style: Ui.title(size: 14).copyWith(color: UiPalette.text),
                        ),
                      ),
                    for (final r in widget.rows!)
                      FittedBox(
                        fit: BoxFit.scaleDown,
                        alignment: Alignment.centerLeft,
                        child: r,
                      ),
                  ] else if (c == null)
                    Padding(
                      padding: const EdgeInsets.only(top: 8),
                      child: Text(
                        widget.placeholder,
                        textAlign: TextAlign.center,
                        style: Ui.dim(size: 12).copyWith(color: UiPalette.textFaint),
                      ),
                    ),
                ],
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
      crossAxisAlignment: CrossAxisAlignment.center,
      children: [
        if (widget.showCurrent) ...[
          Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(
                widget.currentLabel,
                maxLines: 1,
                style: Ui.label(size: 10).copyWith(color: UiPalette.textSoft),
              ),
              const SizedBox(height: 3),
              SizedBox(
                width: miniW,
                height: miniH,
                child: widget.current != null
                    ? FittedBox(
                        child: SizedBox(
                          width: 84,
                          height: 84 / kMonsterTileAspect,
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
            : pickerPreviewFrame(
                active: true,
                child: SizedBox(
                  width: cardW,
                  height: cardH,
                  child: widget.preview,
                ),
              ),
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
                      style: Ui.title(size: 17).copyWith(color: UiPalette.text),
                    ),
                    Text(
                      '${rarity?.label ?? ''} · ${c.species?.element.label ?? ''}',
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: Ui.dim(size: 13).copyWith(
                        color: rarity?.color ?? UiPalette.textSoft,
                      ),
                    ),
                    Text(
                      'Lv ${c.level}',
                      style: Ui.dim(size: 13).copyWith(color: UiPalette.textSoft),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      'POWER',
                      style: Ui.label(size: 10).copyWith(color: UiPalette.textSoft),
                    ),
                    Wrap(
                      crossAxisAlignment: WrapCrossAlignment.center,
                      spacing: 4,
                      children: [
                        Text(
                          '$power',
                          style: Ui.value(size: 22).copyWith(color: UiPalette.text),
                        ),
                        if (dPower != null && dPower != 0) _pickerDelta(dPower),
                      ],
                    ),
                  ],
                ),
        ),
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

  /// The three work roles this monster is best at, as "building bonuses":
  /// the stat a post reads decides how much it adds there.
  Widget _bestRoles(CreatureInstance c) {
    final roles = [...kCivilianStats]
      ..sort((a, b) => c.statValue(b).compareTo(c.statValue(a)));
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'BEST AT (BUILDING BONUS)',
          style: Ui.label(size: 10).copyWith(color: UiPalette.textSoft),
        ),
        for (final s in roles.take(3))
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 1),
            child: Row(
              children: [
                GameIcon(s.iconKey, size: 16),
                const SizedBox(width: 6),
                Expanded(
                  child: Text(
                    s.label,
                    style: Ui.dim(size: 13).copyWith(color: UiPalette.text),
                  ),
                ),
                Text(
                  '${c.statValue(s)}',
                  style: Ui.value(size: 15).copyWith(color: UiPalette.gold),
                ),
              ],
            ),
          ),
      ],
    );
  }
}
