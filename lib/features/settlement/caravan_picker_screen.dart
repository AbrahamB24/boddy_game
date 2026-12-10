import 'package:flutter/material.dart' hide Text;

import '../../core/theme/ui_kit.dart';
import '../../core/theme/ui_theme.dart';
import '../common/widgets/filter_pills.dart';
import '../creatures/models/creature_enums.dart';
import '../creatures/models/creature_instance.dart';
import '../creatures/services/creatures_controller.dart';
import '../creatures/widgets/creature_family.dart';
import '../../core/ui/pressable.dart';
import '../creatures/widgets/picker_detail_panel.dart';
import '../creatures/widgets/picker_stage.dart';
import '../../core/ui/game_text.dart';

/// Filling ONE PLACE in the Market's caravan — the egg picker's twin (the
/// Hatchery fills its slot from a SCREEN, not a popup, and the Market follows
/// the Hatchery).
///
/// It began as a `CheckboxListTile` list in a bottom sheet, then as a
/// multi-select grid with a Done button. Both asked you to build the whole
/// party in one go: to change a single hauler you rebuilt all of it.
///
/// Since 2026-07-27 the Market shows one place per seat the caravan has ("ich
/// möchte oben jeweils ein + … für jeden Platz, … so dass ich die Monster
/// einzeln hinzufügen kann"), so this answers exactly one of them: TAP A TILE
/// AND YOU ARE BACK. No selection state, no Done — the tap is the answer.
///
/// Pops with the chosen monster (as a one-element list, which is what the
/// caller appends), or with null when you back out.
class CaravanPickerScreen extends StatefulWidget {
  /// Who is already loaded. Shown with a check and not pickable again — they
  /// are part of the caravan you are looking at, and hiding them would make the
  /// grid reshuffle under your finger every time you filled a place.
  final List<CreatureInstance> selected;

  const CaravanPickerScreen({super.key, this.selected = const []});

  @override
  State<CaravanPickerScreen> createState() => _CaravanPickerScreenState();
}

class _CaravanPickerScreenState extends State<CaravanPickerScreen> {
  static final Color _inkSoft = UiPalette.textSoft;

  /// Room UNDER a tile for its carry/speed line, on top of the tile's own
  /// height. See the grid's comment: a caption must not cost tile.

  static final PillPalette _pills = PillPalette.cream;

  final _creatures = CreaturesController();
  final _search = TextEditingController();

  String _query = '';

  /// Which stat the list is ranked by. Carry first: it is the stat that decides
  /// whether a trade is worth sending at all.
  CreatureStat _sortStat = CreatureStat.carry;

  /// Tapping a tile only PREVIEWS it here (user 2026-10-05, "Konzept 4") —
  /// the detail panel's own button is what actually loads it.
  CreatureInstance? _preview;

  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }


  /// Already in the caravan — shown, but not pickable twice.
  bool _loaded(CreatureInstance c) => widget.selected.any((p) => p.id == c.id);

  List<CreatureInstance> get _options {
    final q = _query.trim().toLowerCase();
    final list = [
      for (final c in _creatures.availableForExpedition())
        if (q.isEmpty || c.displayName.toLowerCase().contains(q)) c,
    ];
    // Best first — a hauler is picked on one number, and scrolling for it is
    // the job the sort exists to save.
    list.sort(
      (a, b) => b.statValue(_sortStat).compareTo(a.statValue(_sortStat)),
    );
    return list;
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: _creatures,
    builder: (context, _) {
      final options = _options;
      return MenuScaffold(
        title: 'Add a hauler',
        // How full the caravan is — the cap grows with the linear path, so it
        // is worth seeing while you pick rather than discovering when a place
        // stops appearing.
        // Search and sort in the header (user 2026-12-05).
        trailing: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            SizedBox(height: 36, child: _searchPill()),
            const SizedBox(width: 8),
            SizedBox(height: 36, child: _sortPill()),
          ],
        ),
        // No card of its own any more (user 2026-09-30, "hier und
        // andernorts sind noch die alten Kästchen vorhanden") —
        // MenuScaffold is already the one card on screen.
        child: Padding(
          padding: const EdgeInsets.fromLTRB(0, 10, 0, 0),
          child: _stage(options),
        ),
      );
    },
  );

  /// One candidate: the Monsters-screen tile, with THE TWO STATS THAT MATTER
  /// HERE under it — 🏋 carry decides how much fits, 🥾 speed how long the trip
  /// takes. No XP arc and no HP bar: a hauler is picked on those two, and
  /// neither its level progress nor its wounds are part of that. A tap only
  /// PREVIEWS it in [_detail] now (user 2026-10-05, "Konzept 4") — the panel's
  /// own button is what actually loads it.
  /// The building screen's crew card, reading carry (what decides a hauler).
  /// The best carry among [_options], summed once per [_stage] build (perf
  /// 2026-12-09: every card re-filtered, re-sorted and re-summed the list).
  int? _topMemo;

  Widget _crewCard(CreatureInstance c, {double u = 1}) {
    final top = _topMemo ??= _options.fold<int>(1, (m, x) {
      final v = x.statValue(CreatureStat.carry);
      return v > m ? v : m;
    });
    final v = c.statValue(CreatureStat.carry);
    return CreatureCrewCard(
      face: CreatureFace.of(c),
      name: c.displayName,
      figure: 'Lv ${c.level}',
      stat: v / top,
      statLabel: '$v',
      statIcon: CreatureStat.carry.iconKey,
      u: u,
    );
  }

  Widget _tile(CreatureInstance c) {
    final loaded = _loaded(c);
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        pickerPreviewFrame(
          active: _preview?.id == c.id,
          child: Opacity(
            opacity: loaded ? 0.4 : 1,
            child: Pressable(
              onTap: loaded ? null : () => setState(() => _preview = c),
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
              loaded ? 'Loaded' : 'Free',
              maxLines: 1,
              style: Ui.dim(size: 10).copyWith(
                color: loaded ? _inkSoft : UiPalette.better,
              ),
            ),
          ),
        ),
      ],
    );
  }

  /// The card stage (user 2026-11-11): the hauler's card, what it carries and
  /// how fast it goes, every free monster as a card along the bottom.
  Widget _stage(List<CreatureInstance> options) {
    final c = _preview;
    final loaded = c != null && _loaded(c);
    _topMemo = null; // summed again once for this build, see [_crewCard]
    return PickerStage(
      gridTopBleed: 10,
      showCurrent: false,
      tileWidth: 112,
      currentLabel: '',
      cardAspect: CreatureCrewCard.width / CreatureCrewCard.height,
      preview: c == null ? null : _crewCard(c),
      previewCreature: c,
      tileElements: [for (final o in options) o.species?.element],
      plateTitle: c?.displayName,
      rows: c == null
          ? null
          : [
              pickerPlateRow('Carry', '${c.statValue(CreatureStat.carry)}'),
              pickerPlateRow('Speed', '${c.statValue(CreatureStat.speed)}'),
            ],
      action: c == null
          ? null
          : pickerChooseButton(
              label: loaded ? 'Already loaded' : 'Add this hauler',
              onTap: loaded ? null : () => Navigator.pop(context, [c]),
            ),
      tileExtra: 14,
      emptyText: _query.isEmpty
          ? 'Nobody is free to travel.'
          : 'No monster matches.',
      tiles: [for (final c in options) _tile(c)],
    );
  }

  Widget _searchPill() => SearchPill(
    controller: _search,
    onChanged: (v) => setState(() => _query = v),
    palette: _pills,
  );

  /// Rank by carry or by speed — the two ends of the same decision (more cargo
  /// per trip, or more trips). Power and level are deliberately not offered:
  /// neither moves a number on the Market.
  Widget _sortPill() => MenuPill<String>(
    palette: _pills,
    icon: Icons.swap_vert,
    label: _sortStat.label,
    engaged: _sortStat != CreatureStat.carry,
    value: _sortStat.name,
    entries: const [MapEntry('carry', 'Carry'), MapEntry('speed', 'Speed')],
    onSelected: (v) =>
        setState(() => _sortStat = CreatureStat.values.byName(v)),
  );

}
