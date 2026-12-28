import 'dart:async';
import 'dart:ui' as ui;

import 'package:flutter/rendering.dart';
import 'package:flutter/widgets.dart';

/// The picture the flags and banners on the buildings carry (user 2026-12-25:
/// "Flaggen ohne eigene Bedeutung zeigen die Gildenfahne oder den Avatar des
/// Spielers"). The Blender bake leaves a plain white plate on every such flag
/// (an [AnimKind.frameCycleEmblem] layer) and the painter fills that plate with
/// [image] at run time, so the picture is always the player's CURRENT guild
/// crest or portrait and never needs a re-bake.
class FlagEmblem {
  FlagEmblem._();
  static final FlagEmblem instance = FlagEmblem._();

  /// Null until a source is captured: the plate then stays a plain gold plate.
  final ValueNotifier<ui.Image?> image = ValueNotifier<ui.Image?>(null);

  void set(ui.Image? img) {
    final old = image.value;
    image.value = img;
    if (old != null && old != img) old.dispose();
  }

  /// A test/preview hook: draws [paint] onto a [px] x [px] picture.
  static Future<ui.Image> draw(
    int px,
    void Function(Canvas canvas, Size size) paint,
  ) {
    final rec = ui.PictureRecorder();
    final c = Canvas(rec);
    paint(c, Size(px.toDouble(), px.toDouble()));
    return rec.endRecording().toImage(px, px);
  }
}

/// Lives somewhere in the settlement screen's tree (off to the side, invisible
/// to the player): draws [child] — the guild crest or the portrait — and hands
/// a picture of it to [FlagEmblem]. A portrait loads its sprite asynchronously,
/// so it is captured a few times until the picture has settled.
class FlagEmblemHost extends StatefulWidget {
  final Widget? child;

  /// Changes whenever the source changes (guild joined, portrait picked).
  final Object? sourceKey;

  const FlagEmblemHost({super.key, required this.child, this.sourceKey});

  @override
  State<FlagEmblemHost> createState() => _FlagEmblemHostState();
}

class _FlagEmblemHostState extends State<FlagEmblemHost> {
  static const double _px = 96;
  final GlobalKey _boundary = GlobalKey();
  Timer? _timer;
  int _tries = 0;

  @override
  void initState() {
    super.initState();
    _schedule();
  }

  @override
  void didUpdateWidget(FlagEmblemHost old) {
    super.didUpdateWidget(old);
    if (old.sourceKey != widget.sourceKey) _schedule();
  }

  void _schedule() {
    _timer?.cancel();
    _tries = 0;
    if (widget.child == null) {
      FlagEmblem.instance.set(null);
      return;
    }
    // 0.4 s, 1.2 s, 2.5 s, 5 s: a sprite that arrives late is still caught.
    const waits = [400, 800, 1300, 2500];
    void next() {
      if (!mounted || _tries >= waits.length) return;
      _timer = Timer(Duration(milliseconds: waits[_tries]), () async {
        _tries++;
        await _capture();
        next();
      });
    }

    next();
  }

  Future<void> _capture() async {
    final ro = _boundary.currentContext?.findRenderObject();
    if (ro is! RenderRepaintBoundary || ro.debugNeedsPaint) return;
    try {
      final img = await ro.toImage(pixelRatio: 1.0);
      if (!mounted) {
        img.dispose();
        return;
      }
      FlagEmblem.instance.set(img);
    } catch (_) {
      // not painted yet: the next try
    }
  }

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final child = widget.child;
    if (child == null) return const SizedBox.shrink();
    return IgnorePointer(
      child: SizedBox(
        width: _px,
        height: _px,
        child: RepaintBoundary(
          key: _boundary,
          child: SizedBox(width: _px, height: _px, child: child),
        ),
      ),
    );
  }
}
