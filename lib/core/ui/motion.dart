import 'dart:math' as math;

import 'package:flutter/material.dart';

/// THE APP'S QUIET MOTION KIT (user 2026-12-06, "Animationen ohne Überladung").
///
/// Four small things, all one-shot reactions (no loops):
///  * [FxAppear]  — a list entry fades in and slides up, staggered by index.
///  * [FxCounter] — a figure rolls to its new value after a JUMP (a reward, a
///    sale), but follows the slow per-tick drift without any animation.
///  * [FxTarget]  — marks a widget as the landing spot of [ResourceFlow].
///  * [ResourceFlow] — a few small blocks fly from the tapped button to the
///    resource cell and the cell pulses once when they land.
///
/// Rules: micro feedback 80-150 ms, transitions 200-300 ms, rewards up to ~1 s.
/// Everything is skipped when the system asks for reduced motion.
abstract final class Motion {
  static bool reduced(BuildContext context) =>
      MediaQuery.maybeDisableAnimationsOf(context) ?? false;
}

// ── Staggered appearance ───────────────────────────────────────────────────

/// Fades [child] in while it slides up a few pixels. [index] staggers the
/// start by 30 ms per entry, capped at 8 entries so a long list never makes
/// anyone wait. Plays once, when the widget first mounts.
class FxAppear extends StatefulWidget {
  final Widget child;
  final int index;
  final double rise;

  const FxAppear({super.key, required this.child, this.index = 0, this.rise = 10});

  @override
  State<FxAppear> createState() => _FxAppearState();
}

class _FxAppearState extends State<FxAppear>
    with SingleTickerProviderStateMixin {
  // The stagger lives inside ONE controller run (no timers): the first
  // [delay] ms of it are the wait, the last 240 ms the move.
  late final int _delay = 30 * math.min(widget.index, 8);
  late final AnimationController _c = AnimationController(
    vsync: this,
    duration: Duration(milliseconds: 240 + _delay),
  );
  late final Animation<double> _t = CurvedAnimation(
    parent: _c,
    curve: Interval(
      _delay / (240 + _delay),
      1,
      curve: Curves.easeOutCubic,
    ),
  );

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_c.status != AnimationStatus.dismissed) return;
    if (Motion.reduced(context)) {
      _c.value = 1;
    } else {
      _c.forward();
    }
  }

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => AnimatedBuilder(
    animation: _t,
    child: widget.child,
    builder: (context, child) => Opacity(
      opacity: _t.value,
      child: Transform.translate(
        offset: Offset(0, (1 - _t.value) * widget.rise),
        child: child,
      ),
    ),
  );
}

// ── Page swap ──────────────────────────────────────────────────────────────

/// A short cross-fade when the page under a tab/rail changes ([id] is the
/// page), so switching pages no longer cuts hard. 150 ms in, the old page
/// fades out faster; both keep the slot's own constraints (passthrough), so a
/// page that fills its slot still fills it during the fade. Instant with
/// reduced motion.
class FxSwap extends StatelessWidget {
  final Object id;
  final Widget child;
  const FxSwap({super.key, required this.id, required this.child});

  @override
  Widget build(BuildContext context) {
    if (Motion.reduced(context)) return child;
    return AnimatedSwitcher(
      duration: const Duration(milliseconds: 150),
      reverseDuration: const Duration(milliseconds: 90),
      switchInCurve: Curves.easeOut,
      switchOutCurve: Curves.easeIn,
      layoutBuilder: (current, previous) => Stack(
        fit: StackFit.passthrough,
        alignment: Alignment.topLeft,
        children: [...previous, if (current != null) current],
      ),
      child: KeyedSubtree(key: ValueKey(id), child: child),
    );
  }
}

// ── Refusal nudge ──────────────────────────────────────────────────────────

/// Shakes [child] sideways ("no") each time [trigger] changes to a new
/// non-zero value: three decaying swings over 280 ms. For a control that was
/// tapped but cannot act (too little AP, nothing to claim). Never blocks input.
class FxNudge extends StatefulWidget {
  final int trigger;
  final Widget child;
  const FxNudge({super.key, required this.trigger, required this.child});

  @override
  State<FxNudge> createState() => _FxNudgeState();
}

class _FxNudgeState extends State<FxNudge> with SingleTickerProviderStateMixin {
  late final AnimationController _c = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 280),
  );

  @override
  void didUpdateWidget(FxNudge old) {
    super.didUpdateWidget(old);
    if (widget.trigger != old.trigger &&
        widget.trigger != 0 &&
        !Motion.reduced(context)) {
      _c.forward(from: 0);
    }
  }

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => AnimatedBuilder(
    animation: _c,
    child: widget.child,
    builder: (context, child) {
      final p = _c.value;
      final dx = _c.isAnimating ? math.sin(p * 3 * 2 * math.pi) * 4 * (1 - p) : 0.0;
      return Transform.translate(offset: Offset(dx, 0), child: child);
    },
  );
}

// ── Rolling figure ─────────────────────────────────────────────────────────

/// Builds [builder] with a value that rolls to [value] when it JUMPS by more
/// than [jump]; smaller changes (the per-tick production drift) are shown at
/// once. A jump also gives the figure one small scale pulse.
class FxCounter extends StatefulWidget {
  final double value;
  final double jump;
  final Widget Function(BuildContext context, double shown) builder;

  /// Registered under this id so [ResourceFlow] can pulse it on landing.
  final String? flowId;

  const FxCounter({
    super.key,
    required this.value,
    required this.builder,
    this.jump = 3,
    this.flowId,
  });

  @override
  State<FxCounter> createState() => _FxCounterState();
}

class _FxCounterState extends State<FxCounter>
    with SingleTickerProviderStateMixin {
  late final AnimationController _c = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 520),
  );
  double _from = 0;
  double _to = 0;
  bool _rolling = false;

  @override
  void initState() {
    super.initState();
    _from = _to = widget.value;
    _c.addStatusListener((s) {
      if (s == AnimationStatus.completed) _rolling = false;
    });
    if (widget.flowId != null) ResourceFlow._pulsers[widget.flowId!] = pulse;
  }

  /// Landing of a flown block: a small pop without rolling.
  void pulse() {
    if (!mounted || Motion.reduced(context)) return;
    _pop = 1;
    setState(() {});
    Future.delayed(const Duration(milliseconds: 160), () {
      if (mounted) setState(() => _pop = 0);
    });
  }

  double _pop = 0;

  @override
  void didUpdateWidget(FxCounter old) {
    super.didUpdateWidget(old);
    final delta = widget.value - _shown;
    if (widget.value == old.value) return;
    if (delta.abs() > widget.jump && !Motion.reduced(context)) {
      _from = _shown;
      _to = widget.value;
      _rolling = true;
      _c.forward(from: 0);
    } else if (!_rolling) {
      _from = _to = widget.value;
    } else {
      _to = widget.value;
    }
  }

  double get _shown => _rolling
      ? _from + (_to - _from) * Curves.easeOutCubic.transform(_c.value)
      : _to;

  @override
  void dispose() {
    if (widget.flowId != null &&
        ResourceFlow._pulsers[widget.flowId!] == pulse) {
      ResourceFlow._pulsers.remove(widget.flowId!);
    }
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => AnimatedBuilder(
    animation: _c,
    builder: (context, _) {
      final rolling = _rolling && _c.isAnimating;
      final bump = rolling ? math.sin(_c.value * math.pi) * 0.08 : 0.0;
      return AnimatedScale(
        scale: 1 + bump + _pop * 0.1,
        duration: const Duration(milliseconds: 120),
        curve: Curves.easeOut,
        child: widget.builder(context, _shown),
      );
    },
  );
}

// ── Resource flow ──────────────────────────────────────────────────────────

/// Marks the landing spot of a resource's flown blocks.
class FxTarget extends StatefulWidget {
  final String id;
  final Widget child;
  const FxTarget({super.key, required this.id, required this.child});

  @override
  State<FxTarget> createState() => _FxTargetState();
}

class _FxTargetState extends State<FxTarget> {
  @override
  void initState() {
    super.initState();
    ResourceFlow._targets[widget.id] = this;
  }

  @override
  void dispose() {
    if (ResourceFlow._targets[widget.id] == this) {
      ResourceFlow._targets.remove(widget.id);
    }
    super.dispose();
  }

  Offset? get _center {
    final box = context.findRenderObject();
    if (!mounted || box is! RenderBox || !box.hasSize || !box.attached) {
      return null;
    }
    return box.localToGlobal(box.size.center(Offset.zero));
  }

  @override
  Widget build(BuildContext context) => widget.child;
}

/// Small blocks fly from where the player just tapped to the resource cell.
abstract final class ResourceFlow {
  static final Map<String, _FxTargetState> _targets = {};
  static final Map<String, VoidCallback> _pulsers = {};

  /// Where the last press started (set by [Pressable]) — the origin of a flight.
  static Offset? lastTap;

  static const Map<String, Color> _colors = {
    'wood': Color(0xFFD8A060),
    'stone': Color(0xFFCCC3B9),
    'fish': Color(0xFF7FC8E8),
    'gold': Color(0xFFFFD96A),
  };

  /// Flies a few blocks per resource in [rewards] (id → amount) to its cell.
  /// Safe to call after an `await`: pass the [context] you captured, it only
  /// needs to find the root overlay once, right here.
  static void fly(BuildContext context, Map<String, num> rewards) {
    if (Motion.reduced(context)) return;
    final from = lastTap;
    if (from == null) return;
    final overlay = Overlay.maybeOf(context, rootOverlay: true);
    if (overlay == null) return;
    var n = 0;
    for (final e in rewards.entries) {
      if (e.value <= 0) continue;
      final target = _targets[e.key]?._center;
      if (target == null) continue;
      _launch(
        overlay,
        from,
        target,
        e.key,
        _colors[e.key] ?? const Color(0xFFCDBCA8),
        delay: 120 * n++,
      );
    }
  }

  static void _launch(
    OverlayState overlay,
    Offset from,
    Offset to,
    String id,
    Color color, {
    required int delay,
  }) {
    late OverlayEntry entry;
    entry = OverlayEntry(
      builder: (_) => _FlowLayer(
        from: from,
        to: to,
        color: color,
        delay: delay,
        onLand: () => _pulsers[id]?.call(),
        onDone: () => entry.remove(),
      ),
    );
    overlay.insert(entry);
  }
}

class _FlowLayer extends StatefulWidget {
  final Offset from, to;
  final Color color;
  final int delay;
  final VoidCallback onLand, onDone;

  const _FlowLayer({
    required this.from,
    required this.to,
    required this.color,
    required this.delay,
    required this.onLand,
    required this.onDone,
  });

  @override
  State<_FlowLayer> createState() => _FlowLayerState();
}

class _FlowLayerState extends State<_FlowLayer>
    with SingleTickerProviderStateMixin {
  static const _blocks = 5;
  static const _stagger = 0.09; // fraction of the whole run between blocks
  late final AnimationController _c = AnimationController(
    vsync: this,
    duration: Duration(milliseconds: 520 + (_blocks - 1) * 70),
  );
  bool _landed = false;

  @override
  void initState() {
    super.initState();
    Future.delayed(Duration(milliseconds: widget.delay), () {
      if (mounted) _c.forward();
    });
    _c.addListener(() {
      if (!_landed && _c.value > 0.55) {
        _landed = true;
        widget.onLand();
      }
    });
    _c.addStatusListener((s) {
      if (s == AnimationStatus.completed) widget.onDone();
    });
  }

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => IgnorePointer(
    child: AnimatedBuilder(
      animation: _c,
      builder: (context, _) => CustomPaint(
        size: Size.infinite,
        painter: _FlowPainter(
          widget.from,
          widget.to,
          widget.color,
          _c.value,
          _blocks,
          _stagger,
        ),
      ),
    ),
  );
}

class _FlowPainter extends CustomPainter {
  final Offset from, to;
  final Color color;
  final double t;
  final int blocks;
  final double stagger;

  _FlowPainter(this.from, this.to, this.color, this.t, this.blocks, this.stagger);

  @override
  void paint(Canvas canvas, Size size) {
    // A bow to one side, so the blocks arc instead of flying in a line.
    final mid = Offset.lerp(from, to, .5)! +
        Offset(0, -math.min(90.0, (from - to).distance * .3));
    final span = 1 - stagger * (blocks - 1);
    for (var i = 0; i < blocks; i++) {
      final k = ((t - i * stagger) / span).clamp(0.0, 1.0);
      if (k <= 0 || k >= 1) continue;
      final e = Curves.easeInCubic.transform(k);
      final a = Offset.lerp(from, mid, e)!;
      final b = Offset.lerp(mid, to, e)!;
      final p = Offset.lerp(a, b, e)!;
      final s = 7.0 * (1 - .35 * e);
      final r = Rect.fromCenter(center: p, width: s, height: s);
      canvas.drawRect(r.shift(const Offset(1, 1)), Paint()..color = const Color(0x66000000));
      canvas.drawRect(r.inflate(1), Paint()..color = const Color(0xFF3C2410));
      canvas.drawRect(r, Paint()..color = color);
    }
  }

  @override
  bool shouldRepaint(_FlowPainter old) => old.t != t;
}

// ── Tap reaction and check-mark pop ────────────────────────────────────────

/// A small squash-and-hop when the child is touched — a monster that notices
/// you. Listens to raw pointers, so it never takes a tap from the child.
class FxHop extends StatefulWidget {
  final Widget child;
  const FxHop({super.key, required this.child});

  @override
  State<FxHop> createState() => _FxHopState();
}

class _FxHopState extends State<FxHop> with SingleTickerProviderStateMixin {
  late final AnimationController _c = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 420),
  );

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Listener(
    behavior: HitTestBehavior.translucent,
    onPointerDown: (_) {
      if (_c.isAnimating || Motion.reduced(context)) return;
      _c.forward(from: 0);
    },
    child: AnimatedBuilder(
      animation: _c,
      child: widget.child,
      builder: (context, child) {
        final t = _c.value;
        // First 20 %: squash down; then a hop up and back; a tiny settle.
        final squash = t < .2 ? math.sin(t / .2 * math.pi / 2) : 1 - ((t - .2) / .3).clamp(0.0, 1.0);
        final hop = t < .2 ? 0.0 : math.sin(((t - .2) / .8).clamp(0.0, 1.0) * math.pi);
        return Transform.translate(
          offset: Offset(0, -10 * hop),
          child: Transform.scale(
            alignment: Alignment.bottomCenter,
            scaleX: 1 + .05 * squash - .03 * hop,
            scaleY: 1 - .07 * squash + .05 * hop,
            child: child,
          ),
        );
      },
    ),
  );
}

/// Pops [child] in from nothing with a small overshoot, once, on first build
/// — a check mark landing.
class FxPop extends StatelessWidget {
  final Widget child;
  const FxPop({super.key, required this.child});

  @override
  Widget build(BuildContext context) {
    if (Motion.reduced(context)) return child;
    return TweenAnimationBuilder<double>(
      tween: Tween(begin: 0, end: 1),
      duration: const Duration(milliseconds: 380),
      curve: Curves.easeOutBack,
      builder: (_, v, c) => Transform.scale(scale: v, child: c),
      child: child,
    );
  }
}
