import 'package:flutter/material.dart' hide Text;
import 'package:flutter/services.dart' show FilteringTextInputFormatter;
import '../../core/ui/kit_pager.dart';
import '../../core/theme/kit_buttons.dart';

import '../../core/theme/ui_kit.dart';
import '../../core/theme/kit_inputs.dart' show KitField;
import '../../core/theme/ui_theme.dart';
import '../../core/ui/feel.dart';
import '../../core/ui/motion.dart' show FxSwap;
import '../../core/ui/snack.dart';
import '../common/widgets/filter_pills.dart';
import '../common/widgets/pop_tile.dart';
import '../../core/ui/pressable.dart';
import '../../core/theme/voxel_icons.dart';
import '../creatures/models/creature_enums.dart' show CreatureElement;
import '../common/widgets/recess_bar.dart';
import '../creatures/egg_detail_screen.dart';
import '../creatures/models/breeding_job.dart';
import '../creatures/models/creature_instance.dart';
import '../creatures/models/species_def.dart';
import '../creatures/services/breeding_controller.dart';
import '../creatures/services/creature_power.dart';
import '../creatures/services/creatures_controller.dart';
import '../creatures/widgets/creature_family.dart' show CreatureFace;
import '../creatures/widgets/creature_head_tile.dart';
import '../creatures/widgets/egg_trading_card.dart';
import '../creatures/widgets/egg_details.dart' show EggGeneTable;
import '../common/widgets/monster_tile_grid.dart' show kMonsterTileAspect;
import 'data/item_definitions.dart';
import 'data/resource_icons.dart';
import 'resources_screen.dart' show ResourceShelves;
import 'services/new_items.dart';
import 'settlement_controller.dart';
import '../../core/theme/voxel_kit.dart' show vr, blockBox;
import '../../core/ui/game_text.dart';

/// The bag: everything the settlement owns that isn't a resource.
///
/// It had no home before (user 2026-07-25: "meine Items sind aktuell nicht
/// sichtbar, ich muss auf diese zugreifen können vom Homescreen aus") — items
/// only surfaced where they happened to be usable: the Workshop's recipe chips,
/// a monster's detail screen, the battle menu. So a potion you owned was
/// invisible until the exact moment you needed it, and there was no way to ask
/// "what have I got?".
///
/// Heals and revives can be used straight from here. Everything else says where
/// it is used instead of offering a button that would need a fight or a hunt to
/// mean anything.
///
/// ── A SCREEN, NOT A SHEET (user 2026-07-31: "bag soll ein eigener screen
/// sein") ──
///
/// A place you go to and come back from is a page: the bag has three drawers,
/// opens monster pickers and pushes an egg's own screen on top of itself.
///
/// ── "Raster und Detail" (user 2026-09-19, picked from ten layouts) ──
///
/// Left, the drawer's contents as TILES; right, the chosen one in full. The
/// picker step that heals and revives used to need — pick the item, then pick the
/// monster from a list that opened under it — is gone: the monsters that could
/// take the chosen item stand in the detail, each with its own "Use".
Future<void> openBag(BuildContext context) =>
    pushMenu<void>(context, const BagScreen());

/// The bag's DRAWERS (user 2026-07-27: "mache beim Bag verschiedene
/// Reiter/Kategorien wie Ressourcenpakete (kommen noch)/Items/Eggs etc.").
///
/// One flat list mixed eggs in with the consumables and would have mixed
/// resource packs in on top — three things you reach for at completely
/// different moments. A drawer each keeps every list short enough to read at a
/// glance.
enum _BagTab {
  items('Items', Icons.healing),
  eggs('Eggs', Icons.egg),
  packs('Resource packs', Icons.inventory_2),
  resources('Resources', Icons.forest);

  final String label;
  final IconData icon;
  const _BagTab(this.label, this.icon);
  String get short => this == packs
      ? 'Packs'
      : this == resources
      ? 'Stores'
      : label;
}

class BagScreen extends StatefulWidget {
  const BagScreen({super.key});

  @override
  State<BagScreen> createState() => _BagScreenState();
}

class _BagScreenState extends State<BagScreen>
    with SingleTickerProviderStateMixin {
  final _ctrl = SettlementController();
  final _creatures = CreaturesController();
  final _breeding = BreedingController();

  /// The item id (or pack id) whose pack is being opened right now — a pack's
  /// button is dead while its own redeem is in flight.
  String? _using;

  /// How many of the chosen pack "Open" opens at once.
  int _openQty = 1;

  /// What is chosen in each drawer; null (or an id that is gone) = the first.
  String? _selItem;
  String? _selPack;
  String? _selEgg;

  _BagTab _tab = _BagTab.items;

  // Search / filter / sort (user 2026-12-06). Filter and sort reset when the
  // drawer changes, since each drawer offers its own; the search text stays.
  static final PillPalette _pills = PillPalette.cream;
  final _searchCtrl = TextEditingController();
  String _query = '';
  String _filter = '';
  String _sort = 'name';

  /// A frozen copy of NewItems' counts, taken the instant this screen opens.
  /// Opening a drawer marks ITS news as seen (user 2026-12-26), while this
  /// screen keeps showing what WAS new for as long as it is open.
  late final Map<String, int> _newSnapshot;

  /// The eggs that were new when this screen first saw them.
  final Set<String> _newEggs = {};

  /// Marks what the open drawer shows as seen.
  void _markDrawerSeen() {
    switch (_tab) {
      case _BagTab.items:
        NewItems().markSeen(_newSnapshot.keys.where((id) => !isPackId(id)));
      case _BagTab.packs:
        NewItems().markSeen(_newSnapshot.keys.where(isPackId));
      case _BagTab.eggs:
        NewItems().markEggsSeen(_breeding.eggs.map((j) => j.id));
      case _BagTab.resources:
        break;
    }
  }

  @override
  void initState() {
    super.initState();
    _newSnapshot = NewItems().snapshot();
    _markDrawerSeen();
    // The eggs drawer reads BreedingController's list, which is loaded lazily.
    // Both halves matter (user 2026-07-27): [load] fetches the rows if no
    // screen has yet, and [refreshEggs] promotes a mating that finished while
    // the bag was being opened.
    _breeding.addListener(_onChanged);
    _creatures.addListener(_onChanged);
    _breeding.load().then((_) => _breeding.refreshEggs());
  }

  @override
  void dispose() {
    _breeding.removeListener(_onChanged);
    _creatures.removeListener(_onChanged);
    _searchCtrl.dispose();
    super.dispose();
  }

  void _onChanged() {
    if (mounted) setState(() {});
  }

  /// Monsters an out-of-battle item can actually be spent on: hurt ones for a
  /// heal, K.O.'d ones for a revive — the most hurt first. Listing the rest
  /// would only offer taps that get refused.
  List<CreatureInstance> _targetsFor(ItemDef def) {
    final list = switch (def.kind) {
      ItemKind.heal =>
        _creatures.creatures.where((c) => !c.isKo && c.hp < c.maxHp).toList(),
      ItemKind.revive => _creatures.creatures.where((c) => c.isKo).toList(),
      _ => <CreatureInstance>[],
    };
    double frac(CreatureInstance c) => c.maxHp <= 0 ? 0 : c.hp / c.maxHp;
    list.sort((a, b) => frac(a).compareTo(frac(b)));
    return list;
  }

  Future<void> _use(ItemDef def, CreatureInstance c) async {
    final err = await _creatures.useItemOn(def.id, c);
    if (!mounted) return;
    if (err != null) {
      Feel.deny();
      context.snack(err, error: true);
    }
    setState(() {});
  }

  @override
  Widget build(BuildContext context) {
    final bag = _ctrl.items;
    // Unknown ids (an item deleted in authoring while still in a bag) are shown
    // raw rather than dropped — silently swallowing a possession is worse.
    // A pack IS an item (see item_definitions), so the two drawers split one
    // bag rather than reading two.
    final rawPacks = bag.entries
        .where((e) => e.value > 0 && isPackId(e.key))
        .toList();
    final rawEntries = bag.entries
        .where((e) => e.value > 0 && !isPackId(e.key))
        .toList();
    final packs = _prepItems(rawPacks, _BagTab.packs);
    final entries = _prepItems(rawEntries, _BagTab.items);
    // EGGS ARE ITEMS (user 2026-07-26: "Bitte ei als Item bezeichnen und somit
    // in den Bag senden können"). They are not kItemDefs rows and cannot be —
    // an egg carries the two parents its child's genes are rolled from, which a
    // fungible id→count bag has nowhere to put. So the bag lists them as their
    // own kind of item: one entry each, named by species.
    final allEggs = _breeding.eggs;
    // Collected here (the eggs load lazily) and kept for this visit, so the
    // marks stay up after the drawer is marked seen.
    _newEggs.addAll([
      for (final j in allEggs)
        if (NewItems().isNewEgg(j.id)) j.id,
    ]);
    if (_tab == _BagTab.eggs) _markDrawerSeen();
    final eggs = _prepEggs(allEggs);
    int newIn(Iterable<MapEntry<String, int>> list) =>
        list.fold<int>(0, (s, e) => s + _newOf(e.key, e.value));
    return MenuScaffold(
      // No icon (user 2026-07-27) — the newer menus name themselves in words.
      title: 'Bag',
      // Search, filter and sort live in the header; the drawers are an icon
      // rail down the left edge (user 2026-12-06).
      // The drawers sit in the middle of the header, on the app's one tab
      // plate (KitTabs: recessed row, gold-rimmed chosen tab).
      center: _tabRail({
        _BagTab.items: newIn(rawEntries),
        _BagTab.eggs: allEggs.where((j) => _newEggs.contains(j.id)).length,
        _BagTab.packs: newIn(rawPacks),
        _BagTab.resources: 0,
      }),
      trailing: _tools(),
      // The drawer list and its chosen item ARE different Gebiete (user
      // 2026-09-29, "Trennlinien und Zonen gemischt", app-wide) — browsing
      // versus the one thing you are looking at in full — so the detail
      // side gets a [zoneBox] of its own. (MenuScaffold is the one card
      // now — no [pageCard] here.)
      child: Padding(
        padding: const EdgeInsets.only(bottom: 10),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // LEFT: the drawers and the chosen drawer's tiles.
            Expanded(
              flex: _tab == _BagTab.eggs ? 9 : 14,
              child: Column(
                children: [
                  Expanded(
                    child: FxSwap(
                      id: _tab,
                      child: switch (_tab) {
                      _BagTab.items => _tileDrawer(
                        entries,
                        _selItem,
                        (id) => setState(() => _selItem = id),
                        'No items.\n\nCraft them in the Workshop, buy them at '
                        'the Trade Center, or win them on the map.',
                      ),
                      _BagTab.eggs => _eggDrawer(eggs),
                      _BagTab.packs => _tileDrawer(
                        packs,
                        _selPack,
                        (id) => setState(() {
                          _selPack = id;
                          _openQty = 1;
                        }),
                        'No resource packs.\n\nThey are won on the map — every '
                        'battle pays one — and open into your stores from here.',
                      ),
                      // All stores at a glance (user 2026-11-30: moved here
                      // from the chest button on the map).
                      _BagTab.resources => const Padding(
                        padding: EdgeInsets.fromLTRB(2, 12, 2, 0),
                        child: ResourceShelves(),
                      ),
                    },
                    ),
                  ),
                ],
              ),
            ),
            // RIGHT: the chosen one, in full (the resources tab uses the
            // whole width instead).
            if (_tab != _BagTab.resources) ...[
              const SizedBox(width: 14),
              Expanded(
                flex: _tab == _BagTab.eggs ? 16 : 11,
                child: zoneBox(
                  padding: EdgeInsets.zero,
                  child: FxSwap(
                    id: _tab,
                    child: switch (_tab) {
                      _BagTab.items => _itemDetail(_chosen(entries, _selItem)),
                      _BagTab.eggs => _eggDetail(_chosenEgg(eggs)),
                      _BagTab.packs => _itemDetail(_chosen(packs, _selPack)),
                      _BagTab.resources => const SizedBox.shrink(),
                    },
                  ),
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }

  /// The chosen entry of a drawer — the first when nothing (or something that
  /// is gone) is chosen.
  MapEntry<String, int>? _chosen(List<MapEntry<String, int>> list, String? id) {
    if (list.isEmpty) return null;
    for (final e in list) {
      if (e.key == id) return e;
    }
    return list.first;
  }

  BreedingJob? _chosenEgg(List<BreedingJob> eggs) {
    if (eggs.isEmpty) return null;
    for (final j in eggs) {
      if (j.id == _selEgg) return j;
    }
    return eggs.first;
  }

  /// The drawers as an icon rail, each badged with how much in it is new.
  Widget _tabRail(Map<_BagTab, int> counts) => Container(
    padding: const EdgeInsets.all(3),
    decoration: blockBox(
      color: UiPalette.tan.withValues(alpha: 0.18),
      borderRadius: vr(12),
    ),
    child: Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        for (final t in _BagTab.values)
          Pressable(
            sound: false,
            onTap: () => setState(() {
              if (t != _tab) Feel.sfx(Sfx.uiTab);
              _tab = t;
              _openQty = 1;
              _filter = '';
              _sort = _defaultSort(t);
              _markDrawerSeen();
            }),
            child: Container(
              width: 60,
              padding: const EdgeInsets.symmetric(vertical: 3),
              alignment: Alignment.center,
              decoration: t == _tab ? selectedTab() : null,
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Stack(
                    clipBehavior: Clip.none,
                    alignment: Alignment.center,
                    children: [
                      // Items wear the golden flask, eggs the golden egg
                      // (user 2026-12-26).
                      if (t == _BagTab.items || t == _BagTab.eggs)
                        Image.asset(
                          t == _BagTab.items
                              ? 'assets/images/icons/bag_items.webp'
                              : 'assets/images/icons/gold_egg.webp',
                          width: 26,
                          height: 26,
                          cacheWidth: 78,
                          filterQuality: FilterQuality.medium,
                        )
                      else
                        PixelIcon(
                          t.icon,
                          size: 24,
                          color: t == _tab
                              ? selectedTabInk
                              : UiPalette.textSoft,
                        ),
                      if ((counts[t] ?? 0) > 0)
                        Positioned(
                          right: -6,
                          top: -4,
                          child: CountBadge(counts[t]!),
                        ),
                    ],
                  ),
                  const SizedBox(height: 1),
                  Text(
                    t.short,
                    maxLines: 1,
                    style: Ui.label(size: 9.5).copyWith(
                      color: t == _tab ? selectedTabInk : UiPalette.textSoft,
                    ),
                  ),
                ],
              ),
            ),
          ),
      ],
    ),
  );

  // ── Search · filter · sort ───────────────────────────────
  String _defaultSort(_BagTab t) => t == _BagTab.eggs ? 'power' : 'name';

  static String _itemGroup(ItemKind? k) => switch (k) {
    ItemKind.heal || ItemKind.revive => 'heal',
    ItemKind.buff ||
    ItemKind.catchBoost ||
    ItemKind.cureStatus ||
    ItemKind.cureDebuffs => 'battle',
    _ => 'other',
  };

  List<MapEntry<String, int>> _prepItems(
    List<MapEntry<String, int>> list,
    _BagTab tab,
  ) {
    final q = _query.trim().toLowerCase();
    final filter = tab == _tab ? _filter : '';
    String nameOf(MapEntry<String, int> e) => kItemDefs[e.key]?.name ?? e.key;
    final out = list.where((e) {
      if (q.isNotEmpty && !nameOf(e).toLowerCase().contains(q)) return false;
      if (filter.isNotEmpty && _itemGroup(kItemDefs[e.key]?.kind) != filter) {
        return false;
      }
      return true;
    }).toList();
    final byCount = tab == _tab && _sort == 'count';
    out.sort((a, b) {
      if (byCount) {
        final c = b.value.compareTo(a.value);
        if (c != 0) return c;
      }
      return nameOf(a).compareTo(nameOf(b));
    });
    return out;
  }

  List<BreedingJob> _prepEggs(List<BreedingJob> list) {
    final q = _query.trim().toLowerCase();
    final filter = _tab == _BagTab.eggs ? _filter : '';
    String nameOf(BreedingJob j) =>
        kSpeciesDefs[j.speciesId]?.name ?? j.speciesId;
    int power(BreedingJob j) => j.hasChildGenes ? genePower(j.childBase) : 0;
    final out = list.where((j) {
      if (q.isNotEmpty && !nameOf(j).toLowerCase().contains(q)) return false;
      if (filter.isNotEmpty &&
          kSpeciesDefs[j.speciesId]?.element.name != filter) {
        return false;
      }
      return true;
    }).toList();
    final sort = _tab == _BagTab.eggs ? _sort : 'power';
    out.sort((a, b) {
      switch (sort) {
        case 'name':
          return nameOf(a).compareTo(nameOf(b));
        case 'age':
          return b.readyAt.compareTo(a.readyAt);
        default:
          final c = power(b).compareTo(power(a));
          return c != 0 ? c : nameOf(a).compareTo(nameOf(b));
      }
    });
    return out;
  }

  Widget _tools() {
    if (_tab == _BagTab.resources) return const SizedBox.shrink();
    final eggs = _tab == _BagTab.eggs;
    final List<MapEntry<String, String>> filterEntries = eggs
        ? [
            const MapEntry('', 'All types'),
            for (final e in CreatureElement.values)
              if (e != CreatureElement.neutral) MapEntry(e.name, e.label),
          ]
        : _tab == _BagTab.items
        ? const [
            MapEntry('', 'All items'),
            MapEntry('heal', 'Healing'),
            MapEntry('battle', 'Battle'),
            MapEntry('other', 'Other'),
          ]
        : const [];
    final List<MapEntry<String, String>> sortEntries = eggs
        ? const [
            MapEntry('power', 'Power'),
            MapEntry('name', 'Name'),
            MapEntry('age', 'Newest'),
          ]
        : const [MapEntry('name', 'Name'), MapEntry('count', 'Amount')];
    final sortLabel = sortEntries.firstWhere((e) => e.key == _sort).value;
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        SearchPill(
          controller: _searchCtrl,
          onChanged: (v) => setState(() => _query = v),
          palette: _pills,
        ),
        if (filterEntries.isNotEmpty) ...[
          const SizedBox(width: 8),
          MenuPill<String>(
            icon: Icons.filter_alt,
            label: 'Filter',
            engaged: _filter.isNotEmpty,
            value: _filter,
            entries: filterEntries,
            onSelected: (v) => setState(() => _filter = v),
            palette: _pills,
          ),
        ],
        const SizedBox(width: 8),
        MenuPill<String>(
          icon: Icons.swap_vert,
          label: 'Sort: $sortLabel',
          engaged: _sort != _defaultSort(_tab),
          value: _sort,
          entries: sortEntries,
          onSelected: (v) => setState(() => _sort = v),
          palette: _pills,
        ),
      ],
    );
  }

  Widget _empty(String message) => Center(
    child: Padding(
      padding: const EdgeInsets.all(28),
      child: Text(
        message,
        textAlign: TextAlign.center,
        style: Ui.dim(
          size: 12,
        ).copyWith(color: UiPalette.textSoft, height: 1.4),
      ),
    ),
  );

  // ── The tiles ────────────────────────────────────────────
  Widget _tileDrawer(
    List<MapEntry<String, int>> list,
    String? selectedId,
    ValueChanged<String> onSelect,
    String emptyMessage,
  ) {
    if (list.isEmpty) return _empty(emptyMessage);
    final chosen = _chosen(list, selectedId)!.key;
    return KitPagedGrid(
      padding: const EdgeInsets.all(14),
      maxItemWidth: 104,
      spacing: 10,
      // Taller with larger system text, so name and count keep their lines.
      itemHeight: 108 +
          (MediaQuery.textScalerOf(context).scale(13) - 14.56).clamp(0.0, 20.0) * 2,
      itemCount: list.length,
      itemBuilder: (_, i) => _itemTile(
        list[i].key,
        list[i].value,
        list[i].key == chosen,
        onSelect,
      ),
    );
  }

  /// How many of [id] to mark as new — never more than are [held].
  int _newOf(String id, int held) {
    final n = _newSnapshot[id] ?? 0;
    return n < held ? n : held;
  }

  /// One item as a square tile: its glyph, its name, how many, and a gold dot
  /// when some arrived since the bag was last opened. The chosen one wears an
  /// amber rim.
  Widget _itemTile(
    String id,
    int count,
    bool selected,
    ValueChanged<String> onSelect,
  ) {
    final def = kItemDefs[id];
    final newCount = _newOf(id, count);
    // The same box as the resource shelves (user 2026-12-06): the glyph big and
    // hanging over the top edge, the name, the count; a gold badge marks what
    // arrived since the bag was last opened.
    return PopTile(
      art: Center(
        child: Text(def?.emoji ?? '❔', style: const TextStyle(fontSize: 38)),
      ),
      // A pack reads as what it holds — "10 Fish", "100 Stone" (user 2026-12-06).
      name:
          def != null &&
              def.kind == ItemKind.resourcePack &&
              def.resourceId != null
          ? '${def.magnitude.toStringAsFixed(0)} ${resourceName(def.resourceId!)}'
          : def?.name ?? id,
      line: '×$count',
      lineColor: UiPalette.accent,
      badge: newCount > 0 ? 'new' : null,
      selected: selected,
      onTap: () => onSelect(id),
    );
  }

  // ── The eggs ─────────────────────────────────────────────
  /// THE EGGS, AS THE HATCHERY SHOWS THEM (user 2026-07-27: "Nimm das Design
  /// von den Eggs der Hatchery fuer den Bag. Es muessen nur die Eier, Power und
  /// name angezeigt werden") — [EggCard] is the tile the Hatchery's slot and its
  /// picker already use. A tap CHOOSES the egg; the detail opens it.
  Widget _eggDrawer(List<BreedingJob> eggs) {
    if (eggs.isEmpty) {
      return _empty(
        'No eggs.\n\nPair two monsters in the Breeding Farm — the egg they lay '
        'lands here.',
      );
    }
    final chosen = _chosenEgg(eggs)!.id;
    // The gene-quality bar on each card is measured against the best egg shown.
    final best = eggs.fold<int>(
      0,
      (m, e) => _eggPower(e) > m ? _eggPower(e) : m,
    );
    return KitPagedGrid(
      padding: const EdgeInsets.all(14),
      maxItemWidth: 120,
      aspectRatio: kMonsterTileAspect,
      minScale: 0.85,
      spacing: 12,
      runSpacing: 12,
      itemCount: eggs.length,
      itemBuilder: (_, i) {
        final card = EggTradingCard(
          job: eggs[i],
          quality: best <= 0 ? null : _eggPower(eggs[i]) / best,
          selected: eggs[i].id == chosen,
          onTap: () => setState(() => _selEgg = eggs[i].id),
        );
        if (!_newEggs.contains(eggs[i].id)) return card;
        return Stack(
          fit: StackFit.expand,
          clipBehavior: Clip.none,
          children: [
            card,
            const Positioned(right: -4, top: -6, child: _NewTag()),
          ],
        );
      },
    );
  }

  int _eggPower(BreedingJob e) => e.hasChildGenes ? genePower(e.childBase) : 0;

  Widget _eggDetail(BreedingJob? job) {
    if (job == null) {
      return _empty('Nothing to show — no eggs yet.');
    }
    return Padding(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          // ONLY THE STATS (user 2026-12-06: the egg, its name and power are
          // gone) — all of them, never scrolled: if the pane is short, the table
          // scales down to fit instead.
          Expanded(
            child: LayoutBuilder(
              builder: (context, c) => FittedBox(
                fit: BoxFit.scaleDown,
                alignment: Alignment.topCenter,
                child: SizedBox(
                  width: c.maxWidth,
                  child: EggGeneTable(
                    key: ValueKey(job.id),
                    job: job,
                    columns: 2,
                  ),
                ),
              ),
            ),
          ),
          const SizedBox(height: 8),
          GoldButton(
            'Open egg',
            expand: true,
            height: null,
            fontSize: 15,
            // A TAP OPENS THE EGG (user 2026-07-27): the stats are what you came
            // to look at, and the trip to the Hatchery is one button further on.
            onTap: () => pushMenu(context, EggDetailScreen(eggId: job.id)),
          ),
        ],
      ),
    );
  }

  // ── The detail ───────────────────────────────────────────
  /// The chosen item, in full: what it is and how many, then what can be done
  /// with it — the monsters that could take a potion (each with its own "Use"),
  /// a pack's "Open" with what it costs, or where an item is used.
  Widget _itemDetail(MapEntry<String, int>? entry) {
    if (entry == null) {
      return _empty('Nothing chosen yet.');
    }
    final id = entry.key;
    final count = entry.value;
    final def = kItemDefs[id];
    // How many of THIS item arrived since the bag was last opened (user
    // 2026-08-29: "die entsprechenden Items markieren, welche neu sind und
    // wieviele") — off the frozen snapshot, not NewItems' live map.
    final newCount = _newOf(id, count);
    return Padding(
      padding: const EdgeInsets.fromLTRB(16, 16, 16, 14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          // Narrow (a 568-px phone, large text): a smaller picture, and the
          // words keep their lines instead of breaking letter by letter.
          LayoutBuilder(builder: (context, hc) {
            final narrow = hc.maxWidth < 280;
            return Row(
            children: [
              Text(
                def?.emoji ?? '❔',
                style: TextStyle(fontSize: narrow ? 30 : 44, height: 1),
              ),
              SizedBox(width: narrow ? 8 : 14),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      def?.name ?? id,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: Ui.title(size: narrow ? 15 : 18).copyWith(color: UiPalette.text),
                    ),
                    // A resource pack explains itself in its own block below.
                    if (def?.kind != ItemKind.resourcePack)
                      Text(
                        maxLines: 3,
                        overflow: TextOverflow.ellipsis,
                        def?.description ??
                            "This item no longer exists in the content — it can't be used.",
                        style: Ui.dim(size: 12).copyWith(
                          color: def == null
                              ? UiPalette.warn
                              : UiPalette.textSoft,
                        ),
                      ),
                  ],
                ),
              ),
              Column(
                crossAxisAlignment: CrossAxisAlignment.end,
                children: [
                  Text(
                    '×$count',
                    style: Ui.value(size: 20).copyWith(color: UiPalette.accent),
                  ),
                  if (newCount > 0)
                    Container(
                      margin: const EdgeInsets.only(top: 2),
                      padding: const EdgeInsets.symmetric(
                        horizontal: 6,
                        vertical: 2,
                      ),
                      decoration: blockBox(
                        color: UiPalette.gold.withValues(alpha: 0.32),
                        borderRadius: vr(6),
                        border: Border.all(color: UiPalette.goldDeep),
                      ),
                      child: Text(
                        '+$newCount new',
                        style: Ui.dim(size: 9).copyWith(
                          color: UiPalette.accent,
                          fontWeight: FontWeight.w400,
                        ),
                      ),
                    ),
                ],
              ),
            ],
          );
          }),
          const SizedBox(height: 14),
          if (def != null)
            Expanded(
              child: def.kind == ItemKind.resourcePack
                  ? _redeemBlock(def)
                  : def.kind == ItemKind.heal || def.kind == ItemKind.revive
                  ? _targetsBlock(def)
                  : _whereUsedBlock(def),
            ),
        ],
      ),
    );
  }

  /// Who could take a heal or a revive: the monsters that need it, the most hurt
  /// first, each with its HP and its own "Use".
  Widget _targetsBlock(ItemDef def) {
    final targets = _targetsFor(def);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        UiHeading(title: targets.isEmpty ? 'Use' : 'Use · ${targets.length}'),
        const SizedBox(height: 10),
        Expanded(
          child: targets.isEmpty
              ? Align(
                  alignment: Alignment.topLeft,
                  child: Text(
                    def.kind == ItemKind.heal
                        ? 'Nobody is hurt right now.'
                        : 'Nobody is K.O. right now.',
                    style: Ui.dim(size: 12).copyWith(color: UiPalette.textSoft),
                  ),
                )
              : KitPagedGrid.rows(
                  runSpacing: 7,
                  itemCount: targets.length,
                  itemBuilder: (_, i) => _targetRow(def, targets[i]),
                ),
        ),
      ],
    );
  }

  Widget _targetRow(ItemDef def, CreatureInstance c) {
    final frac = c.maxHp <= 0 ? 0.0 : (c.hp / c.maxHp).clamp(0.0, 1.0);
    return Container(
      padding: const EdgeInsets.fromLTRB(8, 6, 8, 6),
      decoration: raisedTile(radius: 12),
      child: Row(
        children: [
          // The current monster tile (rarity frame, type backdrop), as the
          // battle's turn order and the pickers show it.
          CreatureHeadTile(face: CreatureFace.of(c), size: 40),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Expanded(
                      child: Text(
                        '${c.isKo ? '💀 ' : ''}${c.displayName}',
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: Ui.value(
                          size: 12.5,
                        ).copyWith(color: UiPalette.text),
                      ),
                    ),
                    Text(
                      '${c.hp}/${c.maxHp}',
                      style: Ui.dim(
                        size: 10.5,
                      ).copyWith(color: UiPalette.textSoft),
                    ),
                  ],
                ),
                const SizedBox(height: 4),
                RecessBar(
                  value: frac,
                  color: frac < 0.5 ? UiPalette.warn : UiPalette.gold,
                  height: 7,
                ),
              ],
            ),
          ),
          const SizedBox(width: 10),
          GoldButton(
            'Use',
            height: 30,
            fontSize: 12,
            padding: const EdgeInsets.symmetric(horizontal: 10),
            onTap: () => _use(def, c),
          ),
        ],
      ),
    );
  }

  /// Where an item that can't be spent from the bag actually gets used. Says it
  /// plainly instead of showing a dead button.
  Widget _whereUsedBlock(ItemDef def) => Align(
    alignment: Alignment.topLeft,
    child: Text(
      _whereUsed(def),
      style: Ui.label(size: 13).copyWith(color: UiPalette.accent, height: 1.4),
    ),
  );

  String _whereUsed(ItemDef def) => switch (def.kind) {
    ItemKind.buff => 'Used during a battle (Items menu)',
    ItemKind.catchBoost => 'Used on a hunt encounter',
    ItemKind.expeditionYield => 'Used when sending an expedition',
    ItemKind.breedSpeed => 'Used on a running breeding or hatching job',
    ItemKind.cureStatus ||
    ItemKind.cureDebuffs => 'Used during a battle (Items menu)',
    _ => '',
  };

  /// A package is spent HERE and on nothing in particular — no monster to pick,
  /// no fight to be in. So it gets a button, and the text says what it costs
  /// (user 2026-07-30): going over the ceiling pauses that resource's production
  /// until the stores drain back under, and that is worth knowing BEFORE the tap.
  Widget _redeemBlock(ItemDef def) {
    final id = def.resourceId ?? '';
    final cap = _ctrl.storageCaps[id];
    final held = _ctrl.resources?.asMap[id] ?? 0;
    final have = _ctrl.items[def.id] ?? 1;
    final qty = _openQty.clamp(1, have < 1 ? 1 : have);
    final gain = def.magnitude * qty;
    final after = held + gain;
    final steps = id == kStepsResourceId;
    final over = !steps && cap != null && after > cap;
    Widget step(String label, VoidCallback? onTap) => Pressable(
      onTap: onTap,
      child: Opacity(
        opacity: onTap == null ? 0.4 : 1,
        child: Container(
          width: 40,
          height: 36,
          alignment: Alignment.center,
          decoration: raisedTile(radius: 10),
          child: Text(
            label,
            style: Ui.title(size: 16).copyWith(color: UiPalette.text),
          ),
        ),
      ),
    );
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        // Compact (user 2026-12-06): the pack's own description is gone; one short
        // warning in the middle, then quantity and Open side by side.
        Expanded(
          child: Center(
            child: Text(
              steps
                  ? def.description
                  : 'This can take the store over its capacity — '
                        '${resourceName(id).toLowerCase()} '
                        'production then stops until it is back under.',
              textAlign: TextAlign.center,
              style: Ui.dim(size: 13).copyWith(
                color: over ? UiPalette.warn : UiPalette.textSoft,
                height: 1.4,
                fontWeight: over ? FontWeight.w400 : null,
              ),
            ),
          ),
        ),
        // How many to open at once (user 2026-12-06).
        Row(
          children: [
            if (have > 1) ...[
              step(
                '−',
                qty > 1 ? () => setState(() => _openQty = qty - 1) : null,
              ),
              SizedBox(
                width: 56,
                height: 36,
                child: _QtyField(
                  value: qty,
                  max: have,
                  onChanged: (v) => setState(() => _openQty = v),
                ),
              ),
              step(
                '+',
                qty < have ? () => setState(() => _openQty = qty + 1) : null,
              ),
              const SizedBox(width: 6),
              step(
                'Max',
                qty < have ? () => setState(() => _openQty = have) : null,
              ),
              const SizedBox(width: 10),
            ],
            Expanded(
              child: GoldButton(
                '${over ? 'Open anyway' : 'Open'}${qty > 1 ? ' ×$qty' : ''}',
                expand: true,
                height: 36,
                fontSize: 14,
                onTap: _using == def.id ? null : () => _redeem(def, qty),
              ),
            ),
          ],
        ),
      ],
    );
  }

  Future<void> _redeem(ItemDef def, int qty) async {
    setState(() => _using = def.id);
    final err = await _ctrl.redeemPack(def.id, count: qty);
    if (!mounted) return;
    setState(() {
      _using = null;
      _openQty = 1;
    });
    if (err != null) {
      Feel.deny();
      context.snack(err, error: true);
      return;
    }
    Feel.collect();
    context.snack(
      '${def.emoji} ${def.name}${qty > 1 ? ' ×$qty' : ''} unpacked.',
    );
  }
}

/// The gold "new" plate on an egg that has not been looked at yet.
class _NewTag extends StatelessWidget {
  const _NewTag();

  @override
  Widget build(BuildContext context) => IgnorePointer(
    child: Container(
      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
      decoration: blockBox(
        color: UiPalette.gold,
        borderRadius: vr(6),
        border: Border.all(color: UiPalette.goldDeep),
      ),
      child: Text('new', style: Ui.label(size: 9).copyWith(color: UiPalette.ink)),
    ),
  );
}

/// A number box for "how many to open": typing is clamped to 1..[max] and
/// reported live; the − / + / Max buttons beside it feed [value] back in.
class _QtyField extends StatefulWidget {
  final int value;
  final int max;
  final ValueChanged<int> onChanged;

  const _QtyField({
    required this.value,
    required this.max,
    required this.onChanged,
  });

  @override
  State<_QtyField> createState() => _QtyFieldState();
}

class _QtyFieldState extends State<_QtyField> {
  late final TextEditingController _c = TextEditingController(
    text: '${widget.value}',
  );
  final _focus = FocusNode();

  @override
  void initState() {
    super.initState();
    // Leaving the box with it empty or out of range snaps back to a valid number.
    _focus.addListener(() {
      if (!_focus.hasFocus) _c.text = '${widget.value}';
    });
  }

  @override
  void didUpdateWidget(_QtyField old) {
    super.didUpdateWidget(old);
    // The buttons changed the number: show it (unless the typed text already
    // means the same thing, so the cursor is not yanked while typing).
    if (int.tryParse(_c.text) != widget.value && !_focus.hasFocus) {
      _c.text = '${widget.value}';
    } else if (_focus.hasFocus && int.tryParse(_c.text) != widget.value) {
      _c.text = '${widget.value}';
      _c.selection = TextSelection.collapsed(offset: _c.text.length);
    }
  }

  @override
  void dispose() {
    _c.dispose();
    _focus.dispose();
    super.dispose();
  }

  @override
  // The kit's field (UI pass 2026-12-24), as a number well.
  Widget build(BuildContext context) => KitField(
    controller: _c,
    focusNode: _focus,
    center: true,
    numeric: true,
    fontSize: 16,
    padX: 6,
    keyboardType: TextInputType.number,
    inputFormatters: [FilteringTextInputFormatter.digitsOnly],
    onChanged: (t) {
      final n = int.tryParse(t);
      if (n == null) return;
      widget.onChanged(n.clamp(1, widget.max));
    },
  );
}
