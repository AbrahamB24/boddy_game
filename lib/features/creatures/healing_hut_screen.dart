import 'dart:async';
import '../../core/theme/kit_buttons.dart';
import '../guild/guild_help.dart';

import 'package:flutter/material.dart' hide Text;

import '../../core/theme/ui_kit.dart';
import '../../core/theme/ui_theme.dart';
import '../../core/ui/ambience_director.dart';
import '../../core/ui/feel.dart';
import '../../core/ui/snack.dart';
import '../onboarding/intro_flow.dart';
import '../onboarding/intro_spotlight.dart';
import '../settlement/data/goods_definitions.dart';
import '../settlement/settlement_controller.dart';
import '../common/widgets/filter_pills.dart';
import 'models/creature_instance.dart';
import 'models/species_def.dart';
import 'services/creatures_controller.dart';
import 'services/healing_cost.dart';
import 'widgets/creature_family.dart';
import 'widgets/slot_kit.dart';
import 'widgets/trading_card.dart';
import '../common/widgets/recess_bar.dart';
import '../../core/theme/voxel_kit.dart' show vr, blockBox;
import '../../core/ui/game_text.dart';

/// The Healing Hut (user 2026-09-20, "Variante 2, Slot-Karten").
///
/// The places on top: every bed as a big card (the patient, a bar, the time
/// left, and a gold button to finish it now), free beds dashed, and the line as
/// small chips beside them. Under them everyone still hurt, as tiles with one
/// button each — worst off first — and "Heal all" at the head of that grid.
///
/// The rules are unchanged: the hut treats [SettlementController.healCapacity]
/// at once, the rest stand in a line capped by `healQueue`, and each pays its own
/// bill the moment its treatment actually starts.
class HealingHutScreen extends StatefulWidget {
  const HealingHutScreen({super.key});

  @override
  State<HealingHutScreen> createState() => _HealingHutScreenState();
}

class _HealingHutScreenState extends State<HealingHutScreen> {
  final _creatures = CreaturesController();
  final _ctrl = SettlementController();
  Timer? _ticker;

  /// The action in flight, or null.
  String? _busy;

  // Header search + species filter for the wounded cards (user 2026-12-06).
  final _search = TextEditingController();
  String _query = '';
  String? _filterSpecies;

  @override
  void initState() {
    super.initState();
    // The hospital's own quiet loop (a pot bubbling, soft chimes) while this screen is open.
    AmbienceDirector.enterHospital();
    // Tutorial safety net: the step's "Heal" must be payable even on an
    // account that never received its jumpstart fish (see
    // SettlementController.ensureTutorialHealGoods).
    if (_isHealTutorial) {
      WidgetsBinding.instance.addPostFrameCallback(
        (_) => unawaited(_ctrl.ensureTutorialHealGoods()),
      );
    }
    // Live countdowns; it also finishes a treatment that ran out while you were
    // standing here, pulls the next one in, and trims a line standing beyond
    // its capacity — so the page ticks whenever EITHER list has anybody in it.
    _ticker = Timer.periodic(const Duration(seconds: 1), (_) {
      if (!mounted) return;
      if (_creatures.healingCreatures.isEmpty && _creatures.healQueue.isEmpty) {
        return;
      }
      final before = {
        for (final c in _creatures.healingCreatures) c.id: c.isKo,
      };
      _creatures.resolveFinishedHeals();
      final after = {for (final c in _creatures.healingCreatures) c.id};
      final done = before.entries.where((e) => !after.contains(e.key)).toList();
      if (done.isNotEmpty) {
        // Someone is well again; someone who was K.O. gets the longer, warmer one.
        Feel.sfx(
          done.any((e) => e.value) ? Sfx.hospitalRevive : Sfx.hospitalDone,
          haptic: FeelHaptic.medium,
        );
      }
      setState(() {});
    });
  }

  @override
  void dispose() {
    AmbienceDirector.leaveHospital();
    _ticker?.cancel();
    _search.dispose();
    super.dispose();
  }

  List<CreatureInstance> get _inTreatment => _creatures.healingCreatures;

  /// Who is standing in line, in line order (migration 0029).
  List<CreatureInstance> get _queued => _creatures.healQueue;

  /// The wounded who are neither being treated nor queued, worst off first —
  /// the order the hut itself uses when a cap forces the choice, so the grid
  /// reads as "who needs it most".
  List<CreatureInstance> get _waiting {
    final list = _creatures.hurtCreatures
        .where((c) => !c.isHealing && !c.isQueuedForHealing)
        .toList();
    list.sort((a, b) {
      if (a.isKo != b.isKo) return a.isKo ? -1 : 1;
      return (b.maxHp - b.hp).compareTo(a.maxHp - a.hp);
    });
    return list;
  }

  /// What treating [c] alone costs, in the goods its own era is billed in.
  /// Capped at what you hold while every monster is down (the emergency rule,
  /// see [isStrandedRoster]) — so the tile can never be a dead button then.
  Map<String, double> _costOf(CreatureInstance c) => healCost(
    [c],
    _ctrl.resources?.asMap ?? const {},
    costMult: 1 - _ctrl.healReduction('cost'),
    stranded: _creatures.isStranded,
  );

  /// Whether [c]'s bill is the emergency one — every monster down and the
  /// normal price more than you hold.
  bool _isEmergency(CreatureInstance c) {
    if (!_creatures.isStranded) return false;
    final stock = _ctrl.resources?.asMap ?? const <String, double>{};
    return !canAfford(
      healCost([c], stock, costMult: 1 - _ctrl.healReduction('cost')),
      stock,
    );
  }

  /// How long [c] will be out — the base wound time cut by the hut's healers.
  Duration _durationOf(CreatureInstance c) =>
      healDuration(c) *
      (1 - _ctrl.healReduction('speed')) *
      jumpstartTimeScale(_ctrl.introStep.isActive);

  /// Free treatment slots, or null when the hut has no cap authored.
  int? get _freeSlots {
    final cap = _creatures.treatmentCapacity;
    return cap == null ? null : cap - _inTreatment.length;
  }

  /// Free places in the line, or null when the waiting room is uncapped.
  int? get _freeQueue => _creatures.freeHealQueueSlots;

  static String _goodsLabel(Map<String, double> cost) => cost.entries
      .map((e) => '${kGoodsDefs[e.key]?.emoji ?? e.key} ${e.value.toInt()}')
      .join(' ');

  static String _fmt(Duration d) {
    final h = d.inHours;
    final m = d.inMinutes % 60;
    final s = d.inSeconds % 60;
    if (h > 0) return '${h}h ${m}m';
    if (m > 0) return '${m}m ${s}s';
    return '${s}s';
  }

  Future<void> _run(String key, Future<String?> Function() action) async {
    setState(() => _busy = key);
    final before = {for (final c in _creatures.healingCreatures) c.id};
    final err = await action();
    if (!mounted) return;
    setState(() => _busy = null);
    if (err != null) {
      Feel.deny();
      context.snack(err, error: true);
    } else {
      final after = {for (final c in _creatures.healingCreatures) c.id};
      if (after.difference(before).isNotEmpty) {
        Feel.sfx(
          Sfx.hospitalStart,
          volume: 0.9,
          haptic: FeelHaptic.light,
        ); // a treatment begins
      } else if (before.difference(after).isNotEmpty) {
        Feel.sfx(
          Sfx.hospitalDone,
          haptic: FeelHaptic.medium,
        ); // bought out with gold
      }
    }
  }

  /// The tutorial's own step for this screen (user 2026-09-30: "Nur Healing
  /// Button anwählbar, sonst alles ausgegraut" — only the one wounded
  /// starter's Heal button is lit; Heal All, the free beds and the skip-
  /// with-gold pills are all dead until it is tapped). Only ever true while
  /// the starter is still hurt, which — this being right after the
  /// tutorial's first and only fight so far — is also the only creature
  /// [_waiting] can contain.
  bool get _isHealTutorial => _ctrl.introStep == IntroStep.healStarter;

  /// Saw the heal step on this screen — once it is over (the starter is
  /// mended) the screen leaves by itself instead of stranding the player on an
  /// undimmed, unguided bed list (pro pass 2026-11-25).
  bool _sawHealTutorial = false;

  // ── The page ──────────────────────────────────────────────────────────
  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: Listenable.merge([_creatures, _ctrl]),
    builder: (context, _) {
      if (_isHealTutorial) _sawHealTutorial = true;
      if (_sawHealTutorial && !_isHealTutorial) {
        _sawHealTutorial = false;
        WidgetsBinding.instance.addPostFrameCallback((_) {
          if (mounted) Navigator.of(context).maybePop();
        });
      }
      final treating = _inTreatment;
      final queued = _queued;
      final waiting = _waiting;
      final cap = _ctrl.healCapacity;
      final qCap = _ctrl.healQueueCapacity;
      final tutorialWaiting = _isHealTutorial && waiting.isNotEmpty;
      // Once the tap on Heal moves the starter out of [_waiting] and into
      // [_inTreatment] (user 2026-09-30: "Sobald das Monster angewählt
      // wird, kommt es nach oben und erneut soll ich es mit Gold
      // beschleunigen") — the bed card's own skip-with-gold pill is the
      // exact same "Finish now" mechanic the construction site taught, so
      // this just points at it rather than inventing a second one.
      final tutorialTreating = _isHealTutorial && treating.isNotEmpty;
      // On a short screen the wounded tile sits below the fold — bring the lit
      // control into view (pro pass 2026-11-26).
      if (tutorialWaiting || tutorialTreating) {
        final anchor = tutorialWaiting ? 'healinghut-heal' : 'healinghut-skip';
        WidgetsBinding.instance.addPostFrameCallback((_) {
          final c = IntroSpotlightAnchors.of(anchor).currentContext;
          if (c != null && c.mounted) {
            Scrollable.ensureVisible(
              c,
              duration: const Duration(milliseconds: 250),
              alignment: 0.5,
            );
          }
        });
      }
      return Stack(
        children: [
          MenuScaffold(
            title: 'Hospital',
            trailing: _filters(waiting),
            child: _body(
              treating,
              queued,
              waiting,
              cap,
              qCap,
              tutorialWaiting,
              tutorialTreating,
            ),
          ),
          // Sibling of MenuScaffold, not nested in its `child` (same fix as
          // battle_prep_screen.dart's tutorial overlays, user 2026-10-01:
          // "hier auch" — nested, the dim only reached MenuScaffold's
          // content slot, leaving the "Healing Hut" title/readout header and
          // its hairline undimmed). Healing always costs resources (user
          // 2026-09-30: "erklären, dass Healing immer Ressourcen
          // verbraucht") — named here rather than only in the intro card,
          // right where the cost (see [_tile]'s own note line) is on screen
          // to point at.
          if (tutorialWaiting)
            const IntroSpotlightOverlay(
              anchorName: 'healinghut-heal',
              hint: 'Tap Heal. The cost is shown on the tile.',
            ),
          if (!tutorialWaiting && tutorialTreating)
            const IntroSpotlightOverlay(
              anchorName: 'healinghut-skip',
              hint: 'Same trick again: gold finishes the treatment now.',
            ),
        ],
      );
    },
  );

  Widget _filters(List<CreatureInstance> all) {
    final ids = <String>{for (final c in all) c.speciesId}.toList()
      ..sort(
        (a, b) =>
            (kSpeciesDefs[a]?.name ?? a).compareTo(kSpeciesDefs[b]?.name ?? b),
      );
    final chosen = ids.contains(_filterSpecies) ? _filterSpecies : null;
    return Row(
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
            icon: Icons.filter_alt_outlined,
            label: chosen == null
                ? 'All monsters'
                : (kSpeciesDefs[chosen]?.name ?? chosen),
            engaged: chosen != null,
            value: chosen ?? '',
            entries: [
              const MapEntry('', 'All monsters'),
              for (final id in ids) MapEntry(id, kSpeciesDefs[id]?.name ?? id),
            ],
            onSelected: (v) =>
                setState(() => _filterSpecies = v.isEmpty ? null : v),
          ),
        ),
      ],
    );
  }

  List<CreatureInstance> _shown(List<CreatureInstance> waiting) {
    final q = _query.trim().toLowerCase();
    return [
      for (final c in waiting)
        if ((_filterSpecies == null || c.speciesId == _filterSpecies) &&
            (q.isEmpty || c.displayName.toLowerCase().contains(q)))
          c,
    ];
  }

  // ── The page body ─────────────────────────────────────────────────────
  // The wounded as trading cards on top (user 2026-12-06), those in treatment
  // as smaller trading cards below.

  // Low enough that the whole page fits without scrolling on a phone.
  // 285 (UI pass 2026-12-24, was 330): the least at which a wounded card
  // (90 px) + its foot, the label and the bed strip still fit — at 330 a
  // 568x320 phone hid the whole bed strip below the fold.
  static const double _kMinHeight = 285;
  static const double _cardAspect = 0.7;

  Widget _body(
    List<CreatureInstance> treating,
    List<CreatureInstance> queued,
    List<CreatureInstance> waiting,
    int? cap,
    int? qCap,
    bool tutorialWaiting,
    bool tutorialTreating,
  ) => LayoutBuilder(
    builder: (context, box) {
      final freeBeds = _freeBedCount(cap, treating.length, waiting.isNotEmpty);
      final content = Padding(
        padding: const EdgeInsets.only(bottom: 6),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Expanded(
              child: _woundedZone(waiting, tutorialWaiting, treating, queued),
            ),
            const SizedBox(height: 8),
            zoneBox(
              padding: const EdgeInsets.fromLTRB(12, 6, 12, 6),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Expanded(
                    child: SizedBox(
                      height: _bedH,
                      child: SingleChildScrollView(
                        scrollDirection: Axis.horizontal,
                        child: Row(
                          children: [
                            for (var i = 0; i < treating.length; i++) ...[
                              if (i > 0) const SizedBox(width: 8),
                              tutorialTreating && i == 0
                                  ? KeyedSubtree(
                                      key: IntroSpotlightAnchors.of(
                                        'healinghut-skip',
                                      ),
                                      child: _bedCard(treating[i]),
                                    )
                                  : _bedCard(treating[i]),
                            ],
                            for (var i = 0; i < freeBeds; i++) ...[
                              if (treating.isNotEmpty || i > 0)
                                const SizedBox(width: 8),
                              _freeBed(),
                            ],
                          ],
                        ),
                      ),
                    ),
                  ),
                  Container(
                    width: 1,
                    height: _bedH,
                    margin: const EdgeInsets.symmetric(horizontal: 12),
                    color: UiPalette.tan.withValues(alpha: 0.4),
                  ),
                  SizedBox(
                    width: 190,
                    height: _bedH,
                    child: _line(queued, qCap),
                  ),
                ],
              ),
            ),
          ],
        ),
      );
      return box.maxHeight < _kMinHeight
          ? SingleChildScrollView(
              child: SizedBox(height: _kMinHeight, child: content),
            )
          : content;
    },
  );

  Widget _woundedZone(
    List<CreatureInstance> waiting,
    bool tutorialWaiting,
    List<CreatureInstance> treating,
    List<CreatureInstance> queued,
  ) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      sectionLabel(
        'Wounded · ${waiting.length}',
        trailing: waiting.isEmpty ? null : _healAll(waiting),
      ),
      const SizedBox(height: 8),
      Expanded(
        child: waiting.isNotEmpty && _shown(waiting).isEmpty
            ? Center(
                child: slotEmptyNote(
                  'Nobody matches.',
                  'Clear the search or the filter.',
                ),
              )
            : waiting.isEmpty
            ? Center(
                child: slotEmptyNote(
                  treating.isEmpty && queued.isEmpty
                      ? 'Everyone is at full health.'
                      : 'Everyone hurt is in the hut or in line.',
                  'Wounded monsters turn up here after a fight.',
                ),
              )
            : LayoutBuilder(
                builder: (context, box) {
                  // Under the card: cost/time line, gap, button.
                  final shown = _shown(waiting);
                  const foot = 68.0;
                  final cardH = (box.maxHeight - foot).clamp(90.0, 230.0);
                  final cardW = cardH * _cardAspect;
                  return SingleChildScrollView(
                    scrollDirection: Axis.horizontal,
                    child: Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        for (var i = 0; i < shown.length; i++) ...[
                          if (i > 0) const SizedBox(width: 10),
                          tutorialWaiting && i == 0
                              ? KeyedSubtree(
                                  key: IntroSpotlightAnchors.of(
                                    'healinghut-heal',
                                  ),
                                  child: _woundedCard(shown[i], cardW, cardH),
                                )
                              : _woundedCard(shown[i], cardW, cardH),
                        ],
                      ],
                    ),
                  );
                },
              ),
      ),
    ],
  );

  // ── The beds ──────────────────────────────────────────────────────────

  static const double _bedH = 66;
  static const double _bedW = 170;

  Widget _bedCard(CreatureInstance c) {
    final total = _durationOf(c);
    final left = c.healingRemaining;
    final progress = total.inMilliseconds <= 0
        ? 1.0
        : (1 - left.inMilliseconds / total.inMilliseconds).clamp(0.0, 1.0);
    final skip = _creatures.healSkipCost(c);
    final key = 'skip_${c.id}';
    return SizedBox(
      width: _bedW,
      height: _bedH,
      child: Row(
        children: [
          SizedBox(
            width: _bedH * _cardAspect,
            height: _bedH,
            child: TradingCard(c, showHp: false),
          ),
          const SizedBox(width: 8),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Text(
                  _fmt(left),
                  style: TextStyle(fontSize: 13, color: UiPalette.accent),
                ),
                const SizedBox(height: 4),
                RecessBar(value: progress, color: UiPalette.gold, height: 8),
                const SizedBox(height: 6),
                // Finish it now for gold — the same buy-out the build queue
                // and the Hatchery offer, priced on the REAL time left.
                FittedBox(
                  fit: BoxFit.scaleDown,
                  alignment: Alignment.centerLeft,
                  child: Row(
                    children: [
                      GuildHelpButton(
                        compact: true,
                        kind: GuildHelpKind.heal,
                        target: c.id,
                        label: c.displayName,
                        endsAt: c.healingUntil ?? DateTime.now(),
                      ),
                      if (skip > 0) ...[
                        const SizedBox(width: 4),
                        SlotPill(
                          '🪙 $skip',
                          gold: true,
                          onTap: _busy == key || _ctrl.gold < skip
                              ? null
                              : () => _run(
                                  key,
                                  () => _creatures.skipHealWithGold(c),
                                ),
                        ),
                      ],
                    ],
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  int _freeBedCount(int? cap, int used, bool anyWaiting) =>
      // No cap authored = no ceiling: one open bed shows while somebody waits.
      cap == null ? (anyWaiting ? 1 : 0) : (cap - used).clamp(0, 99);

  Widget _freeBed() => SizedBox(
    width: _bedW,
    height: _bedH,
    child: CustomPaint(
      painter: const DashedRRectPainter(color: UiPalette.goldDeep, radius: 12),
      child: Container(
        alignment: Alignment.center,
        decoration: blockBox(
          color: UiPalette.gold.withValues(alpha: 0.16),
          borderRadius: vr(12),
        ),
        child: Text(
          'Free',
          style: TextStyle(fontSize: 12, color: UiPalette.goldInk),
        ),
      ),
    ),
  );

  Widget _line(List<CreatureInstance> queued, int? qCap) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      slotLineHeading(
        'In line',
        qCap == null ? '${queued.length}' : '${queued.length}/$qCap',
      ),
      if (queued.isEmpty)
        Text(
          'Nobody is waiting.',
          style: Ui.dim(size: 11).copyWith(color: UiPalette.textFaint),
        )
      else
        Expanded(
          child: SingleChildScrollView(
            child: Wrap(
              spacing: 6,
              runSpacing: 6,
              children: [
                for (final c in queued)
                  SlotChip(
                    avatar: CreatureAvatar.of(c, size: 22, showHp: false),
                    name: c.displayName,
                    onRemove: _busy == 'unqueue_${c.id}'
                        ? null
                        : () async {
                            setState(() => _busy = 'unqueue_${c.id}');
                            await _creatures.unqueueHealing(c);
                            if (mounted) setState(() => _busy = null);
                          },
                  ),
              ],
            ),
          ),
        ),
    ],
  );

  // ── Everyone hurt ─────────────────────────────────────────────────────

  Widget _woundedCard(CreatureInstance c, double cardW, double cardH) {
    final key = 'heal_${c.id}';
    final cost = _costOf(c);
    final affordable = canAfford(cost, _ctrl.resources?.asMap ?? const {});
    final slots = _freeSlots;
    // FULL IS NOT A REFUSAL — it means "join the line". The bill is only checked
    // for a treatment that starts NOW; a queued monster pays when its slot comes
    // up, so a bare purse must not stop it getting in line.
    final queueing = slots != null && slots <= 0;
    final lineFull = queueing && (_freeQueue ?? 1) <= 0;
    final live = _busy == null && !lineFull && (queueing || affordable);
    final width = cardW < 96 ? 96.0 : cardW;
    // What it costs and how long it takes, under the card, so a row of them
    // lines up into figures you can compare.
    final note = _isEmergency(c)
        ? 'Emergency${cost.isEmpty ? '' : ': ${_goodsLabel(cost)}'} · ⏱ ${_fmt(_durationOf(c))}'
        : '${_goodsLabel(cost)} · ⏱ ${_fmt(_durationOf(c))}';
    return SizedBox(
      width: width,
      child: Column(
        children: [
          SizedBox(
            width: cardW,
            height: cardH,
            child: TradingCard(c, showHp: true),
          ),
          const SizedBox(height: 4),
          FittedBox(
            fit: BoxFit.scaleDown,
            child: Text(
              note,
              maxLines: 1,
              style: TextStyle(
                fontSize: 10,
                color: !affordable && !queueing
                    ? UiPalette.warn
                    : UiPalette.textSoft,
              ),
            ),
          ),
          const SizedBox(height: 4),
          GoldButton(
            lineFull
                ? 'Full'
                : queueing
                ? 'Line up'
                : 'Heal',
            height: 24,
            fontSize: 11,
            padding: EdgeInsets.zero,
            onTap: live
                ? () => _run(key, () => _creatures.queueForHealing(c))
                : null,
          ),
        ],
      ),
    );
  }

  /// Everyone still wounded, in one move — the shortcut for the case the hut
  /// exists for: you just lost a fight and the whole party is bleeding.
  Widget _healAll(List<CreatureInstance> waiting) {
    final cost = _creatures.healAllCost;
    final slots = _freeSlots;
    // How many the hut can actually take right now: its free slots plus the
    // free places in the line. Null on either side means unlimited there.
    final room = slots == null || _freeQueue == null
        ? waiting.length
        : slots + _freeQueue!;
    final takes = room < waiting.length ? room : waiting.length;
    final live = _busy == null && takes > 0;
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        // No "only n fit" note (user 2026-12-06).
        if (takes <= 0 || takes >= waiting.length) ...[
          Text(
            takes <= 0 ? 'No room — treat somebody first' : _goodsLabel(cost),
            style: Ui.dim(size: 10.5).copyWith(color: UiPalette.textSoft),
          ),
          const SizedBox(width: 8),
        ],
        GoldButton(
          'Heal all ${waiting.length}',
          height: 28,
          fontSize: 12,
          onTap: live ? () => _run('all', _creatures.healAll) : null,
        ),
      ],
    );
  }
}
