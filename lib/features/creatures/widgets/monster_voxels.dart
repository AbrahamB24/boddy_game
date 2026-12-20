import 'dart:async';
import 'dart:math' as math;
import 'dart:ui' as ui;

import 'package:flutter/material.dart';

import 'monster_sheet.dart';

// ─────────────────────────────────────────────────────────────────────────────
// A monster as a cloud of cubes (user 2026-12-01: "die Voxel sollen in den
// Farben des Monsters sein und aus der Voxelwolke soll sich das neue Monster
// bilden").
//
// The monster's first idle frame is shrunk to a coarse grid; every cell that
// holds paint becomes one cube in that cell's real colour. Played back as a
// cloud of moving cubes it is the monster, and it can be pulled apart and put
// back together as another one.
// ─────────────────────────────────────────────────────────────────────────────

class MonsterVoxel {
  /// Position inside the picture's cell, 0..1 from the top left.
  final double u, v;
  final Color color;
  const MonsterVoxel(this.u, this.v, this.color);
}

class MonsterVoxels {
  final List<MonsterVoxel> cubes;

  /// width / height of the picture's cell.
  final double aspect;

  /// Cells along the longer side — the cube edge is 1/[grid] of that side.
  final int grid;

  const MonsterVoxels(this.cubes, this.aspect, this.grid);

  /// The picture's size when it is drawn contained in a [side] × [side] box.
  Size drawnIn(double side) =>
      Size(side * math.min(1.0, aspect), side * math.min(1.0, 1 / aspect));

  /// The edge of one cube for that box.
  double cubeEdge(double side) {
    final s = drawnIn(side);
    return math.max(s.width, s.height) / grid;
  }
}

final Map<String, Future<MonsterVoxels?>> _cache = {};

/// The cube cloud of the monster picture at [url]; null when it cannot be read
/// in time (a test, offline) — callers then fall back to plain colour bursts.
Future<MonsterVoxels?> loadMonsterVoxels(String? url, {int grid = 32}) {
  if (url == null) return Future.value();
  return _cache.putIfAbsent(
    url,
    () => _load(url, grid)
        .timeout(const Duration(seconds: 4))
        .then<MonsterVoxels?>((v) => v)
        .catchError((_) => null),
  );
}

Future<MonsterVoxels?> _load(String url, int grid) async {
  ui.Image image;
  Rect cell;
  final baked = await monsterFrameZero(url);
  if (baked != null) {
    image = baked.image;
    cell = baked.cell;
  } else {
    final done = Completer<ui.Image>();
    final stream = NetworkImage(url).resolve(ImageConfiguration.empty);
    late ImageStreamListener l;
    l = ImageStreamListener(
      (info, _) {
        if (!done.isCompleted) done.complete(info.image);
        stream.removeListener(l);
      },
      onError: (e, _) {
        if (!done.isCompleted) done.completeError(e);
        stream.removeListener(l);
      },
    );
    stream.addListener(l);
    image = await done.future;
    cell = Rect.fromLTWH(0, 0, image.width.toDouble(), image.height.toDouble());
  }

  final aspect = cell.width / cell.height;
  final gw = aspect >= 1 ? grid : math.max(4, (grid * aspect).round());
  final gh = aspect >= 1 ? math.max(4, (grid / aspect).round()) : grid;
  const k = 3; // pixels per cube edge, averaged
  final rec = ui.PictureRecorder();
  ui.Canvas(rec).drawImageRect(
    image,
    cell,
    Rect.fromLTWH(0, 0, (gw * k).toDouble(), (gh * k).toDouble()),
    Paint()..filterQuality = FilterQuality.medium,
  );
  final small = await rec.endRecording().toImage(gw * k, gh * k);
  final data = await small.toByteData(format: ui.ImageByteFormat.rawRgba);
  small.dispose();
  if (data == null) return null;

  final cubes = <MonsterVoxel>[];
  for (var y = 0; y < gh; y++) {
    for (var x = 0; x < gw; x++) {
      double r = 0, g = 0, b = 0, a = 0;
      for (var py = 0; py < k; py++) {
        for (var px = 0; px < k; px++) {
          final o = (((y * k + py) * gw * k) + (x * k + px)) * 4;
          final pa = data.getUint8(o + 3) / 255;
          r += data.getUint8(o) * pa;
          g += data.getUint8(o + 1) * pa;
          b += data.getUint8(o + 2) * pa;
          a += pa;
        }
      }
      if (a < k * k * .45) continue; // mostly empty: no cube
      cubes.add(
        MonsterVoxel(
          (x + .5) / gw,
          (y + .5) / gh,
          Color.fromARGB(
            255,
            (r / a).round(),
            (g / a).round(),
            (b / a).round(),
          ),
        ),
      );
    }
  }
  if (cubes.isEmpty) return null;
  return MonsterVoxels(cubes, aspect, math.max(gw, gh));
}

/// The colours a monster mostly wears — the most frequent distinct ones, most
/// frequent first — for every particle of its scenes (user 2026-12-01: "alle
/// Partikel sollen immer in der Monsterfarbe sein"). [fallback] (its type
/// colour) stands in when the picture could not be read.
List<Color> monsterPalette(MonsterVoxels? v, Color fallback, {int n = 5}) {
  if (v == null) {
    return [
      fallback,
      Color.lerp(fallback, Colors.white, .4)!,
      Color.lerp(fallback, Colors.black, .25)!,
    ];
  }
  final counts = <int, int>{};
  final sample = <int, Color>{};
  for (final c in v.cubes) {
    final col = c.color;
    final key =
        ((col.r * 15).round() << 8) |
        ((col.g * 15).round() << 4) |
        (col.b * 15).round();
    counts[key] = (counts[key] ?? 0) + 1;
    sample[key] = col;
  }
  final keys = counts.keys.toList()
    ..sort((a, b) => counts[b]!.compareTo(counts[a]!));
  double dist(Color a, Color b) => math.sqrt(
    math.pow(a.r - b.r, 2) + math.pow(a.g - b.g, 2) + math.pow(a.b - b.b, 2),
  );
  final out = <Color>[];
  for (final k in keys) {
    final c = sample[k]!;
    if (out.every((o) => dist(o, c) > .14)) out.add(c);
    if (out.length >= n) break;
  }
  return out.isEmpty ? [fallback] : out;
}

/// Load a monster's picture and return its palette in one go.
Future<List<Color>> loadMonsterPalette(String? url, Color fallback) async =>
    monsterPalette(await loadMonsterVoxels(url), fallback);
