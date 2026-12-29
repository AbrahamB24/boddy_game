import 'dart:async';
import 'dart:math' as math;

import 'package:flutter/material.dart' hide Text;

import '../theme/ui_kit.dart';
import '../theme/voxel_kit.dart' show vr, blockBox;
import 'feel.dart';
import 'game_text.dart';

/// THE call site for a one-line message.
///
/// History: switched OFF on 2026-08-29 (user: "bitte wirklich alle pop up
/// nachrichten ... löschen") and back ON on 2026-11-02 (user: "Meldungen
/// dürfen wieder kommen") — with the silence, every refusal in the game
/// (not enough goods, settlement full, no free slot…) had become a bare buzz
/// with no reason given.
///
/// Drawn as a small cream toast in the ROOT overlay rather than a
/// [SnackBar]: many screens here are plain routes without a [Scaffold] of
/// their own, and a SnackBar would then surface on whatever screen sits
/// underneath — or not at all above a dialog. One toast at a time: a new
/// message replaces the one showing.
extension SnackX on BuildContext {
  void snack(String message, {bool error = false}) =>
      _Toast.show(this, message, error: error);
}

class _Toast {
  static OverlayEntry? _entry;
  static Timer? _timer;

  /// Set while the showing toast fades out; flipping it starts the fade.
  static ValueNotifier<bool>? _leaving;

  static final bool _inTest = WidgetsBinding.instance.runtimeType
      .toString()
      .contains('TestWidgetsFlutterBinding');

  static void show(BuildContext context, String message, {bool error = false}) {
    if (message.trim().isEmpty) return;
    final overlay = Overlay.maybeOf(context, rootOverlay: true);
    if (overlay == null) return;
    _hide();
    // A refusal is HEARD (sound-pass 2026-12-10: 30 error toasts, many of them
    // in the guild, lair, teams and social screens, appeared without a sound).
    // Call sites that already played Feel.deny (or anything richer) a moment
    // ago are not doubled.
    if (error) Feel.denyUnlessAnswered();
    final leaving = ValueNotifier(false);
    _leaving = leaving;
    late final OverlayEntry entry;
    entry = OverlayEntry(
      builder: (_) => _ToastView(
        message: message,
        error: error,
        leaving: leaving,
        onGone: () {
          if (identical(_entry, entry)) _entry = null;
          if (entry.mounted) entry.remove();
        },
      ),
    );
    _entry = entry;
    overlay.insert(entry);
    // Under flutter_test a pending Timer fails the test it outlives, so the
    // toast simply stays up there (and can be found by `find.text`).
    if (_inTest) return;
    // Long enough to read a two-line refusal, short enough not to linger.
    final ms = 1800 + 35 * message.length.clamp(0, 120);
    _timer = Timer(Duration(milliseconds: ms), _fadeOut);
  }

  /// The timed end: the toast fades and sinks away instead of vanishing.
  static void _fadeOut() {
    _timer?.cancel();
    _timer = null;
    final leaving = _leaving;
    if (leaving != null) {
      leaving.value = true;
    } else {
      _hide();
    }
  }

  /// Instant removal: a new toast replaces the old one at once.
  static void _hide() {
    _timer?.cancel();
    _timer = null;
    _leaving = null;
    final entry = _entry;
    _entry = null;
    // The overlay it sat in may be gone already (route torn down, a test's
    // tree replaced) — removing from a dead overlay must not throw.
    if (entry != null && entry.mounted) entry.remove();
  }
}

class _ToastView extends StatefulWidget {
  final String message;
  final bool error;
  final ValueNotifier<bool> leaving;
  final VoidCallback onGone;
  const _ToastView({
    required this.message,
    required this.error,
    required this.leaving,
    required this.onGone,
  });

  @override
  State<_ToastView> createState() => _ToastViewState();
}

class _ToastViewState extends State<_ToastView>
    with SingleTickerProviderStateMixin {
  // In: 180 ms rise and fade (an error also shakes its head "no" over the
  // first 360 ms). Out: 160 ms fade and sink.
  late final AnimationController _in = AnimationController(
    vsync: this,
    duration: Duration(milliseconds: widget.error ? 360 : 180),
  )..forward();
  bool _out = false;

  @override
  void initState() {
    super.initState();
    widget.leaving.addListener(_onLeaving);
  }

  void _onLeaving() {
    if (!widget.leaving.value || _out || !mounted) return;
    setState(() => _out = true);
  }

  @override
  void dispose() {
    widget.leaving.removeListener(_onLeaving);
    _in.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final bottom = MediaQuery.paddingOf(context).bottom + 14;
    final reduced = MediaQuery.maybeDisableAnimationsOf(context) ?? false;
    final inMs = widget.error ? 360.0 : 180.0;
    return Positioned(
      left: 16,
      right: 16,
      bottom: bottom,
      child: IgnorePointer(
        child: Center(
          child: AnimatedOpacity(
            opacity: _out ? 0 : 1,
            duration: const Duration(milliseconds: 160),
            curve: Curves.easeIn,
            onEnd: () {
              if (_out) widget.onGone();
            },
            child: AnimatedSlide(
              offset: _out ? const Offset(0, .25) : Offset.zero,
              duration: const Duration(milliseconds: 160),
              curve: Curves.easeIn,
              child: AnimatedBuilder(
            animation: _in,
            builder: (context, child) {
              if (reduced) return child!;
              // The rise uses the first 180 ms whatever the total length.
              final ms = _in.value * inMs;
              final t = Curves.easeOutCubic.transform((ms / 180).clamp(0.0, 1.0));
              // A refusal shakes its head: three decaying swings.
              final p = _in.value;
              final dx = widget.error && p < 1
                  ? math.sin(p * 3 * 2 * math.pi) * 5 * (1 - p)
                  : 0.0;
              return Opacity(
                opacity: t,
                child: Transform.translate(
                  offset: Offset(dx, 12 * (1 - t)),
                  child: child,
                ),
              );
            },
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 520),
              child: Material(
                type: MaterialType.transparency,
                child: Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 14,
                    vertical: 9,
                  ),
                  decoration: blockBox(
                    gradient: const LinearGradient(
                      begin: Alignment.topCenter,
                      end: Alignment.bottomCenter,
                      colors: [UiPalette.tileTop, UiPalette.tileBottom],
                    ),
                    borderRadius: vr(12),
                    border: Border.all(
                      color: widget.error ? UiPalette.warn : UiPalette.tan,
                      width: 1.5,
                    ),
                    boxShadow: const [
                      BoxShadow(
                        color: Color(0x550B252A),
                        blurRadius: 10,
                        offset: Offset(0, 3),
                      ),
                    ],
                  ),
                  child: Text(
                    widget.message,
                    textAlign: TextAlign.center,
                    maxLines: 3,
                    overflow: TextOverflow.ellipsis,
                    style: TextStyle(
                      fontSize: 13,
                      fontWeight: FontWeight.w400,
                      color: widget.error ? UiPalette.warn : UiPalette.ink,
                    ),
                  ),
                ),
              ),
            ),
          ),
            ),
          ),
        ),
      ),
    );
  }
}
