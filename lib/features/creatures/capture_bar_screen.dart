import '../../core/theme/voxel_kit.dart' show VoxelBar;
import '../../core/theme/kit_buttons.dart';
import 'dart:async';
import 'dart:math' as math;

import 'package:flutter/material.dart' hide Text;
import 'package:flutter/scheduler.dart' show Ticker;

import '../../core/theme/ui_kit.dart';
import '../../core/theme/ui_theme.dart';
import 'models/combatant.dart';
import 'models/creature_enums.dart';
import 'services/capture_math.dart';
import 'widgets/battle_scene.dart' show BattleScene;
import 'widgets/creature_family.dart' show CreatureFigure;
import 'widgets/fight_cinema.dart';
import 'widgets/catch_success_fx.dart';
import 'services/creatures_controller.dart' show CreaturesController;
import '../../core/theme/voxel_kit.dart' show vr;
import '../../core/ui/feel.dart';
import '../../core/ui/game_text.dart';

/// The Balkenjagd catch screen (user 2026-10-01, replacing the old inline
/// ring QTE; bait selection split OUT into its own step 2026-10-02, then
/// moved from a bottom sheet into the command deck itself 2026-10-04 — see
/// BattleScreen._baitPage): pushed from BattleScreen._chooseBait, AFTER the
/// player has already chosen and spent a bait there. Four independent
/// levers decide the difficulty (see capture_math.dart's own "Balkenjagd"
/// section); [itemStart] (that bait's own magnitude) only sets the STARTING
/// percentage, never the difficulty — so this screen always plays straight
/// through to a result, with nothing left to pick or back out of.
///
/// Pops `true` on a successful final roll, `false` on a miss — the wild
/// stays in the fight either way (see CombatEngine.attemptCatch's own doc
/// on why a miss no longer forfeits it).
class CaptureBarScreen extends StatefulWidget {
  final Combatant wild;
  final Combatant catcher;
  final math.Random rng;
  final bool deterministicCombat;

  /// The already-chosen bait's starting fraction (0..1) — see
  /// BattleScreen._chooseBait.
  final double itemStart;

  /// Tutorial: the final roll always succeeds.
  final bool guaranteedCatch;

  const CaptureBarScreen({
    super.key,
    required this.wild,
    required this.catcher,
    required this.rng,
    required this.deterministicCombat,
    required this.itemStart,
    this.guaranteedCatch = false,
  });

  @override
  State<CaptureBarScreen> createState() => _CaptureBarScreenState();
}

enum _Phase { ready, running, rolling, done }

class _CaptureBarScreenState extends State<CaptureBarScreen>
    with SingleTickerProviderStateMixin {
  late final Ticker _ticker;
  _Phase _phase = _Phase.ready;
  bool _countdownOn = false;

  // Kinematics — everything is a fraction (0..1) of the track's width.
  double _targetPos = 0.5;
  double _targetDir = 1;
  double _barPos = 0.5;
  double _barVel = 0;
  late final double _halfW;
  late final double _speed;
  late final double _turnProb;
  late final int _durationMs;

  double _skillPoints = 0; // 0..kBarSkillMax
  Duration _elapsed = Duration.zero;
  Duration? _lastTick;
  bool? _caught;

  /// First catch of its species — decided the moment the roll lands, before the
  /// battle banks the new monster (user 2026-12-01).
  bool _firstOfSpecies = false;
  bool _catchFxDone = false;

  Timer? _holdTimer;

  @override
  void initState() {
    super.initState();
    final rarity = widget.wild.rarity;
    final hpFraction = widget.wild.maxHp <= 0
        ? 0.0
        : widget.wild.hp / widget.wild.maxHp;
    _speed = barWildSpeed(rarity, hpFraction);
    _turnProb = barTurnProb(rarity);
    _durationMs = barDurationMs(rarity);
    _halfW = barWidthFraction(widget.catcher.stat(CreatureStat.catchRate)) / 2;
    _targetPos = 0.3 + widget.rng.nextDouble() * 0.4;
    _targetDir = widget.rng.nextBool() ? 1 : -1;
    // Not started yet — see [_startRound]. The scene sits still until the
    // player taps Ready (user 2026-10-04: "es braucht noch einen Ready
    // Button, bevor es startet").
    _ticker = createTicker(_onTick);
  }

  @override
  void dispose() {
    _ticker.dispose();
    _holdTimer?.cancel();
    super.dispose();
  }

  void _onTick(Duration elapsed) {
    final last = _lastTick ?? elapsed;
    var dt = (elapsed - last).inMicroseconds / 1e6;
    _lastTick = elapsed;
    if (dt <= 0) return;
    if (dt > 0.1) dt = 0.1; // guard a stalled frame (e.g. app resumed)

    if (_phase == _Phase.running) {
      _targetPos += _targetDir * _speed * dt;
      if (_targetPos < 0.08) {
        _targetPos = 0.08;
        _targetDir = 1;
      }
      if (_targetPos > 0.92) {
        _targetPos = 0.92;
        _targetDir = -1;
      }
      if (widget.rng.nextDouble() < _turnProb * (dt * 60)) {
        _targetDir = -_targetDir;
      }

      _barVel *= math.pow(0.86, dt * 60).toDouble();
      _barPos += _barVel * dt;
      if (_barPos < _halfW) {
        _barPos = _halfW;
        _barVel = math.max(0, _barVel);
      }
      if (_barPos > 1 - _halfW) {
        _barPos = 1 - _halfW;
        _barVel = math.min(0, _barVel);
      }
    }

    if (_phase == _Phase.running) {
      final overlap = (_targetPos - _barPos).abs() <= _halfW;
      if (overlap) {
        final gain = barSkillGainPerSecond(_durationMs) * dt;
        _skillPoints = math.min(kBarSkillMax, _skillPoints + gain);
      }
      _elapsed += Duration(microseconds: (dt * 1e6).round());
      if (_elapsed.inMilliseconds >= _durationMs) {
        _finishRound();
        return;
      }
    }
    setState(() {});
  }

  /// Leaves [_Phase.ready] and starts the ticker — nothing moves or
  /// accumulates before this.
  void _startRound() {
    if (_phase != _Phase.ready || _countdownOn) return;
    // 3-2-1-CATCH! first (user 2026-11-30, mockup 9); the bar starts on CATCH!.
    setState(() => _countdownOn = true);
  }

  /// "CATCH!" is on screen: nothing moved or accumulated before this.
  void _go() {
    if (_phase != _Phase.ready) return;
    _lastTick = null;
    _ticker.start();
    Feel.sfx(Sfx.catchThrow);
    setState(() => _phase = _Phase.running);
  }

  double get _percent => barCatchPercent(widget.itemStart, _skillPoints);

  void _impulse(double dir) {
    if (_phase != _Phase.running) return;
    const kick = 0.85, maxV = 1.55;
    _barVel = (_barVel + dir * kick).clamp(-maxV, maxV);
  }

  void _startHold(double dir) {
    _impulse(dir);
    _holdTimer?.cancel();
    _holdTimer = Timer.periodic(
      const Duration(milliseconds: 115),
      (_) => _impulse(dir),
    );
  }

  void _stopHold() {
    _holdTimer?.cancel();
    _holdTimer = null;
  }

  void _finishRound() {
    final pct = _percent;
    setState(() => _phase = _Phase.rolling);
    // The ball wobbles three times before it settles.
    Feel.sfx(Sfx.catchShake);
    Feel.sfxLater(Sfx.catchShake, const Duration(milliseconds: 190));
    Feel.sfxLater(Sfx.catchShake, const Duration(milliseconds: 380));
    Future.delayed(const Duration(milliseconds: 550), () {
      if (!mounted) return;
      final caught =
          widget.guaranteedCatch ||
          widget.deterministicCombat ||
          widget.rng.nextDouble() * 100 < pct;
      if (caught) {
        Feel.duckMusic();
        Feel.sfx(Sfx.catchSuccess, haptic: FeelHaptic.medium);
        Feel.sfxLater(Sfx.cryMid, const Duration(milliseconds: 650));
      } else {
        Feel.sfx(Sfx.catchFail);
      }
      _firstOfSpecies =
          caught &&
          widget.wild.speciesId != null &&
          CreaturesController().creatures.every(
            (c) => c.speciesId != widget.wild.speciesId,
          );
      setState(() {
        _caught = caught;
        _phase = _Phase.done;
      });
    });
  }

  @override
  Widget build(BuildContext context) => PopScope(
    // The bait is already spent by the time this screen is pushed (see
    // BattleScreen._chooseBait) — there is nothing left to back out of.
    canPop: false,
    // No frame, no title card (user 2026-12-12): the clearing fills the screen.
    child: Scaffold(
      backgroundColor: Colors.black,
      body: SafeArea(
        left: false,
        right: false,
        child: Stack(
        children: [
          Positioned.fill(child: _body()),
          if (_countdownOn)
            Positioned.fill(
              child: CatchCountdown(
                onGo: _go,
                onDone: () {
                  if (mounted) setState(() => _countdownOn = false);
                },
              ),
            ),
          if (_phase == _Phase.done && (_caught ?? false) && !_catchFxDone)
            Positioned.fill(
              child: CatchSuccessFx(
                wild: widget.wild,
                isNew: _firstOfSpecies,
                onDone: () {
                  if (mounted) setState(() => _catchFxDone = true);
                },
              ),
            )
          else if (_phase == _Phase.done && !(_caught ?? false))
            Positioned.fill(
              child: CatchStamp(
                label: (_caught ?? false) ? 'CAUGHT!' : 'GOT AWAY',
                good: _caught ?? false,
              ),
            ),
        ],
        ),
      ),
    ),
  );

  // "Wiese" (mockup 1, user pick 2026-12-12): the catch screen is the same
  // forest clearing the fights are played in; the catch bar is a gold ring on
  // the grass and the wild walks above it.
  Widget _body() => Stack(
    children: [
      Positioned.fill(
        child: const BattleScene(),
      ),
      Positioned.fill(child: _controls()),
    ],
  );

  static const _shadow = [
    Shadow(color: Color(0xFF2A1A14), offset: Offset(0, 2)),
  ];

  Widget _controls() => Padding(
    padding: const EdgeInsets.fromLTRB(6, 2, 6, 8),
    // "Daumenhälften" layout (user pick no. 7, 2026-11-05): the left and
    // right slabs of the screen ARE the controls — hold anywhere on them
    // — and the percentage, track and Ready button sit in the middle.
    child: Row(
      children: [
        Expanded(
          flex: 3,
          child: FractionallySizedBox(
            heightFactor: 0.7,
            child: _thumbZone('◀️', -1),
          ),
        ),
        const SizedBox(width: 8),
        Expanded(
          flex: 14,
          child: Column(
            children: [
              _wildHeader(),
              const SizedBox(height: 4),
              // The percentage sits ABOVE the catch bar (user 2026-10-04:
              // "die Prozentzahl soll über dem Fangbalken gross stehen").
              _percentReadout(),
              const SizedBox(height: 10),
              Expanded(child: _track()),
              const SizedBox(height: 10),
              _footer(),
            ],
          ),
        ),
        const SizedBox(width: 8),
        Expanded(
          flex: 3,
          child: FractionallySizedBox(
            heightFactor: 0.7,
            child: _thumbZone('▶️', 1),
          ),
        ),
      ],
    ),
  );

  Widget _wildHeader() => Text(
    '${widget.wild.name} · ${_rarityLabel(widget.wild.rarity)}',
    style: Ui.title(size: 15).copyWith(color: UiPalette.text, shadows: _shadow),
  );

  String _rarityLabel(CreatureRarity r) => switch (r) {
    CreatureRarity.common => 'Common',
    CreatureRarity.uncommon => 'Uncommon',
    CreatureRarity.rare => 'Rare',
    CreatureRarity.epic => 'Epic',
    CreatureRarity.legendary => 'Legendary',
  };

  Widget _track() => Column(
    mainAxisSize: MainAxisSize.min,
    children: [
      if (_phase == _Phase.ready || _phase == _Phase.running) _durationBar(),
      const SizedBox(height: 6),
      Expanded(
        child: LayoutBuilder(
          builder: (context, c) {
            final w = c.maxWidth;
            final h = c.maxHeight;
            // The zone is a translucent band laid BEHIND the wild, as tall as
            // the wild itself (user 2026-12-12) — the monster stands in it
            // or beside it.
            final figH = (h - 6).clamp(48.0, 130.0);
            final figW = figH * 1.15;
            return Stack(
              clipBehavior: Clip.none,
              children: [
                Positioned(
                  left: _barPos * w - _halfW * w,
                  top: h - figH,
                  width: _halfW * 2 * w,
                  height: figH,
                  child: CustomPaint(painter: _ZonePainter(on: _onTarget)),
                ),
                Positioned(
                  left: (_targetPos * w - figW / 2).clamp(0, w - figW),
                  top: h - figH,
                  width: figW,
                  height: figH,
                  child: Transform.scale(
                    scaleX: _targetDir > 0 ? -1 : 1,
                    child: CreatureFigure(
                      imageUrl: widget.wild.imageUrl,
                      element: widget.wild.element,
                    ),
                  ),
                ),
              ],
            );
          },
        ),
      ),
    ],
  );

  Widget _durationBar() {
    final remain = (1 - _elapsed.inMilliseconds / _durationMs).clamp(0.0, 1.0);
    return VoxelBar(
      value: remain,
      height: 8,
      block: 7,
      color: remain < 0.25 ? UiPalette.warn : UiPalette.better,
    );
  }

  bool get _onTarget => (_targetPos - _barPos).abs() <= _halfW;

  double _heldDir = 0; // which thumb slab is down (for the pressed look)

  /// A full-height timber slab that is the hold control for one direction.
  Widget _thumbZone(String arrow, double dir) {
    final down = _heldDir == dir;
    return Listener(
      onPointerDown: (_) {
        _heldDir = dir;
        _startHold(dir);
        setState(() {});
      },
      onPointerUp: (_) {
        _heldDir = 0;
        _stopHold();
        setState(() {});
      },
      onPointerCancel: (_) {
        _heldDir = 0;
        _stopHold();
        setState(() {});
      },
      child: Container(
        alignment: Alignment.center,
        decoration: BoxDecoration(
          gradient: LinearGradient(
            begin: dir < 0 ? Alignment.centerLeft : Alignment.centerRight,
            end: dir < 0 ? Alignment.centerRight : Alignment.centerLeft,
            colors: down
                ? [UiPalette.gold, UiPalette.goldDeep]
                : [UiPalette.tileTop, UiPalette.tileBottom],
          ),
          // Square corners: nothing else in the kit is rounded (user 2026-12-12).
          border: Border.all(color: UiPalette.tanShadow, width: 2),
        ),
        child: Text(
          arrow,
          style: Ui.title(size: 40).copyWith(color: const Color(0xFFF6E7C4)),
        ),
      ),
    );
  }

  Widget _percentReadout() {
    final pct = _percent;
    final color = Color.lerp(
      Color.lerp(UiPalette.warn, UiPalette.gold, (pct / 50).clamp(0.0, 1.0)),
      UiPalette.better,
      ((pct - 50) / 50).clamp(0.0, 1.0),
    );
    // Forced to the FULL width (not just as wide as "38%" wants to be) —
    // a bare Column child only gets as much width as its widest child asks
    // for, and the text alone is narrow. This is what actually makes the
    // bar "breit genug" underneath it.
    return SizedBox(
      width: double.infinity,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            '${pct.round()}%',
            textAlign: TextAlign.center,
            style: Ui.title(size: 38).copyWith(color: color, shadows: _shadow),
          ),
          const SizedBox(height: 6),
          // Tall enough to read as the headline meter it is (user
          // 2026-10-04: "der Balken soll breit/hoch genug sein") — this is
          // the ONLY progress indicator on screen now that it sits above
          // the track instead of a thin strip underneath it.
          VoxelBar(
            value: pct / 100,
            height: 18,
            block: 12,
            color: color ?? UiPalette.better,
          ),
        ],
      ),
    );
  }

  Widget _footer() => DecoratedBox(
    decoration: BoxDecoration(
      // No dark bar behind the verdict (user 2026-12-12).
      color: _phase == _Phase.done
          ? null
          : UiPalette.well.withValues(alpha: 0.62),
      borderRadius: vr(8),
    ),
    child: Padding(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
      child: _footerBody(),
    ),
  );

  Widget _footerBody() {
    switch (_phase) {
      case _Phase.ready when _countdownOn:
        return Text(
          'Get ready …',
          style: Ui.title(size: 14).copyWith(color: UiPalette.text),
        );
      case _Phase.ready:
        return Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(
              MediaQuery.sizeOf(context).width < 700
                  ? 'Hold ◀️ ▶️ to slide the bar under it, then Ready.'
                  : widget.guaranteedCatch
                  ? 'Hold ◀️ or ▶️ to slide the bar under the monster. This is a '
                        'practice throw — it cannot get away.'
                  : 'Hold ◀️ or ▶️ to slide the bar under the wild, then press '
                        'Ready.',
              textAlign: TextAlign.center,
              style: Ui.dim(size: 12).copyWith(color: UiPalette.textSoft),
            ),
            const SizedBox(height: 10),
            GoldButton('Ready!', height: 40, onTap: _startRound),
          ],
        );
      case _Phase.running:
        return Text(
          'Hold ◀️ ▶️ to keep the bar over the wild.',
          style: Ui.dim(size: 12).copyWith(color: UiPalette.textSoft),
        );
      case _Phase.rolling:
        return Text(
          'Rolling …',
          style: Ui.title(size: 14).copyWith(color: UiPalette.text),
        );
      case _Phase.done:
        final caught = _caught ?? false;
        return Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(
              caught ? 'Caught!' : 'Got away.',
              style: Ui.title(
                size: 16,
              ).copyWith(color: caught ? UiPalette.better : UiPalette.warn),
            ),
            const SizedBox(height: 10),
            GoldButton(
              'Done',
              height: 40,
              onTap: () => Navigator.of(context).pop(caught),
            ),
          ],
        );
    }
  }
}

/// The catch zone as a translucent band behind the wild, as tall as the wild:
/// red while the wild is outside it, green with a bright rim the moment the
/// wild stands inside — direct feedback whether you are on it.
class _ZonePainter extends CustomPainter {
  const _ZonePainter({required this.on});
  final bool on;

  @override
  void paint(Canvas canvas, Size size) {
    final r = RRect.fromRectAndRadius(
      Rect.fromLTWH(1, 1, size.width - 2, size.height - 2),
      const Radius.circular(10),
    );
    final c = on ? UiPalette.better : UiPalette.warn;
    canvas.drawRRect(
      r,
      Paint()
        ..shader = LinearGradient(
          begin: Alignment.topCenter,
          end: Alignment.bottomCenter,
          colors: [
            c.withValues(alpha: on ? 0.30 : 0.22),
            c.withValues(alpha: on ? 0.62 : 0.48),
          ],
        ).createShader(r.outerRect),
    );
    canvas.drawRRect(
      r,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = on ? 3 : 2
        ..color = on ? const Color(0xFFE8FFD0) : c.withValues(alpha: 0.9),
    );
  }

  @override
  bool shouldRepaint(_ZonePainter old) => old.on != on;
}
