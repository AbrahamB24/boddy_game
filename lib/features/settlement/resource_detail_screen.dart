import 'package:flutter/material.dart' hide Text;

import '../../core/theme/ui_kit.dart';
import '../../core/theme/ui_theme.dart';
import '../../core/ui/pressable.dart';
import '../common/widgets/filter_pills.dart';
import 'build_menu_request.dart';
import 'data/building_definitions.dart';
import 'models/placed_building.dart';
import 'services/game_engine.dart';
import 'settlement_controller.dart';
import 'sheets/building_detail_dialog.dart';
import 'widgets/building_icon.dart';
import '../../core/theme/voxel_kit.dart' show VoxelBar;
import '../../core/theme/voxel_icons.dart';
import '../../core/ui/game_text.dart';

/// ONE RESOURCE, WHOLE (user 2026-09-22, "Epochen-Regale"): what is in the store
/// and how full it is, what MAKES it and what EATS it, and where the room to keep
/// it comes from — on one page, three cards. It replaces the two pages this used
/// to be (the production list and, behind its "In store" bar, the storage list).
///
/// LEFT: the hero — the pile, its ceiling, the rate and how long until it is full
/// (or empty). MIDDLE: "Produced by" (one row per building, tap = its dialog,
/// sortable) and "Consumed by" (drains not tied to a building), summed in Total.
/// RIGHT: "Storage" — the store's bar and every building that adds room to it.
/// A resource without a ceiling (gold has none) has no Storage card.
class ResourceDetailScreen extends StatefulWidget {
  final String resourceId;
  final String emoji;
  final String title;

  const ResourceDetailScreen({
    super.key,
    required this.resourceId,
    required this.emoji,
    required this.title,
  });

  @override
  State<ResourceDetailScreen> createState() => _ResourceDetailScreenState();
}

class _ResourceDetailScreenState extends State<ResourceDetailScreen> {
  final _ctrl = SettlementController();

  /// null = by amount (the default), 'level' or 'name' otherwise; the same field
  /// tapped again flips direction — the convention of every sort pill.
  String? _sort;
  bool _descending = true;

  // The PAGE is built once; only its NUMBERS listen (user report 2026-08-31:
  // backing out could hang on a black screen). [_ctrl] ticks every 5 s on its own
  // passive-economy timer, and rebuilding the scaffold and its close button on
  // that timer while the pop transition plays is what did it.
  @override
  Widget build(BuildContext context) => MenuScaffold(
    title: '${widget.emoji}  ${widget.title}',
    // No rate next to the close button any more (user 2026-11-18): the hero
    // and the Total line carry it.
    child: AnimatedBuilder(animation: _ctrl, builder: (context, _) => _body()),
  );

  Widget _body() {
    final id = widget.resourceId;
    final made = _ctrl.productionSourcesByBuilding(id)
      ..sort((a, b) {
        final cmp = switch (_sort) {
          'level' => a.$1.level.compareTo(b.$1.level),
          'name' => a.$2.name.compareTo(b.$2.name),
          _ => a.$3.compareTo(b.$3),
        };
        return _descending ? -cmp : cmp;
      });
    // The synthetic drains (refining, upkeep) — never tied to one building.
    final eaten = _ctrl
        .productionSources(id)
        .where((s) => s.amount < 0)
        .toList();
    final stored = _ctrl.resources?.amountOf(id) ?? 0;
    final capacity = _ctrl.storageCapacity(id);
    final hasCap = capacity > 0;
    final rate = _ctrl.hourlyRates[id] ?? 0;
    // ENERGY IS A FACTOR ON THE PRODUCTION (user 2026-09-22: "oben rechts 92
    // total, Mitte nur 77 — die Prozente durch die Energie auch als Bonus oder
    // Malus auflisten"): the rows list what the buildings make at 100 %, the
    // header's rate is that times the energy multiplier. So the multiplier is a
    // row of its own, and the Total under the list is the header's figure. (The
    // refining drains below are already priced at the energy-scaled rate, the way
    // the header subtracts them.)
    final madeSum = made.fold<double>(0, (a, s) => a + s.$3);
    final energy = _ctrl.energy;
    final mult = energy?.multiplier ?? 1.0;
    final energyDelta = madeSum > 0 ? madeSum * (mult - 1) : 0.0;
    final rawNet =
        madeSum + energyDelta + eaten.fold<double>(0, (a, s) => a + s.amount);
    // A FULL STORE IS AN EFFECT of its own (user 2026-11-18): whatever would
    // still be made is cancelled by a row in the middle, so the Total is 0.
    final full = hasCap && stored >= capacity;
    final fullDelta = full && rawNet > 0 ? -rawNet : 0.0;
    final net = rawNet + fullDelta;

    // The hero pile is a different KIND of thing from the two lists beside
    // it — a big readout, not a row list (user 2026-09-29, "Trennlinien und
    // Zonen gemischt", app-wide) — so it gets its own [zoneBox]; Produced by
    // and Storage are both building lists, so they stay just a [vHairline]
    // apart. (MenuScaffold is the one card now — no [pageCard] here, or this
    // would nest a card inside its card.)
    return Row(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        // The hero pile only where there is NO storage column (user
        // 2026-11-18: with a store on the right it repeated the same numbers);
        // the production list gets the room instead.
        if (!hasCap) ...[
          SizedBox(
            width: 210,
            child: zoneBox(
              padding: const EdgeInsets.all(6),
              child: _hero(stored, capacity, rate),
            ),
          ),
          const SizedBox(width: 14),
        ],
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              sectionLabel(
                'Produced by',
                // Flexible, not bare (the 2026-08-31 crash: "RenderFlex
                // children have non-zero flex but incoming width
                // constraints are unbounded"): [MenuPill] has an Expanded
                // label inside it, so it needs a bounded width from the Row
                // it sits in.
                trailing: made.isEmpty ? null : _sortPill(),
              ),
              const SizedBox(height: 10),
              Expanded(
                child: _productionBody(
                  made,
                  eaten,
                  net,
                  energyDelta: energyDelta,
                  energyPercent: energy?.percent,
                  energyMult: mult,
                  fullDelta: fullDelta,
                ),
              ),
              // The bottom line (user 2026-11-30): the Total on the left, the
              // small storage box on the right — the buildings and effects get
              // the whole width above instead of a column of their own.
              if (hasCap || made.isNotEmpty || eaten.isNotEmpty)
                Row(
                  crossAxisAlignment: CrossAxisAlignment.end,
                  children: [
                    if (made.isNotEmpty || eaten.isNotEmpty)
                      Expanded(child: _totalBadge(net, fullDelta < 0))
                    else
                      const Spacer(),
                    if (hasCap) ...[
                      const SizedBox(width: 10),
                      SizedBox(
                        width: 240,
                        child: Padding(
                          padding: const EdgeInsets.only(top: 8),
                          child: _storageBox(stored, capacity),
                        ),
                      ),
                    ],
                  ],
                ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _storageBox(double stored, double capacity) {
    final full = stored >= capacity;
    final frac = (stored / capacity).clamp(0.0, 1.0);
    final rate = _ctrl.hourlyRates[widget.resourceId] ?? 0;
    final outlook = _outlook(stored, capacity, rate);
    return Pressable(
      behavior: HitTestBehavior.opaque,
      onTap: () => pushMenu(
        context,
        _ResourceStorageScreen(
          resourceId: widget.resourceId,
          emoji: widget.emoji,
          title: widget.title,
        ),
      ),
      child: Container(
        padding: const EdgeInsets.all(10),
        decoration: raisedTile(radius: 10),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    'STORAGE',
                    style: Ui.label(
                      size: 12,
                    ).copyWith(color: UiPalette.accent, letterSpacing: 1.1),
                  ),
                ),
                Text(
                  '${_group(stored)} / ${_group(capacity)}',
                  style: Ui.value(
                    size: 13,
                  ).copyWith(color: full ? UiPalette.warn : UiPalette.text),
                ),
                const SizedBox(width: 4),
                PixelIcon(
                  Icons.chevron_right,
                  size: 16,
                  color: UiPalette.textSoft,
                ),
              ],
            ),
            const SizedBox(height: 8),
            _bar(frac, full ? UiPalette.warn : UiPalette.gold, 12),
            if (outlook.isNotEmpty) ...[
              const SizedBox(height: 4),
              Text(
                outlook,
                style: Ui.dim(size: 11).copyWith(color: UiPalette.textSoft),
              ),
            ],
          ],
        ),
      ),
    );
  }

  // ── The hero ──────────────────────────────────────────────
  Widget _hero(double stored, double capacity, double rate) {
    final hasCap = capacity > 0;
    final full = hasCap && stored >= capacity;
    final frac = hasCap ? (stored / capacity).clamp(0.0, 1.0) : 0.0;
    return Padding(
      padding: const EdgeInsets.all(8),
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Text(widget.emoji, style: const TextStyle(fontSize: 54)),
          const SizedBox(height: 4),
          Text(
            _group(stored),
            style: Ui.value(size: 26).copyWith(color: UiPalette.text),
          ),
          if (hasCap)
            Text(
              'of ${_group(capacity)}',
              style: Ui.dim(size: 12).copyWith(color: UiPalette.textSoft),
            ),
          if (hasCap) ...[
            const SizedBox(height: 8),
            _bar(frac, full ? UiPalette.warn : UiPalette.gold, 12),
          ],
          const SizedBox(height: 10),
          Text(
            _perHour(rate),
            style: Ui.value(size: 18).copyWith(
              color: rate < 0
                  ? UiPalette.warn
                  : rate > 0
                  ? UiPalette.better
                  : UiPalette.textFaint,
            ),
          ),
          Text(
            _outlook(stored, capacity, rate),
            textAlign: TextAlign.center,
            style: Ui.dim(size: 11.5).copyWith(
              color: full ? UiPalette.warn : UiPalette.textSoft,
              fontWeight: full ? FontWeight.w400 : null,
            ),
          ),
        ],
      ),
    );
  }

  /// When the pile is full or empty at this rate.
  static String _outlook(double stored, double capacity, double rate) {
    if (capacity > 0 && stored >= capacity) return 'Full — production stops';
    if (rate > 0 && capacity > 0) {
      return 'full in ${_hours((capacity - stored) / rate)}';
    }
    if (rate < 0 && stored > 0) return 'empty in ${_hours(stored / -rate)}';
    if (stored <= 0 && rate <= 0) return 'nothing here yet';
    return '';
  }

  // ── Production ────────────────────────────────────────────
  // The heading (with its sort pill) now lives in [_body] — the surface is
  // the shared [pageCard], not a card of this function's own.
  Widget _productionBody(
    List<(PlacedBuilding, BuildingDef, double)> made,
    List<ProductionSource> eaten,
    double net, {
    required double energyDelta,
    required double? energyPercent,
    required double energyMult,
    required double fullDelta,
  }) => made.isEmpty && eaten.isEmpty
      ? Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              'Nothing is producing this yet.',
              style: Ui.dim(size: 12).copyWith(color: UiPalette.textSoft),
            ),
            const SizedBox(height: 12),
            // A way forward, not a dead end (user 2026-09-22): the build strip,
            // on the category that makes things.
            _actionButton(
              'Build a producer',
              () => BuildMenuRequest.open(
                context,
                category: BuildingCategory.production,
              ),
            ),
          ],
        )
      : Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Expanded(
              child: ListView(
                padding: EdgeInsets.zero,
                children: [
                  // The producers as TILES (user 2026-11-18, pick 4 of 10):
                  // six across, compact (user 2026-12-05); was four across once the storage column was gone (2026-11-30).
                  LayoutBuilder(
                    builder: (context, c) {
                      const gap = 6.0;
                      final w = ((c.maxWidth - gap * 5) / 6).floorToDouble();
                      return Wrap(
                        spacing: gap,
                        runSpacing: gap,
                        children: [
                          for (final s in made) _tile(s.$1, s.$2, s.$3, w),
                        ],
                      );
                    },
                  ),
                  // The MODIFIERS on those figures are chips, not producers.
                  if (energyDelta.abs() >= 0.05 || fullDelta < 0) ...[
                    const SizedBox(height: 10),
                    Wrap(
                      spacing: 8,
                      runSpacing: 6,
                      children: [
                        if (energyDelta.abs() >= 0.05)
                          _chip(
                            '⚡ Energy ${(energyPercent ?? 0).round()} % · '
                            '${energyDelta > 0 ? '+' : ''}'
                            '${((energyMult - 1) * 100).round()} % · '
                            '${energyDelta > 0 ? '+' : '−'}'
                            '${_amt(energyDelta.abs())}/h',
                            energyDelta > 0 ? UiPalette.better : UiPalette.warn,
                          ),
                        if (fullDelta < 0)
                          _chip(
                            '📦 Storage full · −${_amt(-fullDelta)}/h',
                            UiPalette.gold,
                          ),
                      ],
                    ),
                  ],
                  if (eaten.isNotEmpty) ...[
                    const SizedBox(height: 10),
                    _subheading('Consumed by'),
                    const SizedBox(height: 6),
                    for (final s in eaten) _drainRow(s),
                  ],
                ],
              ),
            ),
          ],
        );

  /// A producer as a tile: art, name, level, figure.
  Widget _tile(PlacedBuilding b, BuildingDef def, double amount, double width) {
    final building = !b.isComplete;
    final off = building || b.isPaused;
    return Pressable(
      behavior: HitTestBehavior.opaque,
      onTap: () => showBuildingDetailDialog(context, _ctrl, b),
      child: Container(
        width: width,
        padding: const EdgeInsets.all(5),
        decoration: raisedTile(radius: 10),
        child: Column(
          children: [
            BuildingIcon(imageUrl: def.imageUrl, defId: def.id, size: 44),
            const SizedBox(height: 2),
            Text(
              def.name,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: Ui.label(
                size: 11,
              ).copyWith(color: UiPalette.text, fontWeight: FontWeight.w400),
            ),
            Text(
              off
                  ? 'Lv ${b.level} · ${building ? 'Building' : 'Paused'}'
                  : 'Lv ${b.level}',
              style: Ui.dim(size: 10).copyWith(color: UiPalette.textSoft),
            ),
            Text(
              off ? '0/h' : '+${_amt(amount)}/h',
              style: Ui.value(
                size: 13,
              ).copyWith(color: off ? UiPalette.textFaint : UiPalette.better),
            ),
          ],
        ),
      ),
    );
  }

  Widget _chip(String text, Color color) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
    decoration: BoxDecoration(
      color: color.withValues(alpha: 0.18),
      border: Border.all(color: color, width: 1.5),
      borderRadius: BorderRadius.circular(6),
    ),
    child: Text(
      text,
      style: Ui.label(
        size: 12,
      ).copyWith(color: UiPalette.text, fontWeight: FontWeight.w400),
    ),
  );

  /// WHAT IS ACTUALLY PRODUCED — the sum of every figure above, arrived at
  /// rather than asserted (if it ever disagrees with the header rate, a
  /// source is missing). A ring in gold, the figure inside.
  Widget _totalBadge(double net, bool stoppedByStore) => Padding(
    padding: const EdgeInsets.only(top: 8),
    child: Row(
      children: [
        Container(
          width: 64,
          height: 64,
          alignment: Alignment.center,
          decoration: BoxDecoration(
            shape: BoxShape.circle,
            border: Border.all(color: UiPalette.gold, width: 3),
          ),
          child: Text(
            '${net < 0 ? '−' : ''}${_amt(net.abs())}',
            style: Ui.value(size: 18).copyWith(
              color: net < 0
                  ? UiPalette.warn
                  : net > 0
                  ? UiPalette.better
                  : UiPalette.textFaint,
            ),
          ),
        ),
        const SizedBox(width: 10),
        Expanded(
          child: Text(
            stoppedByStore
                ? 'Total per hour — store full'
                : 'Total per hour',
            style: Ui.dim(size: 12).copyWith(color: UiPalette.textSoft),
          ),
        ),
      ],
    ),
  );

  Widget _subheading(String text) => Text(
    text.toUpperCase(),
    style: TextStyle(
      fontSize: 11,
      fontWeight: FontWeight.w400,
      letterSpacing: 1.1,
      color: UiPalette.accent,
    ),
  );

  /// Order "Produced by" by amount, by level, or by name — the field-picks-then-
  /// flips control the Housing/Work tabs use.
  Widget _sortPill() => MenuPill<String>(
    palette: PillPalette.cream,
    icon: Icons.swap_vert,
    label: switch (_sort) {
      'level' => 'Level',
      'name' => 'Name',
      _ => 'Amount',
    },
    engaged: _sort != null || !_descending,
    value: _sort ?? '',
    entries: const [
      MapEntry('', 'Amount'),
      MapEntry('level', 'Level'),
      MapEntry('name', 'Name'),
    ],
    trailing: PixelIcon(
      _descending ? Icons.arrow_downward : Icons.arrow_upward,
      size: 14,
      color: UiPalette.accent,
    ),
    selectedTrailing: _descending ? '↓' : '↑',
    onSelected: (v) {
      final picked = v.isEmpty ? null : v;
      setState(() {
        if (picked == _sort) {
          _descending = !_descending;
        } else {
          _sort = picked;
          _descending = true;
        }
      });
    },
  );

  /// A full-width button on a card: amber when it is the thing to do, a light
  /// tile otherwise.
  static Widget _actionButton(
    String label,
    VoidCallback onTap, {
    bool primary = true,
  }) => Pressable(
    onTap: onTap,
    child: Container(
      height: 38,
      alignment: Alignment.center,
      decoration: primary ? goldButton() : menuButton(),
      child: Text(
        label,
        style: Ui.label(size: 13).copyWith(
          color: primary ? goldButtonInk() : UiPalette.text,
          fontWeight: FontWeight.w400,
        ),
      ),
    ),
  );

  /// A drain not tied to any one building (refining, creature upkeep) — the same
  /// row, minus the tap and the level line it has nothing to show for.
  Widget _drainRow(ProductionSource s) => _row(
    icon: BuildingIcon(
      imageUrl: s.imageUrl,
      defId: s.defId,
      emoji: s.emoji,
      size: 38,
    ),
    name: s.count > 1 ? '${s.label} ×${s.count}' : s.label,
    value: '−${_amt(s.amount.abs())}/h',
    color: UiPalette.warn,
  );

  static Widget _row({
    required Widget icon,
    required String name,
    String? sub,
    required String value,
    required Color color,
    bool tile = true,
  }) => Container(
    margin: const EdgeInsets.only(bottom: 5),
    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
    decoration: tile ? raisedTile(radius: 10) : null,
    child: Row(
      children: [
        SizedBox(width: 44, child: Center(child: icon)),
        const SizedBox(width: 8),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                name,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: Ui.label(
                  size: 12.5,
                ).copyWith(color: UiPalette.text, fontWeight: FontWeight.w400),
              ),
              if (sub != null)
                Text(
                  sub,
                  style: Ui.dim(size: 10.5).copyWith(color: UiPalette.textSoft),
                ),
            ],
          ),
        ),
        Text(value, style: Ui.value(size: 12.5).copyWith(color: color)),
      ],
    ),
  );

  static Widget _bar(double frac, Color color, double height) => VoxelBar(
    value: frac,
    height: height,
    block: height < 10 ? 6 : 8,
    color: color,
  );

  // ── Formatting ────────────────────────────────────────────
  /// "1,240" — a whole number with thousands separators.
  static String _group(double v) {
    final s = v.round().abs().toString();
    final b = StringBuffer(v < 0 ? '-' : '');
    for (var i = 0; i < s.length; i++) {
      if (i > 0 && (s.length - i) % 3 == 0) b.write(',');
      b.write(s[i]);
    }
    return b.toString();
  }

  static String _amt(double v) => v.toStringAsFixed(v.abs() >= 100 ? 0 : 1);

  static String _perHour(double v) =>
      '${v > 0
          ? '+'
          : v < 0
          ? '−'
          : ''}${_amt(v.abs())}/h';

  static String _hours(double h) =>
      h >= 48 ? '${(h / 24).round()} d' : '${h.ceil()} h';
}

/// THE STORAGE SCREEN (user 2026-11-30): the bar and every building that adds
/// room to one resource, plus the way to build more. The resource page only
/// shows the bar; tapping it lands here.
class _ResourceStorageScreen extends StatefulWidget {
  final String resourceId;
  final String emoji;
  final String title;

  const _ResourceStorageScreen({
    required this.resourceId,
    required this.emoji,
    required this.title,
  });

  @override
  State<_ResourceStorageScreen> createState() => _ResourceStorageScreenState();
}

class _ResourceStorageScreenState extends State<_ResourceStorageScreen> {
  final _ctrl = SettlementController();

  @override
  Widget build(BuildContext context) => MenuScaffold(
    title: '${widget.emoji}  ${widget.title} · Storage',
    child: AnimatedBuilder(animation: _ctrl, builder: (context, _) => _body()),
  );

  Widget _body() {
    final stored = _ctrl.resources?.amountOf(widget.resourceId) ?? 0;
    final capacity = _ctrl.storageCapacity(widget.resourceId);
    if (capacity <= 0) {
      return Center(
        child: Text(
          'No limit — nothing to store.',
          style: Ui.dim(size: 12).copyWith(color: UiPalette.textSoft),
        ),
      );
    }
    final full = stored >= capacity;
    final frac = (stored / capacity).clamp(0.0, 1.0);
    final sources = _ctrl.storageSourcesByBuilding(widget.resourceId)
      ..sort((a, b) => b.$3.compareTo(a.$3));
    // The settlement's own base — never tied to a building, so it is a fixed line
    // above the sortable ones.
    final baseCap = capacity - sources.fold<double>(0, (a, s) => a + s.$3);
    final rate = _ctrl.hourlyRates[widget.resourceId] ?? 0;
    final outlook = _ResourceDetailScreenState._outlook(stored, capacity, rate);
    // Built like the resource page (user 2026-11-30): the buildings as tiles
    // across the whole width, the bar and the way to more room on one line at
    // the bottom.
    final castle = baseCap > 0 ? _castleOrNull() : null;
    final tiles = <Widget>[
      if (castle != null)
        _buildingTile(
          castle.$1,
          castle.$2,
          '+${baseCap.toStringAsFixed(0)}',
          sub: 'base room',
        ),
      for (final s in sources)
        _buildingTile(s.$1, s.$2, '+${s.$3.toStringAsFixed(0)}'),
    ];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        sectionLabel('Room from'),
        const SizedBox(height: 10),
        Expanded(
          child: ListView(
            padding: EdgeInsets.zero,
            children: [
              LayoutBuilder(
                builder: (context, c) {
                  const gap = 6.0;
                  final w = ((c.maxWidth - gap * 5) / 6).floorToDouble();
                  return Wrap(
                    spacing: gap,
                    runSpacing: gap,
                    children: [
                      for (final t in tiles) SizedBox(width: w, child: t),
                    ],
                  );
                },
              ),
            ],
          ),
        ),
        const SizedBox(height: 8),
        Row(
          crossAxisAlignment: CrossAxisAlignment.end,
          children: [
            SizedBox(
              width: 240,
              child: Container(
                padding: const EdgeInsets.all(10),
                decoration: raisedTile(radius: 10),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Row(
                      children: [
                        Expanded(
                          child: Text(
                            'STORED',
                            style: Ui.label(size: 12).copyWith(
                              color: UiPalette.accent,
                              letterSpacing: 1.1,
                            ),
                          ),
                        ),
                        Text(
                          '${_ResourceDetailScreenState._group(stored)} / '
                          '${_ResourceDetailScreenState._group(capacity)}',
                          style: Ui.value(size: 13).copyWith(
                            color: full ? UiPalette.warn : UiPalette.text,
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 8),
                    _ResourceDetailScreenState._bar(
                      frac,
                      full ? UiPalette.warn : UiPalette.gold,
                      12,
                    ),
                    if (outlook.isNotEmpty) ...[
                      const SizedBox(height: 4),
                      Text(
                        outlook,
                        style: Ui.dim(
                          size: 11,
                        ).copyWith(color: UiPalette.textSoft),
                      ),
                    ],
                  ],
                ),
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: _ResourceDetailScreenState._actionButton(
                'Build more storage',
                () => BuildMenuRequest.open(
                  context,
                  category: _storageCategory(),
                ),
                primary: full,
              ),
            ),
          ],
        ),
      ],
    );
  }

  /// The placed Castle (its base room), when there is one.
  (PlacedBuilding, BuildingDef)? _castleOrNull() {
    for (final b in _ctrl.buildings) {
      final def = placedDefOf(b);
      if (def != null && def.id == 'castle') return (b, def);
    }
    return null;
  }

  /// A building as a tile — the same box the resource page uses.
  Widget _buildingTile(
    PlacedBuilding b,
    BuildingDef def,
    String value, {
    String? sub,
  }) => Pressable(
    behavior: HitTestBehavior.opaque,
    onTap: () => showBuildingDetailDialog(context, _ctrl, b),
    child: Container(
      padding: const EdgeInsets.all(5),
      decoration: raisedTile(radius: 10),
      child: Column(
        children: [
          BuildingIcon(imageUrl: def.imageUrl, defId: def.id, size: 44),
          const SizedBox(height: 2),
          Text(
            def.name,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: Ui.label(
              size: 11,
            ).copyWith(color: UiPalette.text, fontWeight: FontWeight.w400),
          ),
          Text(
            sub ?? 'Lv ${b.level}',
            style: Ui.dim(size: 10).copyWith(color: UiPalette.textSoft),
          ),
          Text(value, style: Ui.value(size: 13).copyWith(color: UiPalette.text)),
        ],
      ),
    ),
  );

  // ── Ways forward ──────────────────────────────────────────
  /// The build-strip category of a building that adds room to this resource
  /// (Production if none is found).
  BuildingCategory _storageCategory() {
    final era = _ctrl.dungeonMaxStage;
    for (final def in kBuildingDefs.values) {
      final category = def.category;
      if (category == null || category == BuildingCategory.special) continue;
      if (def.effectEntry('storage', widget.resourceId, era) != null) {
        return category;
      }
    }
    return BuildingCategory.production;
  }

}
