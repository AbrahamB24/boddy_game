import 'package:flutter/material.dart' hide Text;

import '../../core/theme/cream_kit.dart';
import '../../core/theme/foe_theme.dart';
import '../../core/ui/pressable.dart';
import 'data/building_definitions.dart';
import 'models/energy_model.dart';
import 'services/step_tracker_service.dart';
import 'settlement_controller.dart';
import '../../core/theme/voxel_kit.dart' show vr;
import '../../core/theme/voxel_icons.dart';
import '../../core/ui/game_text.dart';

/// THE ENERGY PAGE — "Batterie" (user 2026-09-22): the pool as a battery of 25
/// cells of 5 % each (amber up to 100 %, cyan above it), what it is worth and how
/// long it lasts, and everything about STEPS: what you have walked, what it takes
/// to fill it, whether the phone is counting, and a short explanation of the
/// rules. It replaces the bottom sheet the header's energy bar used to open.
///
/// Energy is a POOL: steps fill it, time empties it, and every rate in the game is
/// multiplied by it (see [EnergyModel]). All the numbers below come from the same
/// dials the rules run on ([kEnergyFullSteps] and friends), so the page and the
/// game cannot disagree.
class EnergyScreen extends StatelessWidget {
  const EnergyScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final ctrl = SettlementController();
    return MenuScaffold(
      title: 'Energy',
      trailing: AnimatedBuilder(
        animation: ctrl,
        builder: (context, _) {
          final e = ctrl.energy;
          if (e == null) return const SizedBox.shrink();
          return Text(
            '${_pct(e.percent)} %'
            '${e.isEmpty ? '' : ' · ${hoursWords(e.hoursLeft)} left'}',
            style: FoE.value(
              size: 14,
            ).copyWith(color: e.isEmpty ? CreamPalette.warn : CreamPalette.text),
          );
        },
      ),
      child: AnimatedBuilder(
        animation: Listenable.merge([ctrl, StepTrackerService()]),
        builder: (context, _) {
          final energy = ctrl.energy;
          if (energy == null) {
            return Padding(
              padding: const EdgeInsets.all(16),
              child: Text(
                'Energy is loading…',
                style: FoE.dim(size: 12).copyWith(color: CreamPalette.textSoft),
              ),
            );
          }
          // The battery is a different Gebiet from the step figures
          // explaining it (user 2026-09-29, "Trennlinien und Zonen
          // gemischt", app-wide), so the pool gets a [zoneBox] of its own.
          // (MenuScaffold is the one card now — no [pageCard] here.)
          return Row(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Expanded(
                child: zoneBox(
                  padding: EdgeInsets.zero,
                  child: _PoolCard(energy: energy),
                ),
              ),
              const SizedBox(width: 14),
              SizedBox(width: 300, child: _StepsCard(energy: energy)),
            ],
          );
        },
      ),
    );
  }

  static String _pct(double p) => p.toStringAsFixed(p < 10 ? 1 : 0);
}

/// "18 h", "5 h 30 min", "45 min" — a countdown in the words a person uses.
String hoursWords(double hours) {
  if (hours.isInfinite) return '∞';
  final totalMin = (hours * 60).round();
  if (totalMin <= 0) return '0 min';
  final h = totalMin ~/ 60;
  final m = totalMin % 60;
  if (h == 0) return '$m min';
  if (m == 0 || h >= 10) return '$h h';
  return '$h h $m min';
}

/// The steps it takes to get the pool from [percent] to [target] (100 or the
/// ceiling), by the rules [energyAfterSteps] runs: 100 / [kEnergyFullSteps]
/// percent a step below 100 %, [kEnergyBoostPerThousandSteps] per 1000 above it.
/// Zero when it is already there.
int stepsToReach(double percent, double target) {
  final lowPerStep = kEnergyFullSteps <= 0 ? 0.0 : 100.0 / kEnergyFullSteps;
  final highPerStep = kEnergyBoostPerThousandSteps * 100.0 / 1000.0;
  var p = percent.clamp(0.0, kEnergyMaxPercent);
  final goal = target.clamp(0.0, kEnergyMaxPercent);
  var steps = 0.0;
  if (p < goal && p < 100 && lowPerStep > 0) {
    final to = goal < 100 ? goal : 100.0;
    steps += (to - p) / lowPerStep;
    p = to;
  }
  if (p < goal && highPerStep > 0) steps += (goal - p) / highPerStep;
  return steps.ceil();
}

// ── The pool: battery, figures ───────────────────────────────────────────────
class _PoolCard extends StatelessWidget {
  final EnergyModel energy;
  const _PoolCard({required this.energy});

  @override
  Widget build(BuildContext context) {
    final pct = energy.percent;
    final full = energy.isFull;
    final empty = energy.isEmpty;
    final toTop = stepsToReach(pct, kEnergyMaxPercent);
    final headline = full
        ? 'Full — steps you take now are lost. They count again as soon as the '
              'energy has dropped a little.'
        : empty
        ? kEnergyFloorMultiplier <= 0
              ? 'Empty. Production is at a standstill — building, breeding and trips '
                    'still run on the clock. Walk to fill it.'
              : 'Empty. Production still runs, just at '
                    '${(kEnergyFloorMultiplier * 100).round()} % — building, '
                    'breeding and trips run on the clock. Walk to fill it.'
        : 'Every step you take adds to it right away.';
    return Padding(
      padding: const EdgeInsets.fromLTRB(16, 12, 16, 14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            'ENERGY POOL',
            style: TextStyle(
              fontSize: 11,
              fontWeight: FontWeight.w400,
              letterSpacing: 1.1,
              color: CreamPalette.accent,
            ),
          ),
          const SizedBox(height: 6),
          EnergyBattery(percent: pct),
          const SizedBox(height: 8),
          Row(
            crossAxisAlignment: CrossAxisAlignment.center,
            children: [
              Text(
                '${EnergyScreen._pct(pct)} %',
                style: FoE.value(
                  size: 38,
                ).copyWith(color: empty ? CreamPalette.warn : CreamPalette.text),
              ),
              const SizedBox(width: 16),
              Expanded(
                child: Text(
                  headline,
                  style: FoE.dim(size: 12).copyWith(
                    color: full || empty ? CreamPalette.warn : CreamPalette.textSoft,
                    fontWeight: full || empty ? FontWeight.w400 : null,
                  ),
                ),
              ),
            ],
          ),
          const Spacer(),
          Row(
            children: [
              Expanded(
                child: _tile(
                  empty ? '—' : hoursWords(energy.hoursLeft),
                  'until empty',
                  color: empty ? CreamPalette.warn : null,
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: _tile(
                  '×${energy.multiplier.toStringAsFixed(2)}',
                  'production factor',
                  color: pct > 100 ? _cyanInk : null,
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: _tile(
                  toTop <= 0 ? 'Top' : '+${_group(toTop)}',
                  toTop <= 0
                      ? 'the pool is full'
                      : 'steps to the top '
                            '(${kEnergyMaxPercent.round()} %)',
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _tile(String value, String caption, {Color? color}) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
    decoration: raisedTile(radius: 12),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          value,
          maxLines: 1,
          style: FoE.value(size: 22).copyWith(color: color ?? CreamPalette.text),
        ),
        const SizedBox(height: 2),
        Text(caption, style: FoE.dim(size: 10.5).copyWith(color: CreamPalette.textSoft)),
      ],
    ),
  );
}

/// The deep cyan the bonus range is written in on cream.
const Color _cyanInk = Color(0xFF6ED3EE);

/// The battery: cells of equal share, amber up to 100 %, cyan from there to
/// the ceiling, the cell the pool ends in filled to its height, and (unless
/// [showLabels] is off) "100 %" / "125 %" marks above the cells where those
/// lines fall. Full-size and ink-rimmed on the energy page itself; also used
/// compact, with no marks and a lighter rim, for the header's own energy
/// readout (user 2026-09-30: "verwende beim Header für die Energieanzeige die
/// Batterie ... der Rand soll aber nicht Schwarz sein, sondern so wie der
/// Rand des Management oder Build Buttons" — so [borderColor] and the rest of
/// the sizing are all overridable per use).
class EnergyBattery extends StatelessWidget {
  final double percent;
  final int cells;
  final double height;
  final double radius;
  final double cellPadding;
  final double contactWidth;
  final double contactHeight;
  final Color borderColor;
  final double borderWidth;
  final bool showLabels;

  /// The knob at the bar's end. It belongs to the
  /// segmented-cell shape, not a plain fill bar.
  final bool showContact;

  const EnergyBattery({
    super.key,
    required this.percent,
    this.cells = 25,
    this.height = 80,
    this.radius = 14,
    this.cellPadding = 5,
    this.contactWidth = 11,
    this.contactHeight = 34,
    this.borderColor = CreamPalette.text,
    this.borderWidth = 3.5,
    this.showLabels = true,
    this.showContact = true,
  });

  @override
  Widget build(BuildContext context) {
    final per = kEnergyMaxPercent / cells;
    final hundredCell = (100 / per).round();
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        if (showLabels) ...[
          Row(
            children: [
              Expanded(
                flex: hundredCell,
                child: Align(
                  alignment: Alignment.centerRight,
                  child: Text(
                    '100 %',
                    style: FoE.dim(
                      size: 10,
                    ).copyWith(color: CreamPalette.textSoft, fontWeight: FontWeight.w400),
                  ),
                ),
              ),
              Expanded(
                flex: cells - hundredCell,
                child: Align(
                  alignment: Alignment.centerRight,
                  child: Text(
                    '${kEnergyMaxPercent.round()} %',
                    style: FoE.dim(
                      size: 10,
                    ).copyWith(color: _cyanInk, fontWeight: FontWeight.w400),
                  ),
                ),
              ),
              const SizedBox(width: 16),
            ],
          ),
          const SizedBox(height: 4),
        ],
        SizedBox(
          height: height,
          child: Row(
            children: [
              Expanded(
                child: Container(
                  padding: EdgeInsets.all(cellPadding),
                  decoration: BoxDecoration(
                    borderRadius: vr(radius),
                    border: Border.all(color: borderColor, width: borderWidth),
                    color: CreamPalette.text.withValues(alpha: 0.05),
                  ),
                  // Whole device pixels per cell and gap, so every gap is
                  // the same width (user 2026-11-17).
                  child: LayoutBuilder(
                    builder: (context, c) {
                      final dpr = MediaQuery.devicePixelRatioOf(context);
                      final gapPx = (3 * dpr).roundToDouble();
                      final cellPx =
                          (((c.maxWidth * dpr) - gapPx * (cells - 1)) / cells)
                              .floorToDouble();
                      final usedPx = cellPx * cells + gapPx * (cells - 1);
                      final margin =
                          ((c.maxWidth * dpr - usedPx) / 2).floorToDouble() /
                          dpr;
                      return Padding(
                        padding: EdgeInsets.symmetric(horizontal: margin),
                        child: Row(
                          children: [
                            for (var i = 0; i < cells; i++) ...[
                              if (i > 0) SizedBox(width: gapPx / dpr),
                              SizedBox(
                                width: cellPx / dpr,
                                child: _cell(i * per, per),
                              ),
                            ],
                          ],
                        ),
                      );
                    },
                  ),
                ),
              ),
              // The battery's contact, in the same colour as its rim.
              if (showContact)
                Container(
                  width: contactWidth,
                  height: contactHeight,
                  decoration: BoxDecoration(
                    color: borderColor,
                    borderRadius: const BorderRadius.horizontal(
                      right: Radius.circular(2),
                    ),
                  ),
                ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _cell(double from, double size) {
    final fill = ((percent - from) / size).clamp(0.0, 1.0);
    return ClipRRect(
      borderRadius: vr(4),
      child: Stack(
        fit: StackFit.expand,
        children: [
          ColoredBox(color: CreamPalette.text.withValues(alpha: 0.13)),
          if (fill > 0)
            Align(
              alignment: Alignment.bottomCenter,
              // widthFactor: 1 — without it the Align above loosens the cell's
              // width, the childless DecoratedBox shrinks to nothing and the
              // battery shows no fill at all (user 2026-09-22: "die Füllung der
              // Batterie fehlt noch").
              child: FractionallySizedBox(
                widthFactor: 1,
                heightFactor: fill,
                child: DecoratedBox(
                  decoration: BoxDecoration(
                    gradient: LinearGradient(
                      begin: Alignment.topCenter,
                      end: Alignment.bottomCenter,
                      // Energy stays lightning-yellow, NOT the kit's gold
                      // (user 2026-11-17).
                      colors: const [Color(0xFFFFE45C), Color(0xFFF2B705)],
                    ),
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }
}

// ── The steps ────────────────────────────────────────────────────────────────
class _StepsCard extends StatelessWidget {
  final EnergyModel energy;
  const _StepsCard({required this.energy});

  @override
  Widget build(BuildContext context) {
    final pct = energy.percent;
    final to100 = stepsToReach(pct, 100);
    final toTop = stepsToReach(pct, kEnergyMaxPercent);
    final maxSteps =
        kEnergyFullSteps +
        1000 * (kEnergyMaxBoost / kEnergyBoostPerThousandSteps);
    final maxPct = kEnergyMaxPercent.round();
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        sectionLabel('Steps'),
        const SizedBox(height: 10),
        Expanded(
          child: ListView(
            padding: const EdgeInsets.only(bottom: 14),
            children: [
              Row(
                crossAxisAlignment: CrossAxisAlignment.baseline,
                textBaseline: TextBaseline.alphabetic,
                children: [
                  Text(
                    _group(energy.stepsToday),
                    style: FoE.value(size: 26).copyWith(color: CreamPalette.text),
                  ),
                  const SizedBox(width: 6),
                  Flexible(
                    child: Text(
                      'steps today',
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: FoE.dim(size: 11.5).copyWith(color: CreamPalette.textSoft),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 8),
              _row(
                'To 100 %',
                to100 <= 0 ? 'reached' : '+${_group(to100)} steps',
              ),
              _row(
                'To $maxPct %',
                toTop <= 0 ? 'full' : '+${_group(toTop)} steps',
              ),
              const SizedBox(height: 8),
              _syncStatus(),
              const SizedBox(height: 10),
              Container(
                height: 1,
                color: CreamPalette.tan.withValues(alpha: 0.5),
              ),
              const SizedBox(height: 8),
              _rule(
                '🐾',
                '${_group(kEnergyFullSteps.round())} steps fill it from 0 to 100 %. '
                    'Every 1 000 after that add '
                    '${(kEnergyBoostPerThousandSteps * 100).round()} %, up to $maxPct % '
                    '(${_group(maxSteps.round())} steps).',
              ),
              _rule(
                '🗑',
                'Steps at the top are lost. They count again as soon as it has '
                    'dropped a little.',
              ),
              _rule(
                '⏳',
                'It runs down by itself: 100 % lasts ${kEnergyFullHours.round()} h, '
                    '$maxPct % lasts '
                    '${(kEnergyFullHours * maxPct / 100).round()} h.',
              ),
              _rule(
                '🔨',
                kEnergyFloorMultiplier <= 0
                    ? 'What the settlement PRODUCES is multiplied by it. '
                          'Empty, production stands still. Building, breeding, healing, '
                          'training and trips always take their real time.'
                    : 'What the settlement PRODUCES is multiplied by it. '
                          'Building, breeding, healing, training and trips always take '
                          'their real time. Empty, production still runs at '
                          '${(kEnergyFloorMultiplier * 100).round()} %.',
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _row(String label, String value) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 2),
    child: Row(
      children: [
        Text(label, style: FoE.dim(size: 12).copyWith(color: CreamPalette.textSoft)),
        const Spacer(),
        Text(value, style: FoE.value(size: 12.5).copyWith(color: CreamPalette.text)),
      ],
    ),
  );

  Widget _rule(String emoji, String text) => Padding(
    padding: const EdgeInsets.only(bottom: 7),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        SizedBox(
          width: 28,
          child: Text(emoji, style: const TextStyle(fontSize: 13)),
        ),
        Expanded(
          child: Text(
            text,
            style: FoE.dim(size: 11).copyWith(color: CreamPalette.textSoft, height: 1.3),
          ),
        ),
      ],
    ),
  );

  /// One status row for the automatic step sync, per tracker state: live (with
  /// the steps credited this session), permission missing (with the actions to
  /// fix it), or no sensor.
  Widget _syncStatus() {
    final tracker = StepTrackerService();
    switch (tracker.status) {
      case StepTrackerStatus.active:
        return Row(
          children: [
            const PixelIcon(
              Icons.directions_walk,
              size: 16,
              color: CreamPalette.better,
            ),
            const SizedBox(width: 8),
            Expanded(
              child: Text(
                'Auto-sync active — your phone counts the steps.',
                style: FoE.dim(size: 11).copyWith(color: CreamPalette.textSoft),
              ),
            ),
            if (tracker.sessionSteps > 0)
              Text(
                '+${tracker.sessionSteps}',
                style: FoE.value(size: 12).copyWith(color: CreamPalette.better),
              ),
          ],
        );
      case StepTrackerStatus.permissionDenied:
        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                const PixelIcon(
                  Icons.error_outline,
                  size: 16,
                  color: CreamPalette.warn,
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    'Step tracking needs the activity permission.',
                    style: FoE.dim(size: 11).copyWith(color: CreamPalette.warn),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            Row(
              children: [
                Pressable(
                  onTap: () => tracker.start(),
                  child: Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 14,
                      vertical: 7,
                    ),
                    decoration: goldButton(),
                    child: Text(
                      'Allow',
                      style: FoE.label(
                        size: 12,
                      ).copyWith(color: goldButtonInk()),
                    ),
                  ),
                ),
                const SizedBox(width: 12),
                // "Don't ask again" on the system dialog silently kills every
                // in-app re-request — settings is the only way back then.
                Pressable(
                  onTap: tracker.openPermissionSettings,
                  child: Text(
                    'Open settings',
                    style: FoE.dim(size: 11).copyWith(
                      color: CreamPalette.accent,
                      decoration: TextDecoration.underline,
                    ),
                  ),
                ),
              ],
            ),
          ],
        );
      case StepTrackerStatus.unavailable:
        return Row(
          children: [
            PixelIcon(Icons.sensors_off, size: 16, color: CreamPalette.textFaint),
            const SizedBox(width: 8),
            Expanded(
              child: Text(
                'No step sensor available on this device.',
                style: FoE.dim(size: 11).copyWith(color: CreamPalette.textSoft),
              ),
            ),
          ],
        );
      case StepTrackerStatus.idle:
        return Text(
          'Step sync starting…',
          style: FoE.dim(size: 11).copyWith(color: CreamPalette.textSoft),
        );
    }
  }
}

/// "6 420" — a whole number with a thin gap every three digits.
String _group(int v) {
  final s = v.abs().toString();
  final b = StringBuffer(v < 0 ? '-' : '');
  for (var i = 0; i < s.length; i++) {
    if (i > 0 && (s.length - i) % 3 == 0) b.write(' ');
    b.write(s[i]);
  }
  return b.toString();
}
