import 'package:flutter/material.dart' hide Text;

import '../../core/theme/cream_kit.dart';
import '../../core/theme/voxel_icons.dart';
import '../common/widgets/filter_pills.dart';
import 'models/creature_instance.dart';
import 'services/creature_power.dart';
import 'widgets/creature_card.dart';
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
        _ => totalPower(a).compareTo(totalPower(b)),
      };
      return _descending ? -r : r;
    }

    list.sort(cmp);
    return list;
  }

  @override
  Widget build(BuildContext context) {
    final list = _filtered;
    final c = _preview;
    return MenuScaffold(
      title: widget.title,
      child: Padding(
        padding: const EdgeInsets.fromLTRB(0, 10, 0, 0),
        child: PickerStage(
          banner: widget.bannerText == null
              ? null
              : pickerBanner(widget.bannerLabel ?? '', widget.bannerText!),
          showCurrent: false,
          preview: c == null ? null : CreatureCard(creature: c, showHp: false),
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
          controls: Row(
            children: [
              Expanded(
                flex: 3,
                child: SearchPill(
                  controller: _search,
                  palette: PillPalette.cream,
                  onChanged: (v) => setState(() => _query = v),
                ),
              ),
              const SizedBox(width: 8),
              Expanded(flex: 2, child: _sortPill()),
            ],
          ),
          tiles: [for (final m in list) _tile(m)],
          tileElements: [for (final m in list) m.species?.element],
        ),
      ),
    );
  }

  Widget _tile(CreatureInstance c) => pickerPreviewFrame(
    active: _preview?.id == c.id,
    child: CreatureCard(
      creature: c,
      showHp: false,
      onTap: () => setState(() => _preview = c),
    ),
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
      color: CreamPalette.accent,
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
