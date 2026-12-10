import '../common/widgets/kit_parts.dart';
import '../../core/theme/kit_buttons.dart';
import 'package:flutter/material.dart' hide Text;

import '../../core/theme/ui_theme.dart';
import '../../core/theme/ui_kit.dart';
import '../../core/theme/strategy_theme.dart'
    show chunkyDecoration, strategyDarken;
import '../../core/ui/snack.dart';
import '../common/widgets/filter_pills.dart';
import '../settlement/settlement_controller.dart';
import 'models/creature_instance.dart';
import 'models/saved_team.dart';
import 'services/creature_power.dart';
import 'services/creatures_controller.dart';
import 'services/overworld_path.dart';
import 'widgets/creature_family.dart';
import 'widgets/picker_detail_panel.dart';
import 'widgets/picker_stage.dart';
import '../../core/ui/pressable.dart';
import '../../core/theme/voxel_kit.dart' show vr;
import '../../core/theme/voxel_icons.dart';
import '../../core/ui/game_text.dart';

// Saved battle rosters. The active team is what battleTeam() hands to every
// fight in the game, so this screen is the ONLY place the player says who
// fights — before it existed, the answer was silently "your oldest monsters".
//
// "Kompakte Zeilen" (user 2026-09-22): one row per team — star, name, the seats as
// monster faces (empty ones as "+", the next one locked with the battle it opens
// at), power, buttons. A banner on top says how many monsters a team may hold and
// what it takes to get another. Built for many teams: the list scrolls, and the
// number of SAVED teams is not limited — only the seats per team come from the map
// (see nextPartySeat).
class TeamsScreen extends StatefulWidget {
  const TeamsScreen({super.key});

  @override
  State<TeamsScreen> createState() => _TeamsScreenState();
}

class _TeamsScreenState extends State<TeamsScreen> {
  final _ctrl = CreaturesController();
  final _settlement = SettlementController();

  @override
  void initState() {
    super.initState();
    _ctrl.addListener(_onChange);
    // The seat count follows the battles won.
    _settlement.addListener(_onChange);
  }

  @override
  void dispose() {
    _ctrl.removeListener(_onChange);
    _settlement.removeListener(_onChange);
    super.dispose();
  }

  void _onChange() {
    if (mounted) setState(() {});
  }

  @override
  Widget build(BuildContext context) {
    // battleTeams, not savedTeams: the same table also holds the Market's saved
    // caravans since migration 0028, and they are not fighting rosters.
    final teams = _ctrl.battleTeams;
    final cap = _ctrl.teamSizeCap;
    return MenuScaffold(
      title: 'Teams',
      trailing: _newTeamButton(),
      // No card of its own any more (user 2026-09-30, "hier und andernorts
      // sind noch die alten Kästchen vorhanden") — MenuScaffold is already
      // the one card on screen.
      child: Padding(
        padding: const EdgeInsets.fromLTRB(10, 8, 10, 4),
        child: teams.isEmpty
            ? _empty(cap)
            : ListView.builder(
                itemCount: teams.length,
                itemBuilder: (_, i) => _teamRow(teams[i], cap),
              ),
      ),
    );
  }

  /// The one control left besides the rows themselves. Any number of teams may be
  /// saved — only the seats per team come from the map (see nextPartySeat).
  Widget _newTeamButton() => GoldButton(
    'New team',
    icon: Icons.add,
    height: null,
    onTap: () => _editTeam(null),
  );

  Widget _empty(int cap) => Center(
    child: ConstrainedBox(
      constraints: const BoxConstraints(maxWidth: 460),
      child: Text(
        'No saved teams.\n\nWithout one, fights use the first '
        '$cap monster${cap > 1 ? 's' : ''} that '
        'can go — your oldest. Build a team to choose for yourself.',
        textAlign: TextAlign.center,
        style: Ui.label(
          size: 12.5,
        ).copyWith(color: UiPalette.textSoft, height: 1.4),
      ),
    ),
  );

  // ── One team ──────────────────────────────────────────────
  // A bit bigger than the old 34px avatars (user 2026-10-04: "ein bisschen
  // grösser"), matching the slot size used in the Edit sheet's drag bar.
  // Seats are the same crew cards the building screen and the pickers show
  // (user 2026-12-05: "auch ein Monsterpicker, an das neue UI anpassen").
  static const double _kCardU = 0.74;
  static const double _kSeatW = CreatureCrewCard.width * _kCardU;
  static const double _kSeatH = CreatureCrewCard.height * _kCardU;

  Widget _seatCard(CreatureInstance c, int top) {
    final p = totalPower(c);
    return CreatureCrewCard(
      face: CreatureFace.of(c),
      name: c.displayName,
      figure: 'Lv ${c.level}',
      stat: p / top,
      statLabel: '$p',
      u: _kCardU,
    );
  }

  Widget _teamRow(SavedTeam team, int cap) {
    final members = team.memberIds
        .map(_ctrl.byId)
        .whereType<CreatureInstance>()
        .toList();
    // Members that no longer exist (released, or from a reset profile) are
    // simply absent — the roster is intent, and battleTeam() skips them too.
    final missing = team.memberIds.length - members.length;
    final over = members.length > cap ? members.length - cap : 0;
    // What would fight: the first [cap] in the player's order, K.O. ones aside.
    final power = members
        .take(cap)
        .where((c) => !c.isKo)
        .fold<int>(0, (a, c) => a + totalPower(c));
    final next = nextPartySeat(_settlement.battlesCleared);
    final top = _ctrl.creatures.fold<int>(1, (m, x) {
      final p = totalPower(x);
      return p > m ? p : m;
    });
    final seats = members.length > cap ? members.length : cap;
    // The free "+" seats always stand at the right end (user 2026-12-05): the
    // fighters first, then K.O. ones (which wear the "+" too), then the empty
    // seats. Each entry is the seat's index in the saved order.
    bool koSeat(int k) => k < members.length && k < cap && members[k].isKo;
    final order = [
      for (var k = 0; k < members.length; k++)
        if (!koSeat(k)) k,
      for (var k = 0; k < members.length; k++)
        if (koSeat(k)) k,
      for (var k = members.length; k < seats; k++) k,
    ];
    final sub = over > 0
        ? '$over sits out'
        : missing > 0
        ? '$missing gone'
        : '${members.length}/$cap seats';
    return Container(
      height: _kSeatH + 16,
      margin: const EdgeInsets.only(bottom: 5),
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      decoration: raisedTile(radius: 12, lit: team.isActive),
      child: Row(
        children: [
          Pressable(
            behavior: HitTestBehavior.opaque,
            onTap: () => team.isActive
                ? _ctrl.activateTeam(null)
                : _ctrl.activateTeam(team),
            child: SizedBox(
              width: 24,
              child: PixelIcon(
                team.isActive ? Icons.star_rounded : Icons.star_border_rounded,
                size: 22,
                // The buttons' light blue (user 2026-11-03), filled when
                // active, outlined when not.
                color: UiPalette.gold,
              ),
            ),
          ),
          const SizedBox(width: 6),
          SizedBox(
            width: 140,
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  team.name,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: Ui.title(size: 13.5).copyWith(color: UiPalette.text),
                ),
                Text(
                  sub,
                  style: Ui.dim(size: 10.5).copyWith(
                    color: over > 0 || missing > 0
                        ? UiPalette.warn
                        : UiPalette.textSoft,
                    fontWeight: over > 0 || missing > 0
                        ? FontWeight.w400
                        : null,
                  ),
                ),
              ],
            ),
          ),
          Expanded(
            // Big parties shrink the cards together instead of overflowing.
            child: FittedBox(
              fit: BoxFit.scaleDown,
              alignment: Alignment.centerLeft,
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  for (final k in order) ...[
                    if (k < members.length && members[k].isKo && k < cap)
                      // A K.O. monster cannot fight, so its seat is as good as
                      // empty (user 2026-09-28: "auch für Monster, welche
                      // kampfunfähig sind") — the same "+" a free seat wears
                      // everywhere else in the app (user 2026-10-04: "diese
                      // sollen überall in der App gleich aussehen"). Still a
                      // real occupant underneath, so it drags like one.
                      Tooltip(
                        message: '${members[k].displayName} is K.O.',
                        child: _dragSeat(
                          index: k,
                          draggable: true,
                          acceptsDrop: true,
                          onDropped: (from) =>
                              _reorderSeat(team, members, from, k),
                          child: _emptySeatBox(() => _editTeam(team)),
                        ),
                      )
                    else if (k < members.length)
                      // Past the cap they hold their place but do not fight.
                      _dragSeat(
                        index: k,
                        draggable: true,
                        acceptsDrop: true,
                        onDropped: (from) =>
                            _reorderSeat(team, members, from, k),
                        child: Opacity(
                          opacity: k >= cap ? 0.4 : 1,
                          child: _seatCard(members[k], top),
                        ),
                      )
                    else
                      // Drag a seat here to move it to this empty spot — same
                      // drop target the filled seats are, just nothing to drag
                      // FROM.
                      _dragSeat(
                        index: k,
                        draggable: false,
                        acceptsDrop: true,
                        onDropped: (from) =>
                            _reorderSeat(team, members, from, k),
                        child: _emptySeatBox(() => _editTeam(team)),
                      ),
                    const SizedBox(width: 8),
                  ],
                  if (next != null)
                    Tooltip(
                      message: 'Seat ${cap + 1} from battle ${next.battle}',
                      child: SizedBox(
                        width: _kSeatW,
                        height: _kSeatH,
                        child: CustomPaint(
                          painter: DashedRRectPainter(
                            color: UiPalette.tan.withValues(alpha: 0.5),
                            radius: 10,
                          ),
                          child: Center(
                            child: PixelIcon(
                              Icons.lock_outline,
                              size: 18,
                              color: UiPalette.textFaint,
                            ),
                          ),
                        ),
                      ),
                    ),
                ],
              ),
            ),
          ),
          SizedBox(
            width: 64,
            child: Text(
              '$power',
              textAlign: TextAlign.right,
              style: Ui.value(size: 14).copyWith(color: UiPalette.accent),
            ),
          ),
          const SizedBox(width: 12),
          team.isActive
              ? _miniBtn('Active', () => _ctrl.activateTeam(null))
              : _miniBtn('Use', () => _ctrl.activateTeam(team), active: true),
          const SizedBox(width: 6),
          _miniBtn('Edit', () => _editTeam(team)),
          const SizedBox(width: 6),
          _miniBtn('✕', () => _confirmDelete(team), danger: true),
        ],
      ),
    );
  }

  /// The ONE empty-monster-slot look, app-wide (user 2026-08-30, reaffirmed
  /// 2026-10-04) — [EmptySeat] already is that shared widget; this just
  /// gives it the fixed size every seat in this row (filled or not) shares.
  ///
  /// A "+" invites a tap (user 2026-11-03: "der plus button ist nicht
  /// anwählbar"), so it opens this team in the editor, where the seat is
  /// filled.
  Widget _emptySeatBox(VoidCallback onTap) => Pressable(
    behavior: HitTestBehavior.opaque,
    onTap: onTap,
    child: SizedBox(
      width: _kSeatW,
      height: _kSeatH,
      child: EmptySeat(radius: 10),
    ),
  );

  /// Wraps a seat so it can be dragged (if [draggable], long-press) and/or
  /// dropped onto (if [acceptsDrop]) — the exact same drag-reorder gesture
  /// [_TeamEditorSheetState._slotTile] uses, so a team's fight order can be
  /// changed right here without opening Edit (user 2026-10-04: "dann kann
  /// ich diese direkt in diesem Screen verschieben durch dnd").
  Widget _dragSeat({
    required int index,
    required Widget child,
    required bool draggable,
    required bool acceptsDrop,
    required void Function(int from) onDropped,
  }) {
    Widget tile = child;
    if (acceptsDrop) {
      final inner = tile;
      tile = DragTarget<int>(
        onWillAcceptWithDetails: (details) => details.data != index,
        onAcceptWithDetails: (details) => onDropped(details.data),
        builder: (context, candidates, rejected) => candidates.isEmpty
            ? inner
            : DecoratedBox(
                decoration: BoxDecoration(
                  borderRadius: vr(10),
                  border: Border.all(color: UiPalette.gold, width: 3),
                ),
                child: inner,
              ),
      );
    }
    if (!draggable) return tile;
    return LongPressDraggable<int>(
      data: index,
      feedback: Material(
        color: Colors.transparent,
        child: SizedBox(width: _kSeatW, height: _kSeatH, child: child),
      ),
      childWhenDragging: Opacity(opacity: 0.3, child: tile),
      child: tile,
    );
  }

  /// Drags seat [from] onto seat [onto] — reorders [team]'s saved fight
  /// order and persists immediately (there is no Save button in this
  /// compact row, unlike the editor sheet).
  Future<void> _reorderSeat(
    SavedTeam team,
    List<CreatureInstance> members,
    int from,
    int onto,
  ) async {
    if (from == onto || from >= members.length) return;
    final ids = members.map((c) => c.id).toList();
    final id = ids.removeAt(from);
    ids.insert(onto.clamp(0, ids.length), id);
    final err = await _ctrl.setTeamMembers(team, ids);
    if (err != null && mounted) context.snack(err, error: true);
  }

  Future<void> _confirmDelete(SavedTeam team) async {
    final ok = await kitConfirm(
      context,
      title: 'Delete "${team.name}"?',
      message: 'The monsters are untouched — only the roster goes.',
      confirmLabel: 'Delete',
      danger: true,
    );
    if (ok) await _ctrl.deleteTeam(team);
  }

  /// Opens the builder for [team], or — with null — for a brand-new team.
  Future<void> _editTeam(SavedTeam? team) async {
    final result = await pushMenu<_TeamDraft>(
      context,
      _TeamEditorSheet(team: team),
    );
    if (result == null || !mounted) return;
    final err = team == null
        ? await _ctrl.createTeam(result.name, result.memberIds)
        : await _renameAndSet(team, result);
    if (err != null && mounted) context.snack(err, error: true);
  }

  Future<String?> _renameAndSet(SavedTeam team, _TeamDraft d) async {
    final err = await _ctrl.setTeamMembers(team, d.memberIds);
    if (err != null) return err;
    return _ctrl.renameTeam(team, d.name);
  }

  /// A row button: amber for the main one, the warning colour for Delete,
  /// raised cream for the rest.
  Widget _miniBtn(
    String label,
    VoidCallback onTap, {
    bool danger = false,
    bool active = false,
  }) => Pressable(
    onTap: onTap,
    child: Container(
      padding: const EdgeInsets.symmetric(horizontal: 11, vertical: 7),
      decoration: danger
          ? chunkyDecoration(
              fill: UiPalette.warn,
              deep: strategyDarken(UiPalette.warn, 0.35),
              radius: 10,
              shadowOffset: 2,
            )
          : active
          ? chunkyDecoration(
              fill: UiPalette.gold,
              deep: UiPalette.tanShadow,
              radius: 10,
              shadowOffset: 2,
            )
          : raisedTile(radius: 10),
      child: Text(
        label,
        style: TextStyle(
          fontSize: 12,
          fontWeight: FontWeight.w400,
          color: danger
              ? UiPalette.paperTop
              : active
              ? UiPalette.ink
              : UiPalette.text,
        ),
      ),
    ),
  );
}

class _TeamDraft {
  final String name;
  final List<String> memberIds;
  const _TeamDraft(this.name, this.memberIds);
}

// The builder itself. Picks from the WHOLE collection — a K.O. or stationed
// monster is still a valid member, it just won't fight while it's out. Saving
// intent rather than a live roster is what lets one team survive a bad run.
class _TeamEditorSheet extends StatefulWidget {
  final SavedTeam? team;
  const _TeamEditorSheet({this.team});

  @override
  State<_TeamEditorSheet> createState() => _TeamEditorSheetState();
}

class _TeamEditorSheetState extends State<_TeamEditorSheet> {
  late final TextEditingController _name = TextEditingController(
    // No name field any more (user 2026-12-05): a new team is numbered, an
    // existing one keeps its name.
    text: widget.team?.name ?? 'Team ${CreaturesController().battleTeams.length + 1}',
  );
  late final List<String> _picked = [...?widget.team?.memberIds];

  /// Tapping a roster row only PREVIEWS it here (user 2026-10-05, "Konzept
  /// 4") — the detail panel's own button is what actually adds, removes or
  /// swaps it. Null = nothing tapped yet.
  CreatureInstance? _preview;

  // Sort/filter/search, added everywhere a monster or a group is picked
  // (user 2026-09-11: "überall, wo ich ein Monster oder eine Gruppe
  // auswähle, sollen diese nach dem entsprechenden Wert geordnet sein und
  // eine Sortier, Filter- und Suchfunktion haben"). Same shared pills every
  // other picker uses, ranked by total power by default — the number this
  // list's own row already prints.
  final _search = TextEditingController();
  String _query = '';
  String? _sortKey; // null = total power
  bool _descending = true;

  @override
  void dispose() {
    _name.dispose();
    _search.dispose();
    super.dispose();
  }

  /// Power per monster and the best of the shown roster, summed ONCE per
  /// build in [_stage] (perf 2026-12-09): every card used to re-filter,
  /// re-SORT and re-sum the whole collection — O(n² log n) [totalPower]
  /// calls on each tap.
  Map<CreatureInstance, int> _power = Map.identity();
  int _rosterTop = 1;

  int _powerOf(CreatureInstance c) => _power[c] ?? totalPower(c);

  List<CreatureInstance> _roster(CreaturesController ctrl) {
    final q = _query.trim().toLowerCase();
    final list = [
      for (final c in ctrl.creatures)
        if (q.isEmpty || c.displayName.toLowerCase().contains(q)) c,
    ];
    int cmp(CreatureInstance a, CreatureInstance b) {
      final r = switch (_sortKey) {
        'level' => a.level.compareTo(b.level),
        'name' => a.displayName.compareTo(b.displayName),
        _ => _powerOf(a).compareTo(_powerOf(b)),
      };
      return _descending ? -r : r;
    }

    list.sort(cmp);
    return list;
  }

  /// A roster tap: adds the monster, or takes it off the team again.
  void _tapRoster(CreatureInstance c) {
    final existingIndex = _picked.indexOf(c.id);
    setState(() {
      if (existingIndex != -1) {
        _picked.removeAt(existingIndex);
      } else if (_picked.length < CreaturesController().teamSizeCap) {
        _picked.add(c.id);
      } else {
        // Only as many seats as may fight right now (more come with the
        // battles won): the team is full.
        context.snack(
          'The team is full — take a monster off first.',
          error: true,
        );
      }
    });
  }


  /// Search and sort, in the title card like every other monster picker.
  Widget _headerPills() => Row(
    mainAxisSize: MainAxisSize.min,
    children: [
      SizedBox(
        height: 36,
        child: SearchPill(
          controller: _search,
          palette: PillPalette.cream,
          onChanged: (v) => setState(() => _query = v),
        ),
      ),
      const SizedBox(width: 8),
      SizedBox(
        height: 36,
        child: MenuPill<String>(
          palette: PillPalette.cream,
          icon: Icons.swap_vert,
          label: switch (_sortKey) {
            'level' => 'Level',
            'name' => 'Name',
            _ => 'Power',
          },
          engaged: _sortKey != null || !_descending,
          value: _sortKey ?? '',
          entries: const [
            MapEntry('', 'Power'),
            MapEntry('level', 'Level'),
            MapEntry('name', 'Name'),
          ],
          trailing: PixelIcon(
            _descending ? Icons.arrow_downward : Icons.arrow_upward,
            size: 14,
            color: UiPalette.accent,
          ),
          selectedTrailing: _descending ? '↓' : '↑',
          onSelected: (v) => setState(() {
            final picked = v.isEmpty ? null : v;
            if (picked == _sortKey) {
              _descending = !_descending;
            } else {
              _sortKey = picked;
              _descending = true;
            }
          }),
        ),
      ),
    ],
  );

  void _save() => Navigator.pop(context, _TeamDraft(_name.text, _picked));

  @override
  Widget build(BuildContext context) {
    final ctrl = CreaturesController();
    final cap = ctrl.teamSizeCap;
    // Built like every other monster picker (user 2026-12-05): search + sort
    // in the title card, then the stage filling the rest of the screen. The
    // team's own pieces — name, line-up, Save — are a slim band on top.
    return MenuScaffold(
      title: 'Edit ${_name.text}',
      trailing: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          _headerPills(),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const SizedBox(height: 10),
          Expanded(child: _stage(ctrl, cap)),
        ],
      ),
    );
  }

  /// The card stage (user 2026-11-11): the slot being filled (or the free
  /// one), the previewed monster, what the swap does to power, the roster as
  /// cards along the bottom. [pickerChooseButton] is still the only thing that
  /// adds, removes or swaps a member.
  Widget _stage(CreaturesController ctrl, int cap) {
    final c = _preview;
    List<Widget>? rows;
    Widget? action;
    if (c != null) {
      final at = _picked.indexOf(c.id);
      final picked = at >= 0;
      final overCap = picked && at >= cap;
      final (status, statusColor) = c.isKo
          ? ('K.O.', UiPalette.warn)
          : overCap
          ? ('Over cap', UiPalette.warn)
          : picked
          ? ('Seat ${at + 1}', UiPalette.better)
          : ('Not picked', UiPalette.textSoft);
      rows = [pickerPlateRow('Status', status, valueColor: statusColor)];
    }
    // Save sits where the Add button was (user 2026-12-05); a tap on a card
    // puts it on the team or takes it off again.
    action = pickerChooseButton(label: 'Save team', onTap: _save);
    _power = Map.identity();
    for (final m in ctrl.creatures) {
      _power[m] = totalPower(m);
    }
    final roster = _roster(ctrl);
    _rosterTop = roster.fold<int>(1, (m, x) {
      final p = _powerOf(x);
      return p > m ? p : m;
    });
    return PickerStage(
      combat: true,
      // Same frame and cards as the building's post screen (user 2026-12-05).
      showCurrent: false,
      tileWidth: 112,
      tileExtra: 14,
      currentLabel: '',
      cardAspect: CreatureCrewCard.width / CreatureCrewCard.height,
      current: null,
      preview: c == null ? null : _crewCard(c),
      previewCreature: c,
      plateTitle: c?.displayName,
      rows: rows,
      action: action,
      emptyText: 'No monsters.',
      tiles: [for (final m in roster) _stageTile(m, cap)],
      tileElements: [for (final m in roster) m.species?.element],
    );
  }

  /// One roster card: the monster, its power as a flag, ticked when it is in
  /// the team, dimmed when a swap is armed and it sits in another slot (a tap
  /// there is ignored, see [_tapRoster]). A tap only PREVIEWS it.
  /// The crew card the building screen uses, reading team power.
  Widget _crewCard(CreatureInstance c, {double u = 1}) {
    final p = _powerOf(c);
    return CreatureCrewCard(
      face: CreatureFace.of(c),
      name: c.displayName,
      figure: 'Lv ${c.level}',
      stat: p / _rosterTop,
      statLabel: '$p',
      u: u,
    );
  }

  Widget _stageTile(CreatureInstance c, int cap) {
    final at = _picked.indexOf(c.id);
    final picked = at >= 0;
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        pickerPreviewFrame(
          active: _preview?.id == c.id,
          child: Opacity(
            opacity: 1,
            child: Pressable(
              onTap: () {
                _tapRoster(c);
                setState(() => _preview = c);
              },
              child: LayoutBuilder(
                builder: (context, box) {
                  final u = box.maxWidth / CreatureCrewCard.width;
                  return SizedBox(
                    width: box.maxWidth,
                    height: CreatureCrewCard.height * u,
                    child: _crewCard(c, u: u),
                  );
                },
              ),
            ),
          ),
        ),
        SizedBox(
          height: 14,
          child: Center(
            child: Text(
              picked
                  ? (at >= cap ? 'Over cap' : 'Seat ${at + 1}')
                  : 'Not picked',
              maxLines: 1,
              style: Ui.dim(size: 10).copyWith(
                color: picked
                    ? (at >= cap ? UiPalette.warn : UiPalette.better)
                    : UiPalette.textSoft,
              ),
            ),
          ),
        ),
      ],
    );
  }
}
