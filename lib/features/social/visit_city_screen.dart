import '../../core/ui/friendly_error.dart';
import 'package:flutter/material.dart' hide Text;
import '../../core/theme/kit_inputs.dart';
import '../../core/theme/kit_buttons.dart';

import '../../core/theme/ui_kit.dart';
import '../../core/theme/ui_theme.dart';
import '../settlement/models/placed_building.dart';
import '../settlement/services/settlement_read_service.dart';
import '../settlement/sheets/building_info_popup.dart';
import '../settlement/widgets/visit_settlement_map.dart';
import 'widgets/social_kit.dart';
import '../../core/theme/voxel_kit.dart' show vr, blockBox;
import '../../core/ui/game_text.dart';

/// A friend's city, read-only (user 2026-09-19, Holz palette): the real map
/// fills the screen with a dark name plate at the top left — who, and their
/// rating — Challenge and Message at the top right next to the close button,
/// and a line at the bottom saying you can only look. Tapping a building opens
/// [showBuildingInfoPopup].
///
/// Pops with `true` when Message is tapped, so whoever opened this can take you
/// to the chat.
class VisitCityScreen extends StatefulWidget {
  final String friendUserId;
  final String friendName;

  /// "1240 · 12W 5L" — shown on the name plate when known.
  final String? record;

  /// Sends a challenge to this friend. Null hides the button.
  final Future<void> Function()? onChallenge;

  const VisitCityScreen({
    super.key,
    required this.friendUserId,
    required this.friendName,
    this.record,
    this.onChallenge,
  });

  @override
  State<VisitCityScreen> createState() => _VisitCityScreenState();
}

class _VisitCityScreenState extends State<VisitCityScreen> {
  final _svc = SettlementReadService();
  List<PlacedBuilding>? _buildings;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final settlement = await _svc.loadSettlement(widget.friendUserId);
      if (settlement == null) {
        if (!mounted) return;
        setState(
          () =>
              _error = "${widget.friendName} hasn't started a settlement yet.",
        );
        return;
      }
      final buildings = await _svc.loadBuildings(settlement.id);
      if (!mounted) return;
      setState(() => _buildings = buildings);
    } catch (e) {
      if (!mounted) return;
      setState(
        () => _error = friendlyError(
          e,
          where: 'VisitCity',
          action: 'Loading this city',
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    backgroundColor: UiPalette.groundBottom,
    body: Stack(
      children: [
        Positioned.fill(child: _body()),
        SafeArea(
          child: Padding(
            padding: const EdgeInsets.fromLTRB(10, 8, 10, 10),
            child: Column(
              children: [
                _topBar(),
                const Spacer(),
                if (_buildings != null) _hint(),
              ],
            ),
          ),
        ),
      ],
    ),
  );

  Widget _topBar() => Row(
    children: [
      // The plate gives way to the buttons on a small phone: a long name
      // pushed Message and ✕ off a 568 px screen (UI pass 2026-12-24).
      Expanded(
        child: Align(alignment: Alignment.centerLeft, child: _namePlate()),
      ),
      const SizedBox(width: 8),
      if (widget.onChallenge != null) ...[
        TileButton(
          'Challenge',
          icon: Icons.sports_martial_arts,
          height: 36,
          fontSize: 13,
          onTap: widget.onChallenge,
        ),
        const SizedBox(width: 8),
      ],
      TileButton(
        'Message',
        icon: Icons.chat_bubble_outline,
        height: 36,
        fontSize: 13,
        onTap: () => Navigator.pop(context, true),
      ),
      const SizedBox(width: 8),
      const KitCloseButton(),
    ],
  );

  Widget _namePlate() => Container(
    height: 46,
    padding: const EdgeInsets.fromLTRB(8, 0, 16, 0),
    decoration: blockBox(
      borderRadius: vr(14),
      gradient: const LinearGradient(
        begin: Alignment.topCenter,
        end: Alignment.bottomCenter,
        colors: [UiPalette.groundTop, UiPalette.groundBottom],
      ),
      boxShadow: const [
        BoxShadow(color: Color(0x6B000000), offset: Offset(0, 3)),
      ],
    ),
    child: Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        SocialAvatar(widget.friendName, size: 32),
        const SizedBox(width: 10),
        Flexible(
          child: Text(
            "${widget.friendName}'s city",
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: Ui.title(size: 15).copyWith(color: UiPalette.text),
          ),
        ),
        if (widget.record != null) ...[
          const SizedBox(width: 10),
          Flexible(
            child: Text(
              'Rating ${widget.record}',
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: Ui.dim(size: 11).copyWith(color: UiPalette.textFaint),
            ),
          ),
        ],
      ],
    ),
  );

  Widget _hint() => IgnorePointer(
    child: Container(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
      decoration: blockBox(
        color: const Color(0xD10B252A),
        borderRadius: vr(12),
      ),
      child: Text(
        "Tap a building to look inside · visitors can't change anything",
        style: Ui.label(size: 11.5).copyWith(color: UiPalette.text),
      ),
    ),
  );

  Widget _body() {
    if (_error != null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Text(
            _error!,
            textAlign: TextAlign.center,
            style: Ui.label().copyWith(color: UiPalette.text),
          ),
        ),
      );
    }
    final buildings = _buildings;
    if (buildings == null) {
      return Center(child: KitSpinner());
    }
    return VisitSettlementMap(
      buildings: buildings,
      onTapBuilding: (building, def) =>
          showBuildingInfoPopup(context, building, def),
    );
  }
}
