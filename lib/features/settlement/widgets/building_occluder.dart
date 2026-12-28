import 'dart:typed_data';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';

import '../data/iso_grid.dart' show viewFootprint, worldToView;
import 'road_walkers.dart';

/// The depth map a model with walkways ships beside its picture
/// (tool/blender/depth_pass.py): one grey value per pixel, 0 where the
/// picture is empty, else 1..255 for how far FORWARD the ground under that
/// pixel's surface lies — 1 at the footprint's back corner, 255 at its front
/// corner, i.e. (gx + gy) / (gridW + gridH) of the placed footprint.
String buildingDepthAsset(String artId) =>
    'assets/images/buildings/${artId}_depth.png';

/// A monster walking INSIDE a building (the Castle's yard, user 2026-11-03:
/// "Manchmal sind sie über Gebäuden, obwohl sie dahinter sein sollten"),
/// with every part of it CUT AWAY where the building stands in front of its
/// feet.
///
/// The map draws the building, then this. The depth map says, pixel by
/// pixel, how far forward the ground under the building's surface lies; a
/// wall, a tower, a house is a column standing on its own ground, so "its
/// ground is in front of my feet" is exactly "it hides me" — which no split
/// of the picture into slices could get right everywhere.
///
/// The cut is a plain clip path, built from the depth values (user
/// 2026-12-26: monsters walked over the buildings on the phone). It used to
/// be a blend-mode eraser, which the phone engine painted black, so the
/// phone drew the monsters whole, on top of everything.
class BuildingOccluder extends StatefulWidget {
  final String artId;

  /// Where the picture stands on the map: its left edge, its bottom edge and
  /// its width (the same placement the building's tile uses). Its height
  /// is the depth map's aspect: the map is framed exactly like the picture.
  final double left, bottom, width;

  /// The placed footprint: [gridW] x [gridH] as the picture is drawn (turned
  /// with the view), [worldW] x [worldH] as it is saved.
  final int gridX, gridY, gridW, gridH, worldW, worldH;

  final RoadWalker walker;
  final RoadWalkers walkers;

  /// The monster itself ([RoadWalkerView]).
  final Widget child;

  const BuildingOccluder({
    super.key,
    required this.artId,
    required this.left,
    required this.bottom,
    required this.width,
    required this.gridX,
    required this.gridY,
    required this.gridW,
    required this.gridH,
    required this.worldW,
    required this.worldH,
    required this.walker,
    required this.walkers,
    required this.child,
  });

  @override
  State<BuildingOccluder> createState() => _BuildingOccluderState();
}

/// One depth map's values, a byte per pixel.
class DepthGrid {
  final Uint8List values;
  final int width, height;
  const DepthGrid(this.values, this.width, this.height);

  /// Everything of [box] (map coordinates) that stays visible: [area] is
  /// where the picture stands, and pixels deeper than [threshold] are cut
  /// out. Returned as a path that keeps all but those, for a clip.
  Path visiblePath(Rect area, Rect box, double threshold) {
    final path = Path()
      ..fillType = PathFillType.evenOdd
      ..addRect(Rect.fromLTRB(-1e5, -1e5, 1e5, 1e5));
    final cut = box.intersect(area);
    if (cut.isEmpty) return path;
    final px = area.width / width, py = area.height / height;
    final x0 = ((cut.left - area.left) / px).floor().clamp(0, width);
    final x1 = ((cut.right - area.left) / px).ceil().clamp(0, width);
    final y0 = ((cut.top - area.top) / py).floor().clamp(0, height);
    final y1 = ((cut.bottom - area.top) / py).ceil().clamp(0, height);
    for (var y = y0; y < y1; y++) {
      var from = -1;
      for (var x = x0; x <= x1; x++) {
        final front = x < x1 && values[y * width + x] > threshold;
        if (front) {
          if (from < 0) from = x;
        } else if (from >= 0) {
          path.addRect(
            Rect.fromLTRB(
              area.left + from * px,
              area.top + y * py,
              area.left + x * px,
              area.top + (y + 1) * py,
            ),
          );
          from = -1;
        }
      }
    }
    return path;
  }
}

/// Read once per building picture and kept: the bytes, not the image.
final Map<String, DepthGrid> _grids = {};

class _BuildingOccluderState extends State<BuildingOccluder> {
  ImageStream? _stream;
  ImageStreamListener? _l;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _resolve();
  }

  @override
  void didUpdateWidget(BuildingOccluder old) {
    super.didUpdateWidget(old);
    if (old.artId != widget.artId) _resolve();
  }

  void _resolve() {
    final id = widget.artId;
    if (_grids.containsKey(id)) return;
    final s = AssetImage(
      buildingDepthAsset(id),
    ).resolve(createLocalImageConfiguration(context));
    if (s.key == _stream?.key) return;
    _stop();
    _stream = s;
    _l = ImageStreamListener(
      (info, _) => _read(id, info.image.clone()),
      // no depth map: the monster is simply drawn whole
      onError: (_, _) {},
    );
    s.addListener(_l!);
  }

  Future<void> _read(String id, ui.Image image) async {
    final data = await image.toByteData();
    final w = image.width, h = image.height;
    image.dispose();
    if (data == null) return;
    // RGBA in, the grey value (red) out.
    final values = Uint8List(w * h);
    for (var i = 0; i < values.length; i++) {
      values[i] = data.getUint8(i * 4);
    }
    _grids[id] = DepthGrid(values, w, h);
    if (mounted) setState(() {});
  }

  void _stop() {
    if (_l != null) _stream?.removeListener(_l!);
    _stream = null;
    _l = null;
  }

  @override
  void dispose() {
    _stop();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final depth = _grids[widget.artId];
    if (depth == null) return widget.child;
    return Positioned.fill(
      child: IgnorePointer(
        child: ClipPath(
          clipper: _InFrontClipper(widget, depth),
          child: Stack(clipBehavior: Clip.none, children: [widget.child]),
        ),
      ),
    );
  }
}

class _InFrontClipper extends CustomClipper<Path> {
  final BuildingOccluder o;
  final DepthGrid depth;

  _InFrontClipper(this.o, this.depth) : super(reclip: o.walkers.pulse);

  /// How far in front of the feet (in cells along the depth axis) a surface
  /// must stand to hide the monster: its body has some thickness, and the
  /// wall it walks along must not cut into it.
  static const double _margin = 0.3;

  @override
  Path getClip(Size size) {
    final w = o.walker;
    final h = o.width * depth.height / depth.width;
    final art = Rect.fromLTWH(o.left, o.bottom - h, o.width, h);
    // The monster's box, generously: its sprite is a little wider than tall
    // and its feet sit three quarters of the way down (road_walkers.dart).
    final foot = RoadWalkers.footOf(w);
    final box = Rect.fromLTWH(
      foot.dx - w.height * 0.7,
      foot.dy - w.height * 0.8,
      w.height * 1.4,
      w.height * 1.0,
    );
    final cells = (o.gridW + o.gridH).toDouble();
    // The depth map is in the picture's own frame: on a turned map that is the
    // VIEW frame, so both the feet and the footprint are turned into it first
    // (a quarter turn changes nothing about W + H, only which corner is back).
    final (fx, fy) = worldToView(w.gx + 0.5, w.gy + 0.5);
    final (bx, by, _, _) = viewFootprint(o.gridX, o.gridY, o.worldW, o.worldH);
    final s = (fx - bx) + (fy - by) + _margin;
    final t = 1 + (s / cells).clamp(0.0, 1.0) * 254;
    return depth.visiblePath(art, box, t);
  }

  @override
  bool shouldReclip(_InFrontClipper old) => true;
}
