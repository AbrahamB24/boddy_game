import 'package:flutter/material.dart' hide Text;
import '../../core/ui/snack.dart';
import '../../core/theme/kit_buttons.dart';

import '../../core/theme/ui_kit.dart';
import '../../core/theme/ui_theme.dart';
import '../../core/ui/pressable.dart';
import '../creatures/models/creature_instance.dart';
import '../creatures/services/creatures_controller.dart';
import '../creatures/widgets/trading_card.dart';
import '../social/social_actions.dart' show confirmDialog;
import '../common/widgets/recess_bar.dart';
import '../common/widgets/filter_pills.dart';
import 'build_menu_request.dart';
import 'data/building_definitions.dart' show BuildingCategory, BuildingDef;
import 'models/placed_building.dart';
import 'services/game_engine.dart';
import 'services/housing_overview.dart';
import 'services/work_overview.dart';
import 'settlement_controller.dart';
import 'sheets/building_detail_dialog.dart';
import 'widgets/building_icon.dart';
import '../../core/theme/voxel_kit.dart' show vr;
import '../../core/ui/game_text.dart';

/// THE WORKFORCE PAGE (user 2026-09-19, "Variante 6, Besetzung im Blick", with
/// two additions the user asked for: good SORTING, and what is PRODUCED — in
/// total and per monster).
///
/// At the top the goal and its state: seats staffed (with a bar), seats empty,
/// free monsters, and one gold button that fills every empty seat with the best
/// free monster available. (The settlement-wide "produced per hour" cell was
/// dropped 2026-09-20 — it stops being readable with many resources; every row
/// carries its own building's total.) The two tabs stand as a rail at the left.
/// Under it the sort chips (Need, Output, Level, Name, Post — tap the chosen one
/// again to reverse it) and a "needs workers" filter. Then one row per workshop
/// with each seat's monster, name and what IT makes, and the building's total on
/// the right. A workshop no road reaches is not in the list — a warning under it
/// says so.
///
/// Every figure comes from [buildWorkSites], which uses the economy's own
/// formulas (see work_overview.dart). A tap on a row opens the building's dialog,
/// where the crew is changed.
/// The two halves of the page (user 2026-09-20, "Variante 1, Zwei Reiter"): who
/// works where, and who lives where.
enum WorkTab { work, housing }

class WorkScreen extends StatefulWidget {
  /// Which half opens first — Housing when the header cell or a house sent you.
  final WorkTab startOn;

  const WorkScreen({super.key, this.startOn = WorkTab.work});

  @override
  State<WorkScreen> createState() => _WorkScreenState();
}

class _WorkScreenState extends State<WorkScreen> {
  final _settlement = SettlementController();
  final _creatures = CreaturesController();

  late final WorkTab _tab = widget.startOn;

  HouseSort _houseSort = HouseSort.rooms;
  bool _houseReversed = false;

  WorkSort _sort = WorkSort.need;
  bool _reversed = false;
  bool _needsOnly = false;

  final _search = TextEditingController();
  String _query = '';
  static final PillPalette _pills = PillPalette.cream;

  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }

  bool _matches(String name) =>
      _query.trim().isEmpty ||
      name.toLowerCase().contains(_query.trim().toLowerCase());

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: Listenable.merge([_settlement, _creatures]),
    builder: (context, _) {
      final connected = _settlement.connectedBuildingIds;
      final sites = buildWorkSites(
        buildings: _settlement.buildings,
        creatures: _creatures.creatures,
        connectedIds: connected,
        isWorking: _creatures.isWorkingNow,
        absenceOf: _absence,
        era: _settlement.dungeonMaxStage,
        energy: _settlement.energyMultiplier,
      );
      final summary = WorkSummary.of(sites);
      final free = _creatures.creatures.where(_isFree).toList();
      final plan = planFill(sites: sites, free: free);
      final shown = sortedSites(
        sites.where(
          (s) => (!_needsOnly || s.empty > 0) && _matches(s.def.name),
        ),
        _sort,
        reversed: _reversed,
      );
      final unlinked = disconnectedWorkshops(
        buildings: _settlement.buildings,
        connectedIds: connected,
      );
      final used = _settlement.housingUsed;
      final cap = _settlement.housingCapacity;
      final houses = buildHouseRows(
        buildings: _settlement.buildings,
        functional: (b) => GameEngine.functional(b, connected),
        era: _settlement.dungeonMaxStage,
      );
      // ONE half per page now (user 2026-11-30): the left rail with the two
      // switchable tabs is gone — the header strip opens Work and Housing as
      // two cells of its own. A slim stat line, the sort pills and the
      // buildings as tiles across the whole width (like a storage page), so the
      // list keeps the height.
      final housing = _tab == WorkTab.housing;
      return MenuScaffold(
        title: housing ? 'Housing' : 'Work',
        // The figures, the page's action and the search / filter / sort icons
        // all live in the header (user 2026-12-01).
        trailing: housing
            ? _housingHeader(used, cap, free: cap > used ? cap - used : 0)
            : _header(summary, free.length, plan),
        child: Padding(
          padding: const EdgeInsets.only(bottom: 10),
          child: housing
              ? _houseList(houses, used, cap)
              : _list(shown, unlinked, sites.isEmpty),
        ),
      );
    },
  );

  // ── Who is where ─────────────────────────────────────────────────────

  /// Why a posted monster is not at its post — the building dialog's words.
  String? _absence(CreatureInstance c) => c.isKo
      ? 'K.O.'
      : _creatures.isBreeding(c.id)
      ? 'breeding'
      : c.isHealing
      ? 'treatment'
      : null;

  /// A monster nobody has posted and who could go to work now.
  bool _isFree(CreatureInstance c) =>
      !c.isAssigned &&
      !c.isKo &&
      !c.isHealing &&
      !_creatures.isBreeding(c.id) &&
      !_creatures.isOnExpedition(c.id) &&
      !c.isTraining &&
      !c.isQueuedForTraining;

  // ── Housing ──────────────────────────────────────────────────────────

  Widget _housingHeader(int used, int cap, {required int free}) {
    final full = used >= cap;
    return _strip(
      cells: [
        _stat('$used/$cap', 'used', warn: full,
            bar: _bar(cap == 0 ? 0 : used / cap,
                width: 60, color: full ? UiPalette.warn : UiPalette.gold)),
        _stat('$free', 'free rooms', warn: full),
        _stat('$used', 'monsters'),
      ],
      button: GoldButton(
        'Build a house',
        height: 32,
        fontSize: 12,
        padding: const EdgeInsets.symmetric(horizontal: 10),
        // Closes back to the map and opens the build strip on Housing.
        onTap: () => BuildMenuRequest.open(
          context,
          category: BuildingCategory.housing,
        ),
      ),
      controls: [
        _searchPill(),
        _menuPill<HouseSort>(
          icon: Icons.swap_vert,
          label: 'Sort: ${_houseSort.label}',
          engaged: _houseSort != HouseSort.rooms || _houseReversed,
          value: _houseSort,
          entries: [for (final s in HouseSort.values) MapEntry(s, s.label)],
          arrow: _houseReversed ? '↑' : '↓',
          onSelected: (s) => setState(() {
            if (s == _houseSort) {
              _houseReversed = !_houseReversed;
            } else {
              _houseSort = s;
              _houseReversed = false;
            }
          }),
        ),
      ],
    );
  }

  /// THE HEADER READOUT: the figures, the page's one action and the icon
  /// controls, in one row beside the title.
  Widget _strip({
    required List<Widget> cells,
    required Widget button,
    required List<Widget> controls,
  }) => ConstrainedBox(
    constraints: const BoxConstraints(maxWidth: 760),
    child: FittedBox(
      fit: BoxFit.scaleDown,
      alignment: Alignment.centerRight,
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          for (final c in cells) ...[c, const SizedBox(width: 14)],
          button,
          for (final c in controls) ...[const SizedBox(width: 6), c],
        ],
      ),
    ),
  );

  Widget _searchPill() => SearchPill(
    controller: _search,
    onChanged: (v) => setState(() => _query = v),
    palette: _pills,
    hint: 'Search by building',
  );

  Widget _menuPill<T>({
    required IconData icon,
    required String label,
    required bool engaged,
    required T value,
    required List<MapEntry<T, String>> entries,
    required ValueChanged<T> onSelected,
    String? arrow,
  }) => MenuPill<T>(
    palette: _pills,
    icon: icon,
    label: label,
    engaged: engaged,
    value: value,
    entries: entries,
    selectedTrailing: arrow,
    onSelected: onSelected,
  );

  Widget _stat(String value, String label, {bool warn = false, Widget? bar}) =>
      Row(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.center,
        children: [
          Text(
            value,
            style: Ui.value(size: 15)
                .copyWith(color: warn ? UiPalette.warn : UiPalette.accent),
          ),
          const SizedBox(width: 6),
          Text(
            label,
            maxLines: 1,
            style: Ui.dim(size: 11).copyWith(color: UiPalette.textSoft),
          ),
          if (bar != null) ...[const SizedBox(width: 8), bar],
        ],
      );

  /// The buildings as tiles, four across (the storage pages' own grid).
  /// Every tile exactly the same size (user 2026-12-01): one width, one
  /// [height] per page.
  Widget _tileGrid(List<Widget> tiles, {required double height}) =>
      LayoutBuilder(
        builder: (context, c) {
          const gap = 6.0;
          final w = ((c.maxWidth - gap * 3) / 4).floorToDouble();
          return Wrap(
            spacing: gap,
            runSpacing: gap,
            children: [
              for (final t in tiles) SizedBox(width: w, height: height, child: t),
            ],
          );
        },
      );

  Widget _houseList(List<HouseRow> houses, int used, int cap) {
    final sorted = sortedHouses(
      houses.where((h) => _matches(h.def.name)),
      _houseSort,
      reversed: _houseReversed,
    );
    final onlyCastle =
        houses.isNotEmpty && houses.every((h) => h.def.isMainBuilding);
    return ListView(
      padding: const EdgeInsets.fromLTRB(10, 2, 10, 14),
      children: [
        if (houses.isEmpty)
          _note('Nothing shelters monsters yet — build a House.')
        else if (onlyCastle) ...[
          _note(
            'Only the Castle houses monsters so far. A House shelters more.',
          ),
          const SizedBox(height: 6),
        ],
        _tileGrid([for (final h in sorted) _houseTile(h)], height: 138),
      ],
    );
  }

  Widget _note(String text, {bool warn = false}) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
    decoration: warn
        ? BoxDecoration(
            color: UiPalette.warn.withValues(alpha: 0.1),
            borderRadius: vr(12),
            border: Border.all(color: UiPalette.warn.withValues(alpha: 0.4)),
          )
        : null,
    child: Text(
      text,
      style: warn
          ? const TextStyle(
              fontSize: 12,
              fontWeight: FontWeight.w400,
              color: UiPalette.warn,
            )
          : Ui.dim(size: 11.5).copyWith(color: UiPalette.textSoft),
    ),
  );

  Widget _houseTile(HouseRow h) => Pressable(
    behavior: HitTestBehavior.opaque,
    onTap: () => showBuildingDetailDialog(context, _settlement, h.building),
    child: Container(
      padding: const EdgeInsets.all(6),
      decoration: raisedTile(radius: 10),
      child: Column(
        children: [
          BuildingIcon(imageUrl: h.def.imageUrl, defId: h.def.id, size: 60),
          const SizedBox(height: 2),
          Text(
            h.def.name,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: Ui.label(
              size: 12,
            ).copyWith(color: UiPalette.text, fontWeight: FontWeight.w400),
          ),
          Text(
            'Lv ${h.building.level}',
            style: Ui.dim(size: 10.5).copyWith(color: UiPalette.textSoft),
          ),
          Text(
            '+${h.rooms.round()} rooms',
            style: Ui.value(size: 13).copyWith(color: UiPalette.accent),
          ),
        ],
      ),
    ),
  );

  // ── Header: the goal and its state ───────────────────────────────────

  Widget _header(WorkSummary s, int freeCount, List<PlannedSeat> plan) {
    return _strip(
      cells: [
        _stat('${s.staffed}/${s.cap}', 'staffed',
            bar: _bar(s.cap == 0 ? 0 : s.staffed / s.cap, width: 60)),
        _stat('${s.empty}', 'empty', warn: s.empty > 0),
        _stat('$freeCount', 'free'),
      ],
      button: GoldButton(
        plan.isEmpty
            ? 'Fill seats'
            : 'Fill ${plan.length} seat${plan.length == 1 ? '' : 's'}',
        height: 32,
        fontSize: 12,
        padding: const EdgeInsets.symmetric(horizontal: 10),
        onTap: plan.isEmpty ? null : () => _fill(plan),
      ),
      controls: [
        _searchPill(),
        _menuPill<bool>(
          icon: Icons.filter_alt_outlined,
          label: _needsOnly ? 'Needs workers only' : 'All workshops',
          engaged: _needsOnly,
          value: _needsOnly,
          entries: const [
            MapEntry(false, 'All workshops'),
            MapEntry(true, 'Needs workers only'),
          ],
          onSelected: (v) => setState(() => _needsOnly = v),
        ),
        _menuPill<WorkSort>(
          icon: Icons.swap_vert,
          label: 'Sort: ${_sort.label}',
          engaged: _sort != WorkSort.need || _reversed,
          value: _sort,
          entries: [for (final s in WorkSort.values) MapEntry(s, s.label)],
          arrow: _reversed ? '↑' : '↓',
          onSelected: (s) => setState(() {
            if (s == _sort) {
              _reversed = !_reversed;
            } else {
              _sort = s;
              _reversed = false;
            }
          }),
        ),
      ],
    );
  }

  Widget _bar(double fraction, {double width = 120, Color? color}) => SizedBox(
    width: width,
    child: RecessBar(
      value: fraction,
      color: color ?? (fraction >= 1 ? UiPalette.better : UiPalette.gold),
      height: 8,
      onDark: true,
      animationDuration: Duration.zero,
    ),
  );

  Future<void> _fill(List<PlannedSeat> plan) async {
    final ok = await confirmDialog(
      context,
      title: 'Fill ${plan.length} empty seat${plan.length == 1 ? '' : 's'}?',
      body:
          'Your best free monsters take the empty seats, the best pairing '
          'first. You can change any of them afterwards.',
      confirmLabel: 'Fill',
    );
    if (!ok || !mounted) return;
    var done = 0;
    String? lastError;
    for (final p in plan) {
      final err = await _settlement.assignCreatureToWorkshop(
        p.creature.id,
        p.building.id,
        p.role.stat,
      );
      if (err == null) {
        done++;
      } else {
        lastError = err;
      }
    }
    if (!mounted) return;
    context.snack(
          lastError == null
              ? 'Filled $done seat${done == 1 ? '' : 's'}.'
              : 'Filled $done of ${plan.length} — $lastError',
    );
  }

  // ── The list ─────────────────────────────────────────────────────────

  Widget _list(
    List<WorkSite> shown,
    List<({PlacedBuilding building, BuildingDef def})> unlinked,
    bool noWorkshops,
  ) {
    if (noWorkshops && unlinked.isEmpty) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Text(
            'No functional workshops yet — build (and road-connect) a work '
            'building first.',
            textAlign: TextAlign.center,
            style: Ui.dim(size: 12).copyWith(color: UiPalette.textSoft),
          ),
        ),
      );
    }
    return ListView(
      padding: const EdgeInsets.fromLTRB(10, 2, 10, 14),
      children: [
        if (shown.isEmpty && !noWorkshops)
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 18),
            child: Text(
              'Every seat is staffed.',
              textAlign: TextAlign.center,
              style: Ui.dim(size: 12).copyWith(color: UiPalette.textSoft),
            ),
          ),
        _tileGrid([for (final s in shown) _siteTile(s)], height: 168),
        if (unlinked.isNotEmpty) const SizedBox(height: 7),
        for (final u in unlinked) ...[
          _unlinkedRow(u.def),
          const SizedBox(height: 7),
        ],
      ],
    );
  }

  Widget _siteTile(WorkSite s) => Pressable(
    behavior: HitTestBehavior.opaque,
    onTap: () => showBuildingDetailDialog(context, _settlement, s.building),
    child: Container(
      padding: const EdgeInsets.all(6),
      decoration: raisedTile(radius: 10),
      child: Column(
        children: [
          // Header: the building, its name and level side by side.
          Row(
            children: [
              BuildingIcon(imageUrl: s.def.imageUrl, defId: s.def.id, size: 40),
              const SizedBox(width: 6),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      s.def.name,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: Ui.label(size: 12).copyWith(
                        color: UiPalette.text,
                        fontWeight: FontWeight.w400,
                      ),
                    ),
                    Text(
                      'Lv ${s.building.level}${s.paused ? '  ⏸️ paused' : ''}',
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: Ui.dim(size: 10.5)
                          .copyWith(color: UiPalette.textSoft),
                    ),
                  ],
                ),
              ),
            ],
          ),
          // The crew as small trading cards, shrunk to the room left so a
          // big crew never makes its tile taller.
          Expanded(
            child: Center(
              child: FittedBox(
                fit: BoxFit.scaleDown,
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    for (final seat in s.seats) ...[
                      _seat(seat),
                      const SizedBox(width: 4),
                    ],
                  ],
                ),
              ),
            ),
          ),
          Text(
            [
              '${s.staffed}/${s.cap}',
              if (s.totalParts.isNotEmpty) s.totalParts.first,
            ].join('  ·  '),
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: Ui.value(size: 12).copyWith(
              color: s.empty > 0 ? UiPalette.warn : UiPalette.better,
            ),
          ),
        ],
      ),
    ),
  );

  /// One seat: the monster as a small trading card (or a dashed "+" box when
  /// empty), 50 px wide in the card's own 0.6 shape.
  Widget _seat(WorkSeat seat) {
    const w = 50.0;
    const h = w / 0.6;
    final c = seat.creature;
    final away = seat.absence != null;
    if (c == null) {
      return const SizedBox(width: w, height: h, child: EmptySeat(radius: 6));
    }
    return Opacity(
      opacity: away ? 0.5 : 1,
      child: SizedBox(
        width: w,
        height: h,
        child: IgnorePointer(child: TradingCard(c, showHp: false)),
      ),
    );
  }

  Widget _unlinkedRow(BuildingDef def) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
    decoration: BoxDecoration(
      color: UiPalette.warn.withValues(alpha: 0.1),
      borderRadius: vr(12),
      border: Border.all(color: UiPalette.warn.withValues(alpha: 0.4)),
    ),
    child: Row(
      children: [
        BuildingIcon(imageUrl: def.imageUrl, defId: def.id, size: 28),
        const SizedBox(width: 10),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                '${def.name} · not connected to a road',
                style: Ui.label(size: 12.5).copyWith(
                  color: UiPalette.warn,
                  fontWeight: FontWeight.w400,
                ),
              ),
              Text(
                'Nobody can work here until a road reaches it.',
                style: Ui.dim(size: 10.5).copyWith(color: UiPalette.textSoft),
              ),
            ],
          ),
        ),
      ],
    ),
  );
}
