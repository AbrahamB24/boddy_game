import 'dart:math' as math;
import 'dart:typed_data';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';

import '../data/building_model.dart';
import 'ambient_gate.dart';
import 'flag_emblem.dart';
import 'day_night.dart';
import 'building_icon.dart';
import 'building_life.dart';

/// A building on the MAP whose model has moving parts (user 2026-11-03:
/// "Kleider wiegen sich im Wind, Blumen wanken, Licht flackert").
///
/// Draws three things into one canvas, on [AmbientClock]:
///  1. the base picture — the render with every swaying part CUT OUT
///     (`<id>_base.webp`), so a part that moves never also stands still
///     behind itself;
///  2. each swaying/bobbing part from the building's atlas, leaned about its
///     own pivot;
///  3. the light layers, added on top (BlendMode.plus) with a breathing or
///     flickering strength.
///
/// Everywhere else (build menu, dialogs, an unfinished or paused building)
/// the ordinary still picture is shown through [BuildingIcon] — it still has
/// every part in it.
///
/// Sized like [BuildingIcon] with `anchorBottomOverflowTop`: [width] wide,
/// as tall as the picture's own aspect says.
class AnimatedBuildingArt extends StatefulWidget {
  final String defId;
  final BuildingAnimSpec spec;
  final double width;

  /// Distinct per placed building, so a row of houses never sways in step.
  final int phaseSeed;

  /// The NIGHT-LIGHT pass: draws only the light layers (windows, lanterns)
  /// and only at night, with a halo. The map stacks it ABOVE the night
  /// multiply so lights shine instead of being darkened with everything else.
  final bool lightsOnly;

  /// Where on the map canvas this art can draw (see [ambientAreaOf]) — with
  /// an [AmbientView] above it, the clock ticks are skipped while that area
  /// is far off screen. Null: always ticks.
  final Rect? ambientArea;

  /// Whether this paints on a layer of its own — see
  /// [BuildingLife.isolated]; the map passes false and gives the whole tile
  /// one layer.
  final bool isolated;

  const AnimatedBuildingArt({
    super.key,
    required this.defId,
    required this.spec,
    required this.width,
    required this.phaseSeed,
    this.lightsOnly = false,
    this.ambientArea,
    this.isolated = true,
  });

  /// The base picture's provider, at the same decode width the widget uses —
  /// for the loading screen's precache (a different key would decode twice;
  /// see BuildingIcon.providerFor).
  static ImageProvider baseProvider(
    BuildContext context,
    String defId,
    BuildingAnimSpec spec,
    double width,
  ) {
    final w = BuildingIcon.decodeWidthFor(context, width);
    return ResizeImage.resizeIfNeeded(w, null, AssetImage(spec.baseAsset(defId)));
  }

  static ImageProvider atlasProvider(String defId) =>
      AssetImage(BuildingAnimSpec.atlasAsset(defId));

  @override
  State<AnimatedBuildingArt> createState() => _AnimatedBuildingArtState();
}

class _AnimatedBuildingArtState extends State<AnimatedBuildingArt> {
  ImageStream? _baseStream, _atlasStream;
  ImageStreamListener? _baseL, _atlasL;
  ui.Image? _base, _atlas;
  bool _retained = false;

  /// The painter's repaint signal: the clock, minus the ticks while this art
  /// is far off screen (see [AmbientGate]).
  /// The night-light pass draws nothing by day ([_AnimPainter.paint] returns
  /// at `nightK() <= 0.02`), so it lets a tick through only while it has
  /// something to draw — plus the one tick after, which clears the picture.
  late final AmbientGate _gate = AmbientGate(
    AmbientClock.instance,
    when: widget.lightsOnly ? _nightTick : null,
  );
  bool _litLastTick = true;

  bool _nightTick() {
    final lit = nightK() > 0.02;
    final pass = lit || _litLastTick;
    _litLastTick = lit;
    return pass;
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final visible = TickerMode.valuesOf(context).enabled;
    if (visible && !_retained) {
      _retained = true;
      AmbientClock.instance.retain();
    } else if (!visible && _retained) {
      _retained = false;
      AmbientClock.instance.release();
    }
    _gate.attach(AmbientView.of(context), widget.ambientArea);
    _resolve();
  }

  @override
  void didUpdateWidget(AnimatedBuildingArt old) {
    super.didUpdateWidget(old);
    if (old.ambientArea != widget.ambientArea) {
      _gate.attach(AmbientView.of(context), widget.ambientArea);
    }
    if (old.defId != widget.defId || old.width != widget.width) _resolve();
  }

  void _resolve() {
    final cfg = createLocalImageConfiguration(context);
    final base = AnimatedBuildingArt.baseProvider(
      context,
      widget.defId,
      widget.spec,
      widget.width,
    ).resolve(cfg);
    if (base.key != _baseStream?.key) {
      if (_baseL != null) _baseStream?.removeListener(_baseL!);
      _baseStream = base;
      _baseL = ImageStreamListener((info, _) {
        if (mounted) setState(() => _base = info.image);
      });
      base.addListener(_baseL!);
    }
    final atlas = AnimatedBuildingArt.atlasProvider(widget.defId).resolve(cfg);
    if (atlas.key != _atlasStream?.key) {
      if (_atlasL != null) _atlasStream?.removeListener(_atlasL!);
      _atlasStream = atlas;
      _atlasL = ImageStreamListener((info, _) {
        if (mounted) setState(() => _atlas = info.image);
      });
      atlas.addListener(_atlasL!);
    }
  }

  @override
  void dispose() {
    if (_baseL != null) _baseStream?.removeListener(_baseL!);
    if (_atlasL != null) _atlasStream?.removeListener(_atlasL!);
    if (_retained) {
      _retained = false;
      AmbientClock.instance.release();
    }
    _gate.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final size = Size(widget.width, widget.width * widget.spec.aspect);
    final base = _base;
    if (base == null) return SizedBox.fromSize(size: size);
    final paint = CustomPaint(
      size: size,
      painter: _AnimPainter(
        clock: AmbientClock.instance,
        repaint: _gate,
        base: base,
        atlas: _atlas,
        spec: widget.spec,
        seed: widget.phaseSeed,
        lightsOnly: widget.lightsOnly,
      ),
    );
    return IgnorePointer(
      child: widget.isolated ? RepaintBoundary(child: paint) : paint,
    );
  }
}

class _AnimPainter extends CustomPainter {
  final AmbientClock clock;
  final ui.Image base;
  final ui.Image? atlas;
  final BuildingAnimSpec spec;
  final int seed;
  final bool lightsOnly;

  _AnimPainter({
    required this.clock,
    Listenable? repaint,
    required this.base,
    required this.atlas,
    required this.spec,
    required this.seed,
    this.lightsOnly = false,
  }) : super(repaint: repaint ?? clock);

  static final Paint _img = Paint()..filterQuality = FilterQuality.medium;
  static final Paint _light = Paint()
    ..filterQuality = FilterQuality.medium
    ..blendMode = BlendMode.plus;

  // ── Night lights (lightsOnly) ──
  // Lights are drawn in a pass ABOVE the night multiply, so they are not
  // darkened with the rest of the map and keep their warm colour. Any light
  // layer's brightness becomes lamp-orange (rgb is the sum of the source's
  // channels), and a blurred second draw gives a halo.
  static final ColorFilter _warm = ColorFilter.matrix(<double>[
    0.45, 0.45, 0.45, 0, 0, //
    0.26, 0.26, 0.26, 0, 0, //
    0.08, 0.08, 0.08, 0, 0, //
    0, 0, 0, 1, 0, //
  ]);
  static final ColorFilter _haloGain = ColorFilter.matrix(<double>[
    1, 0, 0, 0, 0, //
    0, 1, 0, 0, 0, //
    0, 0, 1, 0, 0, //
    0, 0, 0, 4, 0, //
  ]);
  static final Paint _haloLayer = Paint()
    ..blendMode = BlendMode.plus
    ..colorFilter = _haloGain;
  static final Paint _haloDraw = Paint()
    ..filterQuality = FilterQuality.medium
    ..colorFilter = _warm;
  static double _haloSigma = -1;
  final List<(Rect, Rect, double)> _halo = [];

  void _lit(Canvas canvas, ui.Image a, Rect src, Rect dst, double alpha) {
    _light.color = Color.fromRGBO(255, 255, 255, alpha.clamp(0.0, 1.0));
    canvas.drawImageRect(a, src, dst, _light);
    _halo.add((src, dst, alpha));
  }

  void _paintHalo(Canvas canvas, ui.Image a, double w) {
    if (_halo.isEmpty) return;
    var bounds = _halo.first.$2;
    for (final h in _halo) {
      bounds = bounds.expandToInclude(h.$2);
    }
    final sigma = (w * 0.012).clamp(1.5, 14.0);
    if ((sigma - _haloSigma).abs() > 0.01) {
      _haloSigma = sigma;
      _haloLayer.imageFilter = ui.ImageFilter.blur(
        sigmaX: sigma,
        sigmaY: sigma,
        tileMode: TileMode.decal,
      );
    }
    canvas.saveLayer(bounds.inflate(sigma * 3), _haloLayer);
    for (final h in _halo) {
      _haloDraw.color = Color.fromRGBO(
        255, 255, 255, h.$3.clamp(0.0, 1.0));
      canvas.drawImageRect(a, h.$1, h.$2, _haloDraw);
    }
    canvas.restore();
    _halo.clear();
  }

  /// The flag's plate: the baked white plate gives the SHAPE (it waves with the cloth) and the
  /// shading; the picture is the player's crest or portrait, cut to that shape. Without a
  /// picture the plate stays plain gold.
  static final Paint _embMul = Paint()
    ..blendMode = BlendMode.modulate
    ..filterQuality = FilterQuality.medium;
  static final Paint _embIn = Paint()
    ..blendMode = BlendMode.srcIn
    ..filterQuality = FilterQuality.medium;
  static final Paint _embGold = Paint()
    ..filterQuality = FilterQuality.medium
    ..colorFilter = const ColorFilter.mode(Color(0xFFD9A233), BlendMode.modulate);

  void _paintEmblem(Canvas canvas, ui.Image a, Rect src, Rect dst, double alpha) {
    final pic = FlagEmblem.instance.image.value;
    if (pic == null) {
      canvas.drawImageRect(a, src, dst, _embGold);
      return;
    }
    canvas.saveLayer(
      dst.inflate(2),
      Paint()..color = Color.fromRGBO(255, 255, 255, alpha),
    );
    canvas.drawImageRect(a, src, dst, _img);
    canvas.drawImageRect(
      pic,
      Rect.fromLTWH(0, 0, pic.width.toDouble(), pic.height.toDouble()),
      dst,
      _embIn,
    );
    canvas.drawImageRect(a, src, dst, _embMul);
    canvas.restore();
  }

  void _paintLights(Canvas canvas, Size size, double night) {
    final a = atlas;
    if (a == null) return;
    final w = size.width, h = size.height;
    final tb = clock.seconds + (seed % 997) * 0.37;
    _light.colorFilter = _warm;
    for (final L in spec.layers) {
      if (L.kind != AnimKind.glow && L.kind != AnimKind.flicker) continue;
      final src = Rect.fromLTWH(L.sx, L.sy, L.sw, L.sh);
      final dst = Rect.fromLTWH(L.l * w, L.t * h, L.w * w, L.h * h);
      final wave = 2 * math.pi * tb / L.period + L.phase;
      final double k;
      if (L.kind == AnimKind.glow) {
        k = 0.5 + 0.5 * math.sin(wave);
      } else {
        final n =
            math.sin(tb * 7.3 + L.phase) * 0.45 +
            math.sin(tb * 12.9 + L.phase * 2) * 0.35 +
            math.sin(tb * 3.1 + L.phase * 3) * 0.2;
        k = (0.55 + 0.45 * n).clamp(0.0, 1.0);
      }
      // A steady lit window with a slight breath, a lantern with a flicker.
      _lit(canvas, a, src, dst, (0.7 + 0.3 * k) * night);
    }
    _light.colorFilter = null;
    _paintHalo(canvas, a, w);
  }

  @override
  void paint(Canvas canvas, Size size) {
    if (lightsOnly) {
      final night = nightK();
      if (night > 0.02) _paintLights(canvas, size, night);
      return;
    }
    final w = size.width, h = size.height;
    canvas.drawImageRect(
      base,
      Rect.fromLTWH(0, 0, base.width.toDouble(), base.height.toDouble()),
      Offset.zero & size,
      _img,
    );
    final a = atlas;
    if (a == null) return;
    final t = clock.seconds;
    // A per-building offset in time, not just in phase: two houses with the
    // same layers would otherwise lean together all day.
    final tb = t + (seed % 997) * 0.37;
    for (final L in spec.layers) {
      final src = Rect.fromLTWH(L.sx, L.sy, L.sw, L.sh);
      final dst = Rect.fromLTWH(L.l * w, L.t * h, L.w * w, L.h * h);
      final wave = 2 * math.pi * tb / L.period + L.phase;
      switch (L.kind) {
        case AnimKind.sway:
          // A gust on top of the swing: wind is not a metronome.
          final s =
              L.amp * (math.sin(wave) * 0.75 + math.sin(wave * 2.7 + 1.3) * 0.25);
          final px = L.px * w, py = L.py * h;
          canvas
            ..save()
            ..translate(px, py)
            ..transform(_shearX(s))
            ..translate(-px, -py)
            ..drawImageRect(a, src, dst, _img)
            ..restore();
        case AnimKind.rock:
          final px = L.px * w, py = L.py * h;
          // A boat on water: a slow roll with an uneven swell on top, the hull
          // lifting and sinking with it, and a small sideways give.
          final swell = math.sin(wave * 0.41 + 1.1);
          final roll = L.amp * (math.sin(wave) * 0.7 + swell * 0.3);
          final heave = L.amp * w * 0.25 * (math.sin(wave * 2 + 0.6) * 0.5 + swell * 0.5);
          canvas
            ..save()
            ..translate(px + roll * w * 0.12, py + heave)
            ..rotate(roll)
            ..translate(-px, -py)
            ..drawImageRect(a, src, dst, _img)
            ..restore();
        case AnimKind.bob:
          final dy = L.amp * w * math.sin(wave);
          canvas.drawImageRect(a, src, dst.shift(Offset(0, dy)), _img);
        case AnimKind.frameCycle:
          final count = L.py.round();
          final pos = ((tb / L.period) % 1.0) * count;
          final i0 = pos.floor().clamp(0, count - 1);
          final fr = pos - i0;
          final idx = L.px.round();
          if (idx == i0) {
            canvas.drawImageRect(a, src, dst, _img);
          } else if (idx == (i0 + 1) % count && fr > 0.004) {
            final pp = Paint()
              ..filterQuality = FilterQuality.medium
              ..color = Color.fromRGBO(255, 255, 255, fr);
            canvas.drawImageRect(a, src, dst, pp);
          }
        case AnimKind.frameCycleEmblem:
          final count = L.py.round();
          final pos = ((tb / L.period) % 1.0) * count;
          final i0 = pos.floor().clamp(0, count - 1);
          final fr = pos - i0;
          final idx = L.px.round();
          final double alpha;
          if (idx == i0) {
            alpha = 1.0;
          } else if (idx == (i0 + 1) % count && fr > 0.004) {
            alpha = fr;
          } else {
            break;
          }
          _paintEmblem(canvas, a, src, dst, alpha);
        case AnimKind.frame || AnimKind.frameLoad || AnimKind.frameRope:
          // A flip-book played smoothly: the pose below the current position at full
          // strength, the next one faded in over it by the fraction in between.
          final count = L.py.round();
          final pos = (0.5 + 0.5 * math.sin(2 * math.pi * tb / L.period)) * (count - 1);
          final i0 = pos.floor().clamp(0, count - 1);
          final fr = pos - i0;
          final idx = L.px.round();
          final Paint pp;
          if (idx == i0) {
            pp = _img;
          } else if (idx == i0 + 1 && fr > 0.004) {
            pp = Paint()
              ..filterQuality = FilterQuality.medium
              ..color = Color.fromRGBO(255, 255, 255, fr);
          } else {
            break;
          }
          if (L.kind == AnimKind.frame) {
            canvas.drawImageRect(a, src, dst, pp);
            break;
          }
          // the hoist: down and up again, a good deal slower than the slew
          final dy = L.amp * w * (0.5 - 0.5 * math.cos(2 * math.pi * tb / (L.period * 0.55)));
          if (L.kind == AnimKind.frameLoad) {
            canvas.drawImageRect(a, src, dst.shift(Offset(0, dy)), pp);
          } else {
            canvas
              ..save()
              ..translate(dst.left, dst.top)
              ..scale(1, 1 + dy / dst.height)
              ..translate(-dst.left, -dst.top)
              ..drawImageRect(a, src, dst, pp)
              ..restore();
          }
        case AnimKind.glow:
          final k = 0.5 + 0.5 * math.sin(wave);
          _light.color = Color.fromRGBO(255, 255, 255, (L.amp * k).clamp(0, 1));
          canvas.drawImageRect(a, src, dst, _light);
        case AnimKind.flicker:
          // Three incommensurate sines: never repeats visibly, never smooth.
          final n =
              math.sin(tb * 7.3 + L.phase) * 0.45 +
              math.sin(tb * 12.9 + L.phase * 2) * 0.35 +
              math.sin(tb * 3.1 + L.phase * 3) * 0.2;
          final k = (0.55 + 0.45 * n).clamp(0.0, 1.0);
          _light.color = Color.fromRGBO(255, 255, 255, (L.amp * k).clamp(0, 1));
          canvas.drawImageRect(a, src, dst, _light);
      }
    }
  }

  static Float64List _shearX(double s) => Float64List.fromList([
    1, 0, 0, 0, //
    s, 1, 0, 0, //
    0, 0, 1, 0, //
    0, 0, 0, 1, //
  ]);

  @override
  bool shouldRepaint(_AnimPainter old) =>
      old.base != base || old.atlas != atlas || old.spec != spec || old.lightsOnly != lightsOnly;
}
