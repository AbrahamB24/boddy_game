import '../../core/theme/voxel_kit.dart' show VoxelBar, blockBox;
import '../../core/theme/kit_buttons.dart';
import 'dart:async';
import '../guild/guild_help.dart';
import 'dart:math' as math;

import 'package:flutter/material.dart' hide Text;

import '../../core/theme/ui_kit.dart';
import '../../core/theme/ui_theme.dart';
import '../../core/ui/feel.dart';
import '../../core/ui/pressable.dart';
import '../../core/ui/snack.dart';
import '../settlement/data/item_definitions.dart';
import '../settlement/settlement_controller.dart';
import '../common/widgets/filter_pills.dart';
import '../common/widgets/recess_bar.dart';
import '../social/social_actions.dart' show confirmDialog;
import 'breeding_screen.dart';
import 'creature_detail_screen.dart';
import 'egg_detail_screen.dart';
import 'egg_picker_screen.dart';
import 'models/breeding_job.dart';
import 'models/creature_enums.dart';
import 'models/species_balance.dart';
import 'models/species_def.dart';
import 'services/breeding_controller.dart';
import 'services/creature_power.dart';
import 'services/creatures_controller.dart';
import 'widgets/egg_card.dart';
import 'widgets/element_rail.dart';
import 'widgets/gene_bar_toggle.dart';
import 'widgets/hatch_reveal.dart';
import '../../core/theme/voxel_icons.dart';
import '../../core/theme/voxel_kit.dart' show vr;
import '../../core/ui/game_text.dart';
import '../onboarding/context_hint.dart';

/// The two halves of the page (user 2026-09-20: "hatchery und breeding sollten
/// zusammen sein wie worker und population"): making an egg, and incubating it.
enum NurseryTab { breeding, hatchery }

/// BREEDING & HATCHERY — one page with two tabs, the way Work and Housing are.
///
/// Both buildings open it: the Breeding Farm on its Breeding tab, the Hatchery on
/// its own, and an egg from the Bag (with [selectedEggId]) lands on the Hatchery
/// tab with that egg's tile highlighted.
///
///  • **Breeding** — the matings running, and the new pair (two parents, the gene
///    comparison, the button). See [BreedingPane].
///  • **Hatchery** ("Variante 2, Slot-Karten") — the incubators on top as big
///    cards (the egg, a bar, the time left; a gold Hatch when it is ready), free
///    ones dashed; under them every egg in the bag as a tile with an Incubate
///    button, and a tap on the tile shows its genes.
///
/// The tabs sit in the title card (they are small), so the body keeps its height.
class HatcheryScreen extends StatefulWidget {
  /// The egg to arrive PRE-SELECTED on, from the Bag's "➜ Incubate" (user
  /// 2026-07-27): its tile is highlighted so the Incubate button is one tap away.
  final String? selectedEggId;

  /// Which half opens first.
  final NurseryTab startOn;

  const HatcheryScreen({
    super.key,
    this.selectedEggId,
    this.startOn = NurseryTab.hatchery,
  });

  @override
  State<HatcheryScreen> createState() => _HatcheryScreenState();
}

/// What the bag list is narrowed to (user 2026-12-06: search and filter in the
/// header). Lives on the screen, not the pane, because its controls sit in the
/// header while the list they narrow is in the pane.
class EggFilter extends ChangeNotifier {
  final TextEditingController search = TextEditingController();
  final Set<CreatureElement> elements = {};
  CreatureRarity? rarity;

  bool get active =>
      search.text.trim().isNotEmpty || elements.isNotEmpty || rarity != null;

  void setQuery(String _) => notifyListeners();

  void toggleElement(CreatureElement e) {
    if (!elements.remove(e)) elements.add(e);
    notifyListeners();
  }

  void setRarity(CreatureRarity? r) {
    rarity = r;
    notifyListeners();
  }

  bool matches(BreedingJob job) {
    final species = kSpeciesDefs[job.speciesId];
    final q = search.text.trim().toLowerCase();
    if (q.isNotEmpty) {
      final name = (species?.name ?? job.speciesId).toLowerCase();
      if (!name.contains(q)) return false;
    }
    if (elements.isNotEmpty && !elements.contains(species?.element)) {
      return false;
    }
    if (rarity != null && species?.rarity != rarity) return false;
    return true;
  }

  @override
  void dispose() {
    search.dispose();
    super.dispose();
  }
}

class _HatcheryScreenState extends State<HatcheryScreen> {
  final EggFilter _filter = EggFilter();

  @override
  void dispose() {
    _filter.dispose();
    super.dispose();
  }

  /// Search and the rarity filter — the same pills the other pages wear. The
  /// types are the rail down the left edge of the page, as everywhere else.
  Widget _headerTools() => ListenableBuilder(
    listenable: _filter,
    builder: (context, _) {
      final pal = PillPalette.cream;
      return Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          SearchPill(
            controller: _filter.search,
            onChanged: _filter.setQuery,
            palette: pal,
            hint: 'Search eggs by name',
          ),
          const SizedBox(width: 8),
          MenuPill<String>(
            icon: _filter.rarity == null
                ? Icons.filter_alt_outlined
                : Icons.filter_alt,
            label: _filter.rarity == null
                ? 'All rarities'
                : _filter.rarity!.label,
            engaged: _filter.rarity != null,
            value: _filter.rarity?.name ?? '',
            entries: [
              const MapEntry('', 'All rarities'),
              for (final r in CreatureRarity.values) MapEntry(r.name, r.label),
            ],
            onSelected: (v) => _filter.setRarity(
              v.isEmpty ? null : CreatureRarity.values.byName(v),
            ),
            palette: pal,
          ),
        ],
      );
    },
  );

  @override
  Widget build(BuildContext context) {
    // Breeding Farm and Hatchery are two separate screens (user 2026-12-05):
    // each building opens its own half, there is no switch between them.
    final breeding = widget.startOn == NurseryTab.breeding;
    return MenuScaffold(
      title: breeding ? 'Breeding' : 'Hatchery',
      trailing: breeding ? null : _headerTools(),
      child: breeding
          ? const BreedingPane()
          : HatcheryPane(selectedEggId: widget.selectedEggId, filter: _filter),
    );
  }
}

/// The Hatchery half (see [HatcheryScreen]).
class HatcheryPane extends StatefulWidget {
  final String? selectedEggId;

  /// Narrows the bag list; owned by the screen, whose header holds the controls.
  final EggFilter? filter;

  const HatcheryPane({super.key, this.selectedEggId, this.filter});

  @override
  State<HatcheryPane> createState() => _HatcheryPaneState();
}

class _HatcheryPaneState extends State<HatcheryPane> {
  final _breeding = BreedingController();
  final _creatures = CreaturesController();
  Timer? _ticker;
  bool _busy = false;

  /// The egg whose tile is lit — from the Bag's tap, or the one just looked at.
  String? _selectedEggId;

  /// The gene panel's two switches, as on the Breeding tab: 0 = now, 1 =
  /// level 1, 2 = the maximum (an egg's "now" IS level 1) …
  int _refIndex = 1;

  /// … and whether the bars draw the growth gene instead of the value.
  bool _barsShowGrowth = false;

  @override
  void initState() {
    super.initState();
    _selectedEggId = widget.selectedEggId;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      ContextHints.showOnce(
        context,
        id: 'hatchery',
        title: 'Breeding & eggs',
        body:
            'Pair two monsters to breed an egg. Eggs hatch over time, and '
            'the little one inherits traits from both parents.',
      );
    });
    _creatures.load();
    _breeding.load();
    // Live countdowns, and it promotes any finished mating to a collectable egg —
    // the same tick the breeding half runs.
    _ticker = Timer.periodic(const Duration(seconds: 1), (_) {
      if (!mounted || _breeding.jobs.isEmpty) return;
      _breeding.refreshEggs();
      setState(() {});
    });
  }

  @override
  void dispose() {
    _ticker?.cancel();
    super.dispose();
  }

  static String _fmt(Duration d) {
    final h = d.inHours;
    final m = d.inMinutes % 60;
    final s = d.inSeconds % 60;
    return h > 0 ? '${h}h ${m}m' : '${m}m ${s}s';
  }

  /// What an incubation will ACTUALLY take: the rarity base already cut by the
  /// hatchers posted here — the breeding half quotes its mating the same way.
  double _hatchHours(SpeciesDef s) => breedingHours(
    kSpeciesBalance.of(s.rarity).hatchHours,
    SettlementController().hatchingPower(kHatcheryBuildingId),
  );

  /// Every egg whose incubation is done.
  List<BreedingJob> get _hatchable => [
    for (final j in _breeding.hatchingJobs)
      if (j.isHatchable) j,
  ];

  /// breedSpeed items currently in the bag (id → count).
  List<MapEntry<String, int>> _heldSpeedItems() => [
    for (final e in SettlementController().items.entries)
      if (kItemDefs[e.key]?.kind == ItemKind.breedSpeed) e,
  ];

  // ── Actions ───────────────────────────────────────────────────────────

  Future<void> _place(BreedingJob job) async {
    setState(() => _busy = true);
    final error = await _breeding.placeInHatchery(job);
    if (!mounted) return;
    setState(() {
      _busy = false;
      if (error == null && _selectedEggId == job.id) _selectedEggId = null;
    });
    context.snack(error ?? 'Egg placed in the Hatchery.', error: error != null);
  }

  /// Hatches everything that is ready, in one go.
  ///
  /// Deliberately does NOT open each newborn's screen — that is the single-egg
  /// gesture, where you asked about that egg. Here the point is to clear the
  /// nest, so it reports how many arrived and leaves you where you were.
  Future<void> _hatchAll() async {
    final ready = _hatchable;
    if (ready.isEmpty) return;
    setState(() => _busy = true);
    final names = <String>[];
    var blocked = false;
    for (final job in ready) {
      // Checked per egg, not once: each hatchling takes a slot, so the nest can
      // fill up halfway through.
      // A full settlement no longer blocks hatching: the hatchling goes into the box.
      final baby = await _breeding.hatch(job);
      if (baby != null) names.add(baby.displayName);
    }
    if (!mounted) return;
    setState(() => _busy = false);
    if (names.isEmpty) {
      Feel.deny();
      context.snack(
        blocked
            ? 'Settlement full — build more housing before hatching.'
            : 'Hatching failed.',
      );
      return;
    }
    Feel.duckMusic(const Duration(milliseconds: 3200));
    Feel.sfx(Sfx.hatch, haptic: FeelHaptic.medium);
    Feel.sfxLater(Sfx.crySmall, const Duration(milliseconds: 1000));
    context.snack(
      blocked
          ? '🥚 ${names.length} hatched — then the settlement ran out of room.'
          : '🥚 ${names.length} hatched: ${names.join(', ')}',
    );
  }

  Future<void> _hatch(BreedingJob job) async {
    // A full settlement no longer blocks hatching (2026-12-24): into the box it goes.
    setState(() => _busy = true);
    final baby = await _breeding.hatch(job);
    if (!mounted) return;
    setState(() => _busy = false);
    if (baby == null) {
      Feel.deny();
      context.snack('Hatching failed.');
      return;
    }
    Feel.duckMusic(const Duration(milliseconds: 3200));
    Feel.sfx(Sfx.hatch, haptic: FeelHaptic.medium);
    Feel.sfxLater(Sfx.crySmall, const Duration(milliseconds: 1000));
    // The reveal IS the announcement (user 2026-12-01, mock-up H11): shell
    // burst, the monster alone, then its trading card slides in behind it.
    await showHatchReveal(context, job: job, baby: baby);
    if (!mounted) return;
    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => CreatureDetailScreen(creatureId: baby.id),
      ),
    );
  }

  Future<void> _useAccelerator(BreedingJob job) async {
    final held = _heldSpeedItems();
    if (held.isEmpty) return;
    setState(() => _busy = true);
    final err = await _breeding.useSpeedItem(job, held.first.key);
    if (!mounted) return;
    setState(() => _busy = false);
    if (err != null) context.snack(err);
  }

  /// Frees the incubator and returns the egg to the bag. The incubation's
  /// progress is gone — say so, or it looks like a free pause.
  Future<void> _returnToBag(BreedingJob job) async {
    final ok = await confirmDialog(
      context,
      title: 'Take the egg out?',
      body: 'It goes back to your bag — its incubation starts over next time.',
      confirmLabel: 'Take it out',
      cancelLabel: 'Keep it in',
    );
    if (!ok || !mounted) return;
    setState(() => _busy = true);
    final err = await _breeding.returnToBag(job);
    if (!mounted) return;
    setState(() => _busy = false);
    context.snack(
      err ?? 'Egg back in your bag — its incubation starts over next time.',
      error: err != null,
    );
  }

  /// The free incubator: pick an egg from the bag AS A SCREEN (search, sort by
  /// gene value, filter by species) and put it straight in.
  Future<void> _pickEgg() async {
    final picked = await pushMenu<String>(
      context,
      EggPickerScreen(selectedEggId: _selectedEggId),
    );
    if (picked == null || !mounted) return;
    for (final j in _breeding.eggs) {
      if (j.id == picked) {
        await _place(j);
        return;
      }
    }
  }

  /// A tap on a tile: the egg in full — parents, when it was laid, all its
  /// genes — with the Incubate button at the end of it.
  Future<void> _openEgg(BreedingJob job) async {
    setState(() => _selectedEggId = job.id);
    final go = await pushMenu<String>(
      context,
      EggDetailScreen(eggId: job.id, returnChoice: true),
    );
    if (go == null || !mounted) return;
    for (final j in _breeding.eggs) {
      if (j.id == go) {
        await _place(j);
        return;
      }
    }
  }

  // ── The page ──────────────────────────────────────────────────────────
  //
  // "BEUTEL-LISTE + EI-DETAIL" (user 2026-11-03, concept 3 of 10 — the old
  // slot cards and egg tiles were 10–11 px text). Three parts, no scrolling
  // except a long bag list:
  //   · the incubators as one slim strip on top (egg, time, bar, Hatch);
  //   · the eggs in the bag as a list on the left, best genes first;
  //   · the chosen egg on the right — its facts, all 14 genes, Incubate.
  // The title and the Breeding | Hatchery switch above it are the
  // HatcheryScreen's, the same frame the breeding half sits in.

  /// The bag, best genes first — the order you want to incubate in.
  List<BreedingJob> get _bagSorted {
    final f = widget.filter;
    final eggs = [
      for (final j in _breeding.eggs)
        if (f == null || f.matches(j)) j,
    ];
    eggs.sort(
      (a, b) => genePower(b.childBase).compareTo(genePower(a.childBase)),
    );
    return eggs;
  }

  /// The egg the right-hand panel shows: the one picked, else the best.
  BreedingJob? _selected(List<BreedingJob> eggs) {
    for (final j in eggs) {
      if (j.id == _selectedEggId) return j;
    }
    return eggs.isEmpty ? null : eggs.first;
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: Listenable.merge([_breeding, _creatures, ?widget.filter]),
    builder: (context, _) {
      final eggs = _bagSorted;
      final chosen = _selected(eggs);
      return Padding(
        padding: const EdgeInsets.only(bottom: 10),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Expanded(
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  // The type filter down the left edge, as on every list page.
                  if (widget.filter != null) ...[
                    // Its own width: one column, or two on a low phone.
                    ElementRail(
                      selected: widget.filter!.elements,
                      onToggle: widget.filter!.toggleElement,
                    ),
                    const SizedBox(width: 10),
                  ],
                  // A share of the width on a narrow phone (UI pass 2026-12-24).
                  SizedBox(
                    width: (MediaQuery.sizeOf(context).width * 0.45).clamp(
                      220.0,
                      320.0,
                    ),
                    child: _bagList(eggs, chosen),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: chosen == null
                        ? zoneBox(
                            padding: const EdgeInsets.all(12),
                            child: Center(
                              child: Text(
                                'Mate a pair on the Breeding tab — the egg '
                                'they lay lands here.',
                                textAlign: TextAlign.center,
                                style: Ui.dim(
                                  size: 15,
                                ).copyWith(color: UiPalette.textSoft),
                              ),
                            ),
                          )
                        : _eggPanel(chosen),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 8),
            // The incubators stand at the foot of the screen (user 2026-12-06).
            SizedBox(height: 74, child: _incubatorStrip(chosen)),
          ],
        ),
      );
    },
  );

  // ── The incubator strip ───────────────────────────────────────────────

  static const double _kChipWidth = 300;
  static const double _kFreeWidth = 190;

  Widget _incubatorStrip(BreedingJob? chosen) {
    // Ready eggs first, then the one that finishes soonest.
    final hatching = [..._breeding.hatchingJobs]
      ..sort((a, b) {
        if (a.isReady != b.isReady) return a.isReady ? -1 : 1;
        return a.remaining.compareTo(b.remaining);
      });
    final noHatchery = _breeding.hatcherySlots <= 0;
    final free = _breeding.freeHatcherySlots;
    final ready = _hatchable;
    final cells = <Widget>[
      for (final job in hatching)
        SizedBox(width: _kChipWidth, child: _incubatorChip(job)),
      if (noHatchery)
        SizedBox(
          width: _kFreeWidth,
          child: _freeChip('No incubator — build a Hatchery', null),
        )
      else
        for (var i = 0; i < free; i++)
          SizedBox(
            width: _kFreeWidth,
            child: _freeChip(
              chosen == null ? 'Free incubator' : 'Free · incubate the egg',
              _busy
                  ? null
                  : chosen == null
                  ? (_breeding.eggs.isEmpty ? null : _pickEgg)
                  : () => _place(chosen),
            ),
          ),
    ];
    return Row(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        // Cards are only as wide as they need to be, so several incubators
        // stand side by side (user 2026-12-06); more than fit scroll sideways.
        Expanded(
          child: SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                for (var i = 0; i < cells.length; i++) ...[
                  if (i > 0) const SizedBox(width: 8),
                  cells[i],
                ],
              ],
            ),
          ),
        ),
        // HATCH THEM ALL (user 2026-07-30) — only with more than one ready, so
        // it never doubles up with a chip's own Hatch.
        if (ready.length > 1) ...[
          const SizedBox(width: 8),
          SizedBox(
            width: 130,
            child: _goldButton(
              'Hatch all ${ready.length}',
              _busy ? null : _hatchAll,
              size: 15,
            ),
          ),
        ],
      ],
    );
  }

  /// One running incubation: the egg, its name and time, a bar in its
  /// element's colour — and Hatch when it is done.
  Widget _incubatorChip(BreedingJob job) {
    final species = kSpeciesDefs[job.speciesId];
    final ready = job.isReady;
    final totalMs = species == null ? 0.0 : _hatchHours(species) * 3600000;
    // Estimated against the CURRENT incubation time: `startedAt` is when the
    // mating began, and an accelerator item moves `readyAt` under it — exact
    // about what is left, approximate about what came before.
    final frac = ready || totalMs <= 0
        ? 1.0
        : (1 - job.remaining.inMilliseconds / totalMs).clamp(0.0, 1.0);
    final barColor = species?.element.color ?? UiPalette.accent;
    final actions = <Widget>[
      if (ready)
        // A full settlement says so on the button (it used to be a bare
        // buzz plus a silenced snack).
        SizedBox(
          width: 74,
          height: 32,
          child: _goldButton(
            'Hatch',
            _busy ? null : () => _hatch(job),
            size: 14,
          ),
        )
      else ...[
        GuildHelpButton(
          compact: true,
          kind: GuildHelpKind.breed,
          target: job.id,
          label: species?.name ?? job.speciesId,
          endsAt: job.readyAt,
        ),
        if (_heldSpeedItems().isNotEmpty)
          _iconAction(
            Icons.bolt,
            'Speed up (item)',
            _busy ? null : () => _useAccelerator(job),
          ),
        // NOT a delete — it puts the egg back in the bag. The same bare X as
        // the Breeding page's cancel.
        CancelGlyph(
          label: 'Back to the bag',
          onTap: _busy ? null : () => _returnToBag(job),
        ),
      ],
    ];
    return Container(
      padding: const EdgeInsets.fromLTRB(6, 5, 8, 5),
      decoration: ready
          ? raisedTile(radius: 12, edge: UiPalette.better, lines: 2)
          : raisedTile(radius: 12),
      child: Row(
        children: [
          SizedBox(width: 30, height: 40, child: EggGlyph(job: job)),
          const SizedBox(width: 8),
          Expanded(
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Row(
                  children: [
                    Expanded(
                      child: Text(
                        species?.name ?? job.speciesId,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: Ui.label(
                          size: 15,
                        ).copyWith(color: UiPalette.text),
                      ),
                    ),
                    Text(
                      ready ? 'Ready' : _fmt(job.remaining),
                      style: Ui.value(size: 15).copyWith(
                        color: ready ? UiPalette.better : UiPalette.textSoft,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 4),
                Row(
                  children: [
                    Expanded(
                      child: VoxelBar(
                        value: frac,
                        height: 10,
                        block: 8,
                        color: barColor,
                      ),
                    ),
                    const SizedBox(width: 6),
                    ...actions,
                  ],
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  /// A free incubator (or none at all): a dashed seat.
  Widget _freeChip(String label, VoidCallback? onTap) => Pressable(
    behavior: HitTestBehavior.opaque,
    onTap: onTap,
    child: CustomPaint(
      painter: _DashedRRect(
        color: UiPalette.accent.withValues(alpha: onTap == null ? 0.3 : 0.6),
      ),
      child: Center(
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 8),
          child: Text(
            label,
            textAlign: TextAlign.center,
            maxLines: 2,
            style: Ui.label(size: 14).copyWith(
              color: onTap == null ? UiPalette.textFaint : UiPalette.accent,
            ),
          ),
        ),
      ),
    ),
  );

  /// A small round action inside a chip. [Semantics], not [Tooltip]: these
  /// come and go every second with the countdown, and a Tooltip created or
  /// disposed while the mouse tracker walks its listeners trips an assertion
  /// on desktop.
  Widget _iconAction(IconData icon, String label, VoidCallback? onTap) =>
      Semantics(
        label: label,
        button: true,
        child: Pressable(
          behavior: HitTestBehavior.opaque,
          onTap: onTap,
          child: Container(
            width: 32,
            height: 32,
            margin: const EdgeInsets.only(left: 4),
            decoration: blockBox(
              color: UiPalette.tanShadow.withValues(alpha: 0.35),
              borderRadius: vr(9),
            ),
            child: PixelIcon(icon, size: 16, color: UiPalette.text),
          ),
        ),
      );

  /// The kit's gold button face with a label (and an optional sub-line).
  Widget _goldButton(
    String label,
    VoidCallback? onTap, {
    double size = 17,
    String? sub,
  }) => GoldButton(
    label,
    onTap: onTap,
    fontSize: size,
    sub: sub,
    height: double.infinity,
    expand: true,
    padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
  );

  // ── The bag ───────────────────────────────────────────────────────────

  Widget _bagList(List<BreedingJob> eggs, BreedingJob? chosen) => zoneBox(
    padding: const EdgeInsets.fromLTRB(8, 6, 8, 6),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SizedBox(
          height: 28,
          child: Row(
            children: [
              const SizedBox(width: 4),
              Expanded(
                child: Text(
                  'In the bag · ${eggs.length}',
                  style: Ui.label(size: 16).copyWith(color: UiPalette.accent),
                ),
              ),
              Text(
                'best $kPowerIcon first',
                style: Ui.dim(size: 13).copyWith(color: UiPalette.textSoft),
              ),
              const SizedBox(width: 4),
            ],
          ),
        ),
        Expanded(
          child: eggs.isEmpty
              ? Center(
                  child: Text(
                    widget.filter?.active ?? false
                        ? 'No egg matches.'
                        : 'No eggs in the bag.',
                    style: Ui.dim(size: 15).copyWith(color: UiPalette.textSoft),
                  ),
                )
              : ListView(
                  padding: EdgeInsets.zero,
                  children: [
                    for (final job in eggs) _bagRow(job, job.id == chosen?.id),
                  ],
                ),
        ),
      ],
    ),
  );

  Widget _bagRow(BreedingJob job, bool selected) {
    final species = kSpeciesDefs[job.speciesId];
    return Pressable(
      behavior: HitTestBehavior.opaque,
      onTap: () => setState(() => _selectedEggId = job.id),
      child: Container(
        height: 36,
        margin: const EdgeInsets.only(bottom: 3),
        padding: const EdgeInsets.symmetric(horizontal: 6),
        decoration: selected
            ? raisedTile(radius: 9)
            : const BoxDecoration(color: Colors.transparent),
        child: Row(
          children: [
            SizedBox(width: 22, height: 29, child: EggGlyph(job: job)),
            const SizedBox(width: 10),
            Expanded(
              child: Text(
                species?.name ?? job.speciesId,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: Ui.label(size: 15).copyWith(color: UiPalette.text),
              ),
            ),
            SizedBox(
              width: 58,
              child: Text(
                job.hasChildGenes
                    ? '$kPowerIcon ${genePower(job.childBase)}'
                    : '$kPowerIcon ?',
                style: Ui.value(size: 15).copyWith(color: UiPalette.text),
              ),
            ),
            SizedBox(
              width: 40,
              child: Text(
                species == null ? '' : '${_hatchHours(species).round()}h',
                textAlign: TextAlign.right,
                style: Ui.dim(size: 14).copyWith(color: UiPalette.textSoft),
              ),
            ),
          ],
        ),
      ),
    );
  }

  // ── The chosen egg ────────────────────────────────────────────────────

  Widget _eggPanel(BreedingJob job) {
    final species = kSpeciesDefs[job.speciesId];
    final free = _breeding.freeHatcherySlots;
    final noHatchery = _breeding.hatcherySlots <= 0;
    final canPlace = free > 0 && !noHatchery && !_busy;
    final dad = _creatures.byId(job.parentAId);
    final mum = _creatures.byId(job.parentBId);
    return Container(
      padding: const EdgeInsets.fromLTRB(10, 8, 12, 8),
      decoration: raisedTile(radius: 14),
      // The egg column gives way on a small phone (UI pass 2026-12-24: 150
      // fixed ran 7 px past a 568 px screen's panel); its facts already
      // scale down inside it.
      child: LayoutBuilder(
        builder: (context, box) {
          final eggW = (box.maxWidth * 0.45).clamp(110.0, 150.0);
          // Too narrow for the "genes unknown" note (568 px: it broke into one
          // word per line) — the "?" power under the egg already says it.
          final showGenes =
              job.hasChildGenes || box.maxWidth - eggW - 14 >= 100;
          return Row(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              SizedBox(
                width: eggW,
                child: Column(
                  children: [
                    // The facts take what is left above the button and shrink
                    // rather than push it out (2026-11-03: the parents' line, with
                    // ♂/♀ drawn as tall emoji, wrapped and overflowed it by 6 px).
                    Expanded(
                      child: FittedBox(
                        fit: BoxFit.scaleDown,
                        alignment: Alignment.topCenter,
                        child: SizedBox(
                          width: 150,
                          child: Column(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              Pressable(
                                onTap: () => _openEgg(job),
                                child: SizedBox(
                                  width: 62,
                                  height: 80,
                                  child: EggGlyph(job: job),
                                ),
                              ),
                              const SizedBox(height: 4),
                              Text(
                                species?.name ?? job.speciesId,
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: Ui.title(
                                  size: 18,
                                ).copyWith(color: UiPalette.text),
                              ),
                              Text(
                                [
                                  job.hasChildGenes
                                      ? '$kPowerIcon ${genePower(job.childBase)}'
                                      : '$kPowerIcon ?',
                                  if (species != null) species.rarity.label,
                                ].join(' · '),
                                style: Ui.value(
                                  size: 14,
                                ).copyWith(color: UiPalette.textSoft),
                              ),
                              const SizedBox(height: 2),
                              Text(
                                '${dad?.displayName ?? '?'} ♂ × ${mum?.displayName ?? '?'} ♀',
                                maxLines: 1,
                                textAlign: TextAlign.center,
                                overflow: TextOverflow.ellipsis,
                                style: Ui.dim(
                                  size: 12,
                                ).copyWith(color: UiPalette.textFaint),
                              ),
                            ],
                          ),
                        ),
                      ),
                    ),
                    const SizedBox(height: 6),
                    SizedBox(
                      height: 44,
                      width: double.infinity,
                      // A greyed button that repeats its own label says it is
                      // off but not WHY — name what is missing instead.
                      child: _goldButton(
                        noHatchery
                            ? 'No Hatchery'
                            : free <= 0
                            ? 'All full'
                            : 'Incubate',
                        canPlace ? () => _place(job) : null,
                        sub: species == null
                            ? null
                            : '⏱ ${_hoursLabel(_hatchHours(species))}',
                      ),
                    ),
                  ],
                ),
              ),
              if (showGenes) ...[
                const SizedBox(width: 14),
                Expanded(child: _geneGrid(job)),
              ],
            ],
          );
        },
      ),
    );
  }

  static String _hoursLabel(double hours) {
    final totalMin = (hours * 60).round();
    final h = totalMin ~/ 60, m = totalMin % 60;
    if (h == 0) return '$m min';
    if (m == 0) return '$h h';
    return '$h h $m min';
  }

  /// All 14 genes of the child inside, two columns of seven: the level-1
  /// value and the growth per level.
  Widget _geneGrid(BreedingJob job) {
    if (!job.hasChildGenes) {
      return Center(
        child: Text(
          'Its genes are only known once it hatches.',
          textAlign: TextAlign.center,
          style: Ui.dim(size: 14).copyWith(color: UiPalette.textSoft),
        ),
      );
    }
    const stats = CreatureStat.values;
    final half = (stats.length / 2).ceil();
    // THE BREEDING TAB'S TWO SWITCHES (user 2026-11-03): which level the
    // values are worked out at, and which gene the bars draw. An egg has not
    // hatched, so "Now" is level 1.
    final level = _refIndex == 2 ? kCreatureMaxLevel : 1;
    int valueOf(CreatureStat s) => math.max(
      1,
      ((job.childBase[s] ?? 10) + (job.childSlope[s] ?? 1) * (level - 1))
          .round(),
    );
    double barOf(CreatureStat s) =>
        _barsShowGrowth ? (job.childSlope[s] ?? 0) : valueOf(s).toDouble();
    // BARS (user 2026-11-03: "kannst du hier nicht auch die Balken nehmen?").
    // ONE scale for all 14 — this egg's biggest — so a bar reads against
    // every other row, not just its own.
    final maxGene = stats.fold<double>(0.001, (m, s) => math.max(m, barOf(s)));
    Widget cell(CreatureStat s) => Container(
      decoration: BoxDecoration(
        border: Border(
          bottom: BorderSide(color: UiPalette.tan.withValues(alpha: 0.4)),
        ),
      ),
      // The bar runs UNDER the name and the numbers, over the cell's whole
      // width — beside them it got barely 10 px of a ~195 px column.
      // The text row TAKES what the bar leaves, so a cell never overflows
      // however the panel's height splits seven ways.
      child: Column(
        children: [
          Expanded(
            child: Row(
              children: [
                Expanded(
                  child: Text(
                    s.label,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: Ui.dim(
                      size: 14,
                    ).copyWith(color: UiPalette.textSoft, height: 1),
                  ),
                ),
                Text(
                  '${valueOf(s)}',
                  style: Ui.value(
                    size: 17,
                  ).copyWith(color: UiPalette.text, height: 1),
                ),
                SizedBox(
                  width: 40,
                  child: Text(
                    '+${(job.childSlope[s] ?? 0).toStringAsFixed(1)}',
                    textAlign: TextAlign.right,
                    style: Ui.dim(
                      size: 13,
                    ).copyWith(color: UiPalette.textFaint, height: 1),
                  ),
                ),
              ],
            ),
          ),
          RecessBar(
            value: (barOf(s) / maxGene).clamp(0.0, 1.0),
            // The bars wear the TYPE colour of the monster inside (user
            // 2026-12-06), the way the egg details panel already does.
            color:
                kSpeciesDefs[job.speciesId]?.element.color ?? UiPalette.accent,
            height: 6,
            onDark: false,
          ),
          const SizedBox(height: 3),
        ],
      ),
    );
    Widget column(Iterable<CreatureStat> list) =>
        Column(children: [for (final s in list) Expanded(child: cell(s))]);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          mainAxisAlignment: MainAxisAlignment.end,
          children: [
            LevelRefToggle(
              index: _refIndex,
              onChanged: (i) => setState(() => _refIndex = i),
              ink: UiPalette.text,
              inkFaint: UiPalette.textFaint,
              accent: UiPalette.accent,
            ),
            const SizedBox(width: 8),
            GeneBarToggle(
              showGrowth: _barsShowGrowth,
              onChanged: (v) => setState(() => _barsShowGrowth = v),
              ink: UiPalette.text,
              inkFaint: UiPalette.textFaint,
              accent: UiPalette.accent,
            ),
          ],
        ),
        const SizedBox(height: 4),
        Expanded(
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Expanded(child: column(stats.take(half))),
              const SizedBox(width: 18),
              Expanded(
                child: Column(
                  children: [
                    for (final s in stats.skip(half)) Expanded(child: cell(s)),
                    // Keeps both columns' rows level when the count is odd.
                    for (var i = stats.length - half; i < half; i++)
                      const Expanded(child: SizedBox()),
                  ],
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }
}

/// A dashed rounded outline — the free incubator's seat.
class _DashedRRect extends CustomPainter {
  final Color color;

  const _DashedRRect({required this.color});

  @override
  void paint(Canvas canvas, Size size) {
    if (!size.isFinite || size.isEmpty) return;
    final paint = Paint()
      ..color = color
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2;
    final path = Path()
      ..addRRect(
        RRect.fromRectAndRadius(
          (Offset.zero & size).deflate(1),
          const Radius.circular(3),
        ),
      );
    for (final metric in path.computeMetrics()) {
      var d = 0.0;
      while (d < metric.length) {
        canvas.drawPath(metric.extractPath(d, d + 7), paint);
        d += 12;
      }
    }
  }

  @override
  bool shouldRepaint(_DashedRRect old) => old.color != color;
}
