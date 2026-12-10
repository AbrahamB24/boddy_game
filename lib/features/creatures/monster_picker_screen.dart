import 'package:flutter/material.dart' hide Text;

import '../../core/theme/ui_kit.dart';
import '../../core/theme/voxel_icons.dart';
import '../common/widgets/filter_pills.dart';
import 'models/creature_instance.dart';
import 'services/creature_power.dart';
import '../../core/ui/pressable.dart';
import 'widgets/creature_family.dart';
import 'widgets/picker_detail_panel.dart';
import 'widgets/picker_stage.dart';

/// Pick ONE of your monsters on a full screen (user 2026-11-18: the shared
/// picker also where an overlay used to ask — the guild board, the lair's
/// trainer). The same [PickerStage] every seat picker uses: type rail, cards,
/// the sidebar, a gold button. Pops with the chosen monster, or null when you
/// back out.
class MonsterPickerScreen extends StatefulWidget {
  final String title;
  final List<CreatureInstance> options;

  /// The gold button's label.
  final String actionLabel;

  /// Shown above the grid, e.g. what the pick is for.
  final String? bannerLabel;
  final String? bannerText;

  /// Extra sidebar lines for the previewed monster (what THIS pick is judged
  /// on); null = just the generic ones.
  final List<Widget> Function(CreatureInstance c)? rowsFor;

  final String emptyText;

  const MonsterPickerScreen({
    super.key,
    required this.title,
    required this.options,
    this.actionLabel = 'Choose',
    this.bannerLabel,
    this.bannerText,
    this.rowsFor,
    this.emptyText = 'None of your monsters fit.',
  });

  @override
  State<MonsterPickerScreen> createState() => _MonsterPickerScreenState();
}

class _MonsterPickerScreenState extends State<MonsterPickerScreen> {
  final _search = TextEditingController();
  String _query = '';
  String? _sortKey; // null = power
  bool _descending = true;
  CreatureInstance? _preview;

  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }

  /// Power of every option and the best of them, summed ONCE per build (perf
  /// 2026-12-09): the sort and every card used to re-sum all options, which
  /// is O(n²) [totalPower] calls on each tap.
  Map<CreatureInstance, int> _power = Map.identity();
  int _top = 1;

  int _powerOf(CreatureInstance c) => _power[c] ?? totalPower(c);

  void _sumPower() {
    _power = Map.identity();
    var top = 1;
    for (final c in widget.options) {
      final p = totalPower(c);
      _power[c] = p;
      if (p > top) top = p;
    }
    _top = top;
  }

  List<CreatureInstance> get _filtered {
    final q = _query.trim().toLowerCase();
    final list = [
      for (final c in widget.options)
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

  @override
  Widget build(BuildContext context) {
    _sumPower();
    final list = _filtered;
    final c = _preview;
    return MenuScaffold(
      title: widget.title,
      // Search and sort in the header (user 2026-12-05).
      trailing: Row(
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
          SizedBox(height: 36, child: _sortPill()),
        ],
      ),
      child: Padding(
        padding: const EdgeInsets.fromLTRB(0, 10, 0, 0),
        child: PickerStage(
          gridTopBleed: 10,
          tileWidth: 112,
          tileExtra: 14,
          cardAspect: CreatureCrewCard.width / CreatureCrewCard.height,
          showCurrent: false,
          preview: c == null ? null : _crewCard(c),
          previewCreature: c,
          plateTitle: c?.displayName,
          rows: c == null || widget.rowsFor == null ? null : widget.rowsFor!(c),
          action: c == null
              ? null
              : pickerChooseButton(
                  label: widget.actionLabel,
                  onTap: () => Navigator.pop(context, c),
                ),
          emptyText: widget.emptyText,
          tiles: [for (final m in list) _tile(m)],
          tileElements: [for (final m in list) m.species?.element],
        ),
      ),
    );
  }

  /// The building screen's crew card, reading power.
  Widget _crewCard(CreatureInstance c, {double u = 1}) {
    final p = _powerOf(c);
    return CreatureCrewCard(
      face: CreatureFace.of(c),
      name: c.displayName,
      figure: 'Lv ${c.level}',
      stat: p / _top,
      statLabel: '$p',
      u: u,
    );
  }

  Widget _tile(CreatureInstance c) => Column(
    mainAxisSize: MainAxisSize.min,
    children: [
      pickerPreviewFrame(
        active: _preview?.id == c.id,
        child: Pressable(
          onTap: () => setState(() => _preview = c),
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
      const SizedBox(height: 14),
    ],
  );

  Widget _sortPill() => MenuPill<String>(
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
  );
}
