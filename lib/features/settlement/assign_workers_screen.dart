import 'package:flutter/material.dart' hide Text;

import '../../core/theme/ui_kit.dart';
import '../../core/theme/ui_theme.dart';
import '../../core/ui/feel.dart';
import '../../core/ui/snack.dart';
import '../../core/ui/pressable.dart';
import '../../core/ui/scroll_cue.dart';
import '../common/widgets/filter_pills.dart';
import '../creatures/models/creature_enums.dart';
import '../creatures/models/creature_instance.dart';
import '../creatures/services/creatures_controller.dart';
import '../creatures/widgets/creature_card.dart';
import '../creatures/widgets/creature_family.dart'
    show CreatureAvatar, CreatureCrewCard, CreatureFace;
import '../creatures/widgets/picker_detail_panel.dart';
import '../creatures/widgets/picker_stage.dart';
import '../onboarding/intro_flow.dart';
import '../onboarding/intro_spotlight.dart';
import 'data/building_definitions.dart';
import 'data/resource_icons.dart';
import 'data/workshop_role_effects.dart';
import 'models/placed_building.dart';
import 'settlement_controller.dart';
import '../../core/theme/voxel_kit.dart' show vr, blockBox;
import '../../core/theme/voxel_icons.dart';
import '../../core/ui/game_text.dart';

/// Posting monsters to a work post — "Sitze + Liste" (user 2026-09-22, picked from
/// ten; it replaces the bottom sheet `AssignWorkersSheet`).
///
/// Two cards. On top the SEATS this post has, big, each with what that monster
/// makes here per hour, and the post's total beside them. Below, everyone else as
/// slim rows: a stat bar (the stat THIS post reads), a status pill (free / works
/// somewhere / away / unfit) and what the monster would make here — sorted, searched
/// and filtered by the shared pills. A tap on a row hires; a tap on a filled seat
/// makes the next row tap REPLACE that monster; its ✕ vacates the seat.
///
/// The per-hour figures are the economy's own formula ([WorkshopRole.contribution],
/// times today's energy), the same one the building dialog's Total prints — so a
/// seat's "+10.4/h" is what it banks.
Future<void> showAssignWorkers(
  BuildContext context, {
  required SettlementController ctrl,
  required PlacedBuilding building,
  required WorkshopRole role,
  String? swapId,
}) => pushMenu(
  context,
  AssignWorkersScreen(
    ctrl: ctrl,
    building: building,
    role: role,
    swapTargetId: swapId,
  ),
);

class AssignWorkersScreen extends StatefulWidget {
  final SettlementController ctrl;
  final PlacedBuilding building;
  final WorkshopRole role;

  /// Opens with the next pick already REPLACING this monster — set by a tap on
  /// that monster's seat in the building dialog. Null = a plain hire.
  final String? swapTargetId;

  const AssignWorkersScreen({
    super.key,
    required this.ctrl,
    required this.building,
    required this.role,
    this.swapTargetId,
  });

  @override
  State<AssignWorkersScreen> createState() => _AssignWorkersScreenState();
}

class _AssignWorkersScreenState extends State<AssignWorkersScreen> {
  /// The "already employed somewhere else" mark: a MOVE, which costs another
  /// building its worker — neither the green of a free hire nor an error.
  static const Color _takenInk = UiPalette.warn;

  /// Set when a filled seat was tapped: the next roster pick REPLACES this
  /// monster instead of filling a fresh seat.
  String? _swapTargetId;

  /// The sort pill: null key = the post's own order (best stat first, lowest
  /// level first for Training).
  String? _sortKey;
  late bool _sortDescending = !_training;

  final _search = TextEditingController();
  String _query = '';

  /// The type buttons stand in the header, on the title's line.

  /// Tapping a roster row only PREVIEWS it here (user 2026-10-05, "Konzept
  /// 4") — the detail panel's own button is what actually posts or swaps it.
  CreatureInstance? _preview;

  @override
  void initState() {
    super.initState();
    _swapTargetId = widget.swapTargetId;
  }

  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }

  WorkshopRole get _role => widget.role;
  bool get _training => _role.resource == WorkshopRole.kTraining;

  /// The tutorial's own step for this screen (user 2026-09-30: "muss auch
  /// wieder nur das Starter möglich sein anzuwählen und nichts anderes") —
  /// a fresh account only ever OWNS the starter at this point, so
  /// [_candidates] can never actually hold anyone else; what this locks
  /// down is the search/sort/filter pills and the seats column, not the
  /// roster's contents.
  bool get _isTutorial =>
      widget.ctrl.introStep == IntroStep.assignHealer &&
      widget.building.buildingTypeId == kHealingHutBuildingId;

  /// The live building — the one handed in is a snapshot and goes stale when it
  /// is upgraded.
  PlacedBuilding get _building => widget.ctrl.buildings.firstWhere(
    (b) => b.id == widget.building.id,
    orElse: () => widget.building,
  );

  int get _slots => effectiveSlots(_role, _building.level);

  CreatureInstance? get _swapTarget {
    final id = _swapTargetId;
    if (id == null) return null;
    for (final c in CreaturesController().creatures) {
      if (c.id == id) return c;
    }
    return null;
  }

  /// Everyone posted to THIS building on THIS role.
  List<CreatureInstance> get _posted =>
      CreaturesController().creatures
          .where(
            (c) =>
                c.assignedBuildingId == widget.building.id &&
                c.assignedStat == _role.stat,
          )
          .toList()
        ..sort(_cmp);

  /// Everyone else — PLUS the seat's own occupant while it is being swapped (it
  /// is still a real, pickable option). A TRAINING post ranks lowest LEVEL first:
  /// every trainee earns the same XP/h, and it is worth most to the least-levelled
  /// monster.
  List<CreatureInstance> get _candidates {
    // The seats column is gone (user 2026-12-05), so those posted here stay in
    // the roster too — a tap previews them with "Remove".
    final q = _query.trim().toLowerCase();
    return CreaturesController().creatures
        .where((c) => q.isEmpty || c.displayName.toLowerCase().contains(q))
        .toList()
      ..sort(_cmp);
  }

  int _cmp(CreatureInstance x, CreatureInstance y) {
    final cmp = switch (_sortKey) {
      'level' => x.level.compareTo(y.level),
      'name' => x.displayName.compareTo(y.displayName),
      _ =>
        _training
            ? x.level.compareTo(y.level)
            : x.statValue(_role.stat).compareTo(y.statValue(_role.stat)),
    };
    return _sortDescending ? -cmp : cmp;
  }

  /// The building a monster is posted to, when it is NOT this one.
  String? _postedElsewhere(CreatureInstance c) {
    final id = c.assignedBuildingId;
    if (id == null || id == widget.building.id) return null;
    for (final b in widget.ctrl.buildings) {
      if (b.id == id) return kBuildingDefs[b.buildingTypeId]?.name ?? b.id;
    }
    return null;
  }

  // ── What a monster makes here ─────────────────────────────
  /// [c]'s output at this post, level factor and today's energy applied — the
  /// building dialog's own tally.
  Map<String, double> _power(CreatureInstance c) {
    final energy = widget.ctrl.energyMultiplier;
    return {
      for (final e
          in _role
              .contribution((s) => c.statValue(s).toDouble(), _building.level)
              .entries)
        // Energy scales what is PRODUCED only — not build points and not the time
        // cuts of the system roles, which run in real time (user 2026-09-28).
        e.key:
            e.value *
            (e.key == WorkshopRole.kConstruction ||
                    workshopRoleFeedsSystem(e.key)
                ? 1.0
                // What the header counts: energy AND the tech/guild bonus.
                : energy * widget.ctrl.outputBonusFor(e.key)),
    };
  }

  /// "+10.4/h 🪵", "+30 points", "−12 %" … null for Training (its reward is XP,
  /// the same for everyone).
  String? _figureOf(Map<String, double> power) {
    if (_training || power.isEmpty) return null;
    if (_role.producesResource && !_role.isCombined) {
      final v = power[_role.resource] ?? 0;
      return '+${v.toStringAsFixed(1)}/h ${resourceEmoji(_role.resource)}';
    }
    if (_role.resource == WorkshopRole.kConstruction) {
      return buildPointsLabel(power[_role.resource] ?? 0);
    }
    return workshopPowerLabel(power, withGlyph: _role.isCombined);
  }

  /// Whether [c] adds anything right now: posted here and actually IN the
  /// building (not away, K.O., breeding, healing, or in a paused building).
  bool _working(CreatureInstance c) => CreaturesController().isWorkingNow(c);

  Map<String, double> _sum(Iterable<CreatureInstance> crew) {
    final total = <String, double>{};
    for (final c in crew.where(_working)) {
      for (final e in _power(c).entries) {
        total[e.key] = (total[e.key] ?? 0) + e.value;
      }
    }
    return total;
  }

  // ── Actions ───────────────────────────────────────────────
  Future<void> _set(CreatureInstance c, bool post) async {
    // Read BEFORE the await: posting the worker is what advances the intro
    // past assignHealer, so afterwards [_isTutorial] is already false and the
    // screen never popped back — the player sat on a dead picker with no hint
    // (live QA 2026-11-25).
    final tutorialPost = post && _isTutorial;
    final err = post
        ? await widget.ctrl.assignCreatureToWorkshop(
            c.id,
            widget.building.id,
            _role.stat,
          )
        : await widget.ctrl.assignCreatureToWorkshop(c.id, null, null);
    if (!mounted) return;
    if (err != null) {
      Feel.deny();
      context.snack(err, error: true);
      return;
    }
    Feel.success();
    // The preview has done its job — leaving the just-posted monster in the
    // panel kept a live "Post here" button for a monster already posted.
    if (post && _preview?.id == c.id) setState(() => _preview = null);
    // Straight back to the Healing Hut's own detail dialog (user 2026-09-30:
    // "soll ich direkt wieder auf den Healing Hut Detailscreen kommen") —
    // this screen was pushed FROM that dialog's "+" tile, so popping lands
    // right back on it, already showing the posted worker.
    if (tutorialPost) Navigator.pop(context);
  }

  /// A pick made while a seat is being swapped: the outgoing monster is freed
  /// FIRST — the seat is already full, so posting the new one before that would
  /// bounce off the same capacity check.
  Future<void> _swapWith(CreatureInstance candidate) async {
    final outgoing = _swapTarget;
    if (outgoing != null) await _set(outgoing, false);
    await _set(candidate, true);
    if (!mounted) return;
    setState(() => _swapTargetId = null);
  }

  Future<void> _remove(CreatureInstance c) async {
    await _set(c, false);
    if (!mounted) return;
    if (_swapTargetId == c.id) setState(() => _swapTargetId = null);
  }

  // ── Build ─────────────────────────────────────────────────
  @override
  Widget build(BuildContext context) => AnimatedBuilder(
    animation: Listenable.merge([widget.ctrl, CreaturesController()]),
    builder: (context, _) {
      return Stack(
        children: [
          MenuScaffold(
            title:
                kBuildingDefs[widget.building.buildingTypeId]?.name ??
                widget.building.buildingTypeId,
            trailing: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                // Search and sort live in the header (user 2026-12-05); the
                // "Production n / n" count is gone.
                SizedBox(height: 36, child: _searchPill()),
                const SizedBox(width: 8),
                SizedBox(height: 36, child: _sortPill()),
              ],
            ),
            // TWO COLUMNS (user 2026-09-28: "Die Liste der Monster ist zu
            // klein"): the seats and their total on the left, the roster on
            // the right over the FULL height. Stacked, the seats card ate
            // ~130 px of a 430 px screen and left the list about two rows.
            //
            // Seats (who works here now) and the roster (who else could) ARE
            // different Gebiete (user 2026-09-29, "Trennlinien und Zonen
            // gemischt", app-wide), so Seats gets a [zoneBox] of its own.
            // (MenuScaffold is the one card now — no [pageCard] here.)
            // The seats column ("TOTAL HERE" + seats) is gone entirely (user
            // 2026-12-05): the roster takes the whole width.
            child: _rosterCard(),
          ),
          // Sibling of MenuScaffold, not nested in its `child` (same fix as
          // battle_prep_screen.dart's two tutorial overlays, user
          // 2026-10-01: "hier auch" — nested, the dim only reached
          // MenuScaffold's content slot, leaving the title/count header and
          // its hairline undimmed). Names WHY the choice matters (user
          // 2026-09-30: "erklären, dass Monster unterschiedliche Stats
          // haben, welche sich auf die Effektivität ihrer Arbeit auswirken
          // können") — dead-zones the seats column and the search/sort/
          // filter pills too, though a fresh account only ever owns the one
          // candidate this points at.
          if (_isTutorial)
            const IntroSpotlightOverlay(
              anchorName: 'assignworkers-candidate',
              hint:
                  'Tap to station it. Different monsters have different '
                  'stats, which changes how well they work here.',
            ),
        ],
      );
    },
  );

  /// The seats column: three 88 px seats side by side, with the card's padding.
  static const double _kSeatsColumnW = 320;

  // ── The seats ─────────────────────────────────────────────
  Widget _seatsCard(List<CreatureInstance> posted) {
    final total = _figureOf(_sum(posted));
    return Padding(
      padding: const EdgeInsets.fromLTRB(12, 10, 12, 8),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          // The total first: it is what the seats add up to.
          Text(
            'TOTAL HERE',
            style: TextStyle(
              fontSize: 10,
              fontWeight: FontWeight.w400,
              letterSpacing: 1.1,
              color: UiPalette.textFaint,
            ),
          ),
          if (posted.isEmpty)
            Text(
              'Nobody works here. This building produces nothing.',
              style: Ui.dim(size: 11).copyWith(color: UiPalette.warn),
            )
          else ...[
            Text(
              total ?? '—',
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: Ui.value(size: 20).copyWith(color: UiPalette.text),
            ),
            Text(
              'Lv ${_building.level} · energy '
              '×${widget.ctrl.energyMultiplier.toStringAsFixed(2)}',
              style: Ui.dim(size: 10.5).copyWith(color: UiPalette.textSoft),
            ),
          ],
          const SizedBox(height: 8),
          Container(height: 1, color: UiPalette.tan.withValues(alpha: 0.4)),
          // Seats wrap into rows and scroll when a building has many.
          Expanded(
            child: ScrollCue(
              builder: (context, controller) => SingleChildScrollView(
                controller: controller,
                // Room for the ✕ that hangs off a seat's top-right corner.
                padding: const EdgeInsets.only(top: 12, bottom: 4),
                child: Wrap(
                  spacing: 6,
                  runSpacing: 12,
                  children: [
                    for (var i = 0; i < _slots; i++)
                      i < posted.length ? _filledSeat(posted[i]) : _emptySeat(),
                  ],
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }

  /// A seat with a monster: its face, name and what it makes here. A tap sets it
  /// as the swap target; the ✕ vacates it.
  Widget _filledSeat(CreatureInstance c) {
    final creatures = CreaturesController();
    final away = creatures.isOnExpedition(c.id);
    final breeding = creatures.isBreeding(c.id);
    final swapping = _swapTargetId == c.id;
    final figure = _working(c) ? _figureOf(_power(c)) : null;
    return SizedBox(
      width: 88,
      child: Stack(
        clipBehavior: Clip.none,
        children: [
          Pressable(
            behavior: HitTestBehavior.opaque,
            onTap: () => setState(() => _swapTargetId = c.id),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Container(
                  padding: const EdgeInsets.all(3),
                  decoration: swapping
                      ? blockBox(
                          borderRadius: vr(14),
                          border: Border.all(color: UiPalette.gold, width: 2.5),
                        )
                      : null,
                  child: CreatureAvatar.of(c, size: 46),
                ),
                const SizedBox(height: 2),
                Text(
                  c.displayName,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: Ui.label(size: 11).copyWith(color: UiPalette.text),
                ),
                // A posted monster that is not actually IN the building is the one
                // thing a seat must not hide: it looks staffed and yields nothing.
                if (away || breeding || c.isKo)
                  Text(
                    away
                        ? 'no output'
                        : c.isKo
                        ? 'no output'
                        : 'no output',
                    style: Ui.label(size: 9.5).copyWith(color: _takenInk),
                  )
                else if (figure != null)
                  Text(
                    figure,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: Ui.value(size: 11).copyWith(color: UiPalette.better),
                  ),
              ],
            ),
          ),
          Positioned(
            right: 4,
            top: -4,
            child: Pressable(
              key: ValueKey('remove-${c.id}'),
              onTap: () => _remove(c),
              child: Container(
                width: 20,
                height: 20,
                decoration: const BoxDecoration(
                  color: UiPalette.warn,
                  shape: BoxShape.rectangle,
                ),
                child: const PixelIcon(
                  Icons.close,
                  size: 13,
                  color: Colors.white,
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }

  /// A place waiting to be filled. The roster below is always on screen, so a
  /// tap here only clears a pending swap.
  Widget _emptySeat() => SizedBox(
    width: 88,
    child: Pressable(
      behavior: HitTestBehavior.opaque,
      onTap: () => setState(() => _swapTargetId = null),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Padding(
            padding: const EdgeInsets.all(3),
            child: SizedBox(
              width: 46,
              height: 46,
              child: const EmptySeat(radius: 12),
            ),
          ),
          const SizedBox(height: 2),
          Text(
            'Free seat',
            style: Ui.dim(size: 11).copyWith(color: UiPalette.textSoft),
          ),
        ],
      ),
    ),
  );

  // ── The roster ────────────────────────────────────────────
  Widget _rosterCard() {
    final candidates = _candidates;
    return Padding(
      // No left inset: the type rail starts on the title's own line (user
      // 2026-12-05).
      padding: const EdgeInsets.fromLTRB(0, 4, 0, 0),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Expanded(child: _stage(candidates)),
        ],
      ),
    );
  }

  /// The card stage (user 2026-11-11): who stands in the seat being swapped
  /// (or the free seat), the previewed candidate, what the stat this post
  /// reads would do, every other monster as a card along the bottom.
  /// [pickerChooseButton] is still the only thing that posts or swaps.
  Widget _stage(List<CreatureInstance> candidates) {
    final c = _preview;
    final swapping = _swapTarget;
    int statOf(CreatureInstance m) =>
        _training ? m.level : m.statValue(_role.stat);
    List<Widget>? rows;
    Widget? action;
    if (c != null) {
      final creatures = CreaturesController();
      final away = creatures.isOnExpedition(c.id);
      final idle = c.isKo || creatures.isBreeding(c.id);
      final elsewhere = _postedElsewhere(c);
      final taken = elsewhere != null && !away && !idle;
      final here = c.assignedBuildingId == widget.building.id;
      final (status, statusColor) = away
          ? ('Away', UiPalette.warn)
          : idle
          ? ('Unfit', UiPalette.warn)
          : here
          ? ('Posted here', UiPalette.better)
          : taken
          ? ('At $elsewhere', UiPalette.warn)
          : ('Free', UiPalette.better);
      final gain = _liveFigure(c);
      rows = [
        pickerCompareRow(
          _training ? 'Level' : _role.stat.label,
          from: swapping == null ? null : statOf(swapping),
          to: statOf(c),
        ),
        pickerPlateRow('Status', status, valueColor: statusColor),
        if (gain != null) pickerPlateRow('Yield', gain),
      ];
      action = here
          ? pickerChooseButton(
              label: 'Remove from here',
              onTap: () async {
                await _remove(c);
                if (mounted) setState(() => _preview = null);
              },
            )
          : pickerChooseButton(
              label: _swapTargetId != null ? 'Change' : 'Post here',
              onTap: () => _swapTargetId == null ? _set(c, true) : _swapWith(c),
            );
    }
    return PickerStage(
      // 4 px padding + the header hairline's 8 px gap, less a hair so the
      // cards stop AT the line, not over it.
      gridTopBleed: 10,
      showCurrent: swapping != null,
      tileWidth: 112,
      tileExtra: 14,
      currentLabel: '',
      cardAspect: CreatureCrewCard.width / CreatureCrewCard.height,
      // The same card the strip and the building screen show.
      current: swapping == null ? null : _crewCard(swapping),
      preview: c == null ? null : _crewCard(c),
      currentCreature: swapping,
      previewCreature: c,
      plateTitle: c?.displayName,
      rows: rows,
      action: action,
      emptyText: 'No other monsters.',
      tiles: [
        for (var i = 0; i < candidates.length; i++)
          _stageTile(candidates[i], i),
      ],
      tileElements: [for (final m in candidates) m.species?.element],
    );
  }

  /// What [c] REALLY adds here right now (user 2026-12-05): energy and tech
  /// bonus applied, and nothing at all while it is away, K.O. or breeding.
  String? _liveFigure(CreatureInstance c) {
    final creatures = CreaturesController();
    final out = creatures.isOnExpedition(c.id) ||
        c.isKo ||
        creatures.isBreeding(c.id);
    final power = _power(c);
    return _figureOf(out ? {for (final k in power.keys) k: 0.0} : power);
  }

  Widget _crewCard(CreatureInstance c) {
    final stat = _training ? c.level : c.statValue(_role.stat);
    return FittedBox(
      child: CreatureCrewCard(
        face: CreatureFace.of(c),
        name: c.displayName,
        figure: _training
            ? 'Lv ${c.level}'
            : (_liveFigure(c) ?? 'Lv ${c.level}'),
        stat: stat / 120,
        statLabel: '$stat',
        statIcon: _training ? null : _role.stat.iconKey,
      ),
    );
  }

  Widget _stageTile(CreatureInstance c, int index) {
    final creatures = CreaturesController();
    final away = creatures.isOnExpedition(c.id);
    final boxed = creatures.isBoxed(c.id);
    final idle = c.isKo || creatures.isBreeding(c.id) || boxed;
    final elsewhere = _postedElsewhere(c);
    final taken = elsewhere != null && !away && !idle;
    final (status, statusColor) = boxed
        ? ('In box', UiPalette.warn)
        : away
        ? ('Away', UiPalette.warn)
        : idle
        ? ('Unfit', UiPalette.warn)
        : c.assignedBuildingId == widget.building.id
        ? ('Posted here', UiPalette.better)
        : taken
        ? ('At $elsewhere', UiPalette.warn)
        : ('Free', UiPalette.better);
    final card = pickerPreviewFrame(
      active: _preview?.id == c.id,
      child: Opacity(
        opacity: (away || idle) ? 0.45 : 1,
        // The very card the building's detail screen shows for a posted
        // monster, scaled to the strip's tile width (user 2026-12-05).
        child: Pressable(
          // The tutorial's scripted pick still posts on one tap.
          onTap: () => _isTutorial
              ? (_swapTargetId == null ? _set(c, true) : _swapWith(c))
              : setState(() => _preview = c),
          child: LayoutBuilder(
            builder: (context, box) {
              final u = box.maxWidth / CreatureCrewCard.width;
              final stat = _training ? c.level : c.statValue(_role.stat);
              return SizedBox(
                width: box.maxWidth,
                height: CreatureCrewCard.height * u,
                child: CreatureCrewCard(
                  face: CreatureFace.of(c),
                  name: c.displayName,
                  figure: _training
                      ? 'Lv ${c.level}'
                      : (_liveFigure(c) ?? 'Lv ${c.level}'),
                  stat: stat / 120,
                  statLabel: '$stat',
                  statIcon: _training ? null : _role.stat.iconKey,
                  u: u,
                ),
              );
            },
          ),
        ),
      ),
    );
    final tile = Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        card,
        SizedBox(
          height: 14,
          child: Center(
            child: Text(
              status,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: Ui.dim(size: 10).copyWith(color: statusColor),
            ),
          ),
        ),
      ],
    );
    return _isTutorial && index == 0
        ? KeyedSubtree(
            key: IntroSpotlightAnchors.of('assignworkers-candidate'),
            child: tile,
          )
        : tile;
  }

  // ── Search, sort, filter ──────────────────────────────────
  Widget _searchPill() => SearchPill(
    controller: _search,
    palette: PillPalette.cream,
    onChanged: (v) => setState(() => _query = v),
  );

  /// Field-picks-then-flips, the same pill the Work tab uses.
  Widget _sortPill() {
    final defaultLabel = _training ? 'Level' : _role.stat.label;
    return MenuPill<String>(
      palette: PillPalette.cream,
      icon: Icons.swap_vert,
      label: switch (_sortKey) {
        'level' => 'Level',
        'name' => 'Name',
        _ => defaultLabel,
      },
      engaged: _sortKey != null || _sortDescending != !_training,
      value: _sortKey ?? '',
      entries: [
        MapEntry('', defaultLabel),
        // Training's default IS level, so a separate entry would repeat it.
        if (!_training) const MapEntry('level', 'Level'),
        const MapEntry('name', 'Name'),
      ],
      trailing: PixelIcon(
        _sortDescending ? Icons.arrow_downward : Icons.arrow_upward,
        size: 14,
        color: UiPalette.accent,
      ),
      selectedTrailing: _sortDescending ? '↓' : '↑',
      onSelected: (v) => setState(() {
        final picked = v.isEmpty ? null : v;
        if (picked == _sortKey) {
          _sortDescending = !_sortDescending;
        } else {
          _sortKey = picked;
          _sortDescending = true;
        }
      }),
    );
  }
}
