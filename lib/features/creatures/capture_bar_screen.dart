import '../../core/theme/voxel_kit.dart' show VoxelBar, blockBox;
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
import 'widgets/creature_family.dart' show CreatureFigure, HideCreatureArt;
import 'widgets/fight_cinema.dart';
import 'widgets/catch_success_fx.dart';
import 'widgets/fleeing_figure.dart';
import 'widgets/monster_sheet.dart' show MonsterSheetPlayer, MonsterSheets;
import 'services/creatures_controller.dart' show CreaturesController;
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

  /// Ticker seconds (the gait of the fleeing wild) and, after a miss, how far
  /// (in track widths) it has bolted out of sight.
  double _clock = 0;
  double _escape = 0;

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
    // Always starts in the middle, with the bar already under it (user
    // 2026-12-26) — only its direction is left to chance.
    _targetPos = 0.5;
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
    _clock = elapsed.inMicroseconds / 1e6;
    if (_gotAway && _escape < 1.5) _escape += dt * 1.3;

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
      _fleeFromZone();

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

  /// The wild runs AWAY from the zone (user 2026-12-27): coming up on it from
  /// outside turns it round, as long as there is room to run — cornered, it
  /// darts past. Under the zone it keeps its own erratic course.
  void _fleeFromZone() {
    final gap = _targetPos - _barPos;
    if (gap.abs() <= _halfW || gap.abs() > _halfW + 0.12) return;
    final away = gap > 0 ? 1.0 : -1.0;
    final room = away > 0 ? _targetPos < 0.84 : _targetPos > 0.16;
    if (room) _targetDir = away;
  }

  bool get _gotAway => _phase == _Phase.done && !(_caught ?? false);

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

  // "Daumenecken" (mock-up 1 of docs/mockups/fangscreen, user pick
  // 2026-12-27): the forest clearing fills the screen, two round timber keys sit
  // in the bottom corners, name / chance / time along the top.
  Widget _body() => Stack(
    children: [
      const Positioned.fill(child: BattleScene()),
      Positioned.fill(child: _hud()),
    ],
  );

  static const _shadow = [
    Shadow(color: Color(0xFF2A1A14), offset: Offset(0, 2)),
  ];
  static const _ink = Color(0xFF2A1A14);
  static const _cream = Color(0xFFF6E7C4);

  Widget _hud() => LayoutBuilder(
    builder: (context, c) {
      // The scene runs under a notch; keys and plates stay clear of it.
      final inset = MediaQuery.paddingOf(context);
      final keySize = (c.maxHeight * 0.22).clamp(64.0, 96.0);
      final side = (c.maxWidth * 0.18).clamp(110.0, 160.0);
      // The strip between the keys: hint, Ready and Done. The wild's feet rest
      // on top of it in every phase, so nothing jumps when the round starts.
      const footH = 84.0;
      final keyLane = 22 + keySize + 8;
      return Stack(
        children: [
          Positioned(
            left: inset.left + keyLane,
            right: inset.right + keyLane,
            bottom: footH,
            height: (c.maxHeight * 0.42).clamp(96.0, 190.0),
            child: _track(),
          ),
          Positioned(
            left: inset.left + 14,
            right: inset.right + 14,
            top: 8,
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                SizedBox(
                  width: side,
                  child: Align(
                    alignment: Alignment.topLeft,
                    child: _namePlate(),
                  ),
                ),
                Expanded(
                  child: Center(
                    child: ConstrainedBox(
                      constraints: const BoxConstraints(maxWidth: 340),
                      child: _percentReadout(),
                    ),
                  ),
                ),
                SizedBox(width: side, child: _timePlate()),
              ],
            ),
          ),
          Positioned(
            left: inset.left + keyLane,
            right: inset.right + keyLane,
            bottom: 6,
            height: footH - 8,
            child: Align(alignment: Alignment.bottomCenter, child: _footer()),
          ),
          Positioned(
            left: inset.left + 22,
            bottom: 20,
            child: _arrowKey(-1, keySize),
          ),
          Positioned(
            right: inset.right + 22,
            bottom: 20,
            child: _arrowKey(1, keySize),
          ),
        ],
      );
    },
  );

  Widget _plate(Widget child) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
    decoration: blockBox(
      color: UiPalette.well.withValues(alpha: 0.82),
      border: Border.all(color: UiPalette.tanShadow, width: 2),
    ),
    child: child,
  );

  Widget _namePlate() => _plate(
    Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        FitText(
          widget.wild.name,
          style: Ui.title(size: 15).copyWith(color: UiPalette.text),
        ),
        FitText(
          '${_rarityLabel(widget.wild.rarity)} · Lv ${widget.wild.level}',
          style: Ui.dim(size: 11).copyWith(color: UiPalette.textSoft),
        ),
      ],
    ),
  );

  String _rarityLabel(CreatureRarity r) => switch (r) {
    CreatureRarity.common => 'Common',
    CreatureRarity.uncommon => 'Uncommon',
    CreatureRarity.rare => 'Rare',
    CreatureRarity.epic => 'Epic',
    CreatureRarity.legendary => 'Legendary',
  };

  Widget _timePlate() {
    final remain = (1 - _elapsed.inMilliseconds / _durationMs).clamp(0.0, 1.0);
    return _plate(
      Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            'TIME',
            textAlign: TextAlign.center,
            style: Ui.title(size: 11).copyWith(color: UiPalette.text),
          ),
          const SizedBox(height: 3),
          VoxelBar(
            value: remain,
            height: 10,
            block: 8,
            color: remain < 0.25 ? UiPalette.warn : UiPalette.better,
          ),
        ],
      ),
    );
  }

  /// The zone band lies BEHIND the wild, as tall as the wild's box — the monster
  /// stands in it or beside it.
  Widget _track() => LayoutBuilder(
    builder: (context, c) {
      final w = c.maxWidth;
      final h = c.maxHeight;
      final figW = math.min(h * 1.15, w);
      return Stack(
        clipBehavior: Clip.none,
        children: [
          if (!_gotAway)
            Positioned(
              left: _barPos * w - _halfW * w,
              top: 0,
              width: _halfW * 2 * w,
              height: h,
              child: CustomPaint(painter: _ZonePainter(on: _onTarget)),
            ),
          Positioned(
            // After a miss it bolts off past the edge of the screen.
            left:
                (_targetPos * w - figW / 2).clamp(0, w - figW) +
                _targetDir * _escape * MediaQuery.sizeOf(context).width,
            top: 0,
            width: figW,
            height: h,
            child: Transform.scale(
              scaleX: _targetDir > 0 ? -1 : 1,
              child: _runner(context),
            ),
          ),
        ],
      );
    },
  );

  /// The wild itself. A species with a baked 'flee' sheet gallops on that while
  /// it runs; the others get the hop of [FleeingFigure].
  Widget _runner(BuildContext context) {
    final running = _phase == _Phase.running || _gotAway;
    final baked = MonsterSheets.forUrl(widget.wild.imageUrl);
    final run =
        running &&
            !HideCreatureArt.of(context) &&
            baked != null &&
            baked.set.anims.containsKey('flee')
        ? baked.set
        : null;
    return FleeingFigure(
      time: _clock,
      running: running,
      panic: _onTarget || _gotAway,
      gallop: run == null,
      child: run == null
          ? CreatureFigure(
              imageUrl: widget.wild.imageUrl,
              element: widget.wild.element,
            )
          : LayoutBuilder(
              builder: (context, c) => Align(
                alignment: Alignment.bottomCenter,
                child: MonsterSheetPlayer(
                  set: run,
                  anim: 'flee',
                  height: math.min(c.maxWidth, c.maxHeight),
                ),
              ),
            ),
    );
  }

  bool get _onTarget => (_targetPos - _barPos).abs() <= _halfW;

  double _heldDir = 0; // which key is down (for the pressed look)

  /// A round timber key that is the hold control for one direction.
  Widget _arrowKey(double dir, double size) {
    final down = _heldDir == dir;
    void release() {
      _heldDir = 0;
      _stopHold();
      setState(() {});
    }

    return Semantics(
      button: true,
      label: dir < 0 ? 'Move left' : 'Move right',
      child: Listener(
        onPointerDown: (_) {
          _heldDir = dir;
          _startHold(dir);
          setState(() {});
        },
        onPointerUp: (_) => release(),
        onPointerCancel: (_) => release(),
        child: Container(
          width: size,
          height: size,
          alignment: Alignment.center,
          decoration: BoxDecoration(
            shape: BoxShape.circle,
            gradient: LinearGradient(
              begin: Alignment.topCenter,
              end: Alignment.bottomCenter,
              colors: down
                  ? [UiPalette.gold, UiPalette.goldDeep]
                  : [UiPalette.tileTop, UiPalette.tileBottom],
            ),
            border: Border.all(color: _ink, width: 3),
            boxShadow: [
              BoxShadow(
                color: const Color(0x88000000),
                offset: Offset(0, down ? 2 : 5),
              ),
            ],
          ),
          child: CustomPaint(
            size: Size(size * 0.32, size * 0.46),
            painter: _ChevronPainter(dir, down ? _ink : _cream),
          ),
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
    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(
          '${pct.round()}%',
          textAlign: TextAlign.center,
          style: Ui.title(size: 34).copyWith(color: color, shadows: _shadow),
        ),
        const SizedBox(height: 4),
        VoxelBar(
          value: pct / 100,
          height: 18,
          block: 14,
          color: color ?? UiPalette.better,
        ),
      ],
    );
  }

  /// Nothing while the round runs: the clearing stays free.
  Widget _footer() {
    Widget line(String text, TextStyle style) => Text(
      text,
      textAlign: TextAlign.center,
      maxLines: 2,
      overflow: TextOverflow.ellipsis,
      style: style.copyWith(shadows: _shadow),
    );
    Widget stack(Widget top, Widget button) => Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Flexible(child: top),
        const SizedBox(height: 4),
        SizedBox(width: 180, child: button),
      ],
    );
    final title = Ui.title(size: 15).copyWith(color: UiPalette.text);
    switch (_phase) {
      case _Phase.ready when _countdownOn:
        return line('Get ready …', title);
      case _Phase.ready:
        return stack(
          line(
            widget.guaranteedCatch
                ? 'Practice throw: hold the arrows to keep the zone on it.'
                : 'Hold the arrows to keep the zone on it.',
            Ui.dim(size: 12).copyWith(color: UiPalette.text),
          ),
          GoldButton('Ready!', height: 40, expand: true, onTap: _startRound),
        );
      case _Phase.running:
        return const SizedBox.shrink();
      case _Phase.rolling:
        return line('Rolling …', title);
      case _Phase.done:
        final caught = _caught ?? false;
        return stack(
          line(
            caught ? 'Caught!' : 'Got away.',
            title.copyWith(color: caught ? UiPalette.better : UiPalette.warn),
          ),
          GoldButton(
            'Done',
            height: 40,
            expand: true,
            onTap: () => Navigator.of(context).pop(caught),
          ),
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

/// A blocky voxel chevron, five rows of squares; [dir] -1 points left.
class _ChevronPainter extends CustomPainter {
  const _ChevronPainter(this.dir, this.color);
  final double dir;
  final Color color;

  @override
  void paint(Canvas canvas, Size size) {
    final u = size.height / 5;
    final paint = Paint()..color = color;
    for (var row = 0; row < 5; row++) {
      final k = 2 - (row - 2).abs();
      final x = dir > 0 ? k * u * 0.75 : size.width - k * u * 0.75 - u * 2;
      canvas.drawRect(Rect.fromLTWH(x, row * u, u * 2, u + 0.5), paint);
    }
  }

  @override
  bool shouldRepaint(_ChevronPainter old) =>
      old.dir != dir || old.color != color;
}
