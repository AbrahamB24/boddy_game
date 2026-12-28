import 'dart:typed_data';

import 'package:flutter/services.dart' show rootBundle;
import 'package:flutter/widgets.dart';

import '../data/building_art.dart';
import '../data/building_definitions.dart';
import '../data/building_model.dart' show BuildingAnimSpec, animFor;
import '../data/iso_grid.dart' show artPlacement, isoLocalBounds;
import '../models/placed_building.dart';
import 'animated_building_art.dart' show AnimatedBuildingArt;
import 'building_icon.dart' show BuildingIcon;

/// Building pictures the loading screen decodes for the map — chosen by what
/// the map will DRAW, in order of need, under a byte budget (performance
/// round 10, 2026-12-25).
///
/// Before, the loading screen decoded every bundled building's still picture
/// plus, for every placed building, all four turned sides (the map can be
/// turned, user 2026-12-24) — each as still, cut-out base AND full-size atlas.
/// For a village with every bundled building that is ~1 000 MB decoded on a
/// phone (DPR ≥ 2) and ~600 MB at DPR 1, poured into a 200 MB ImageCache:
/// most of it was decoded only to be evicted again, which of it survived was
/// down to decode order, and on a phone the churn ran with the graphics
/// memory already full (Android LOW_MEMORY, see docs/performance.md
/// "Handy"). Now the same providers (identical ImageCache keys) are taken in
/// tiers until the budget is spent:
///
///  0. what the map draws right now — always, whatever the budget (those
///     pictures are on screen the moment the bar comes down anyway);
///  1. the still pictures of placed and stored buildings at the current view
///     (Umbaumodus ghost, pausing) and the moving parts of buildings still
///     under construction (they will finish);
///  2. the still picture of every bundled building at the current view (the
///     ghost of a new building);
///  3. the other three views of placed buildings (turning the map).
///
/// Anything left out is decoded when first needed, exactly as before the
/// preload existed.
class MapArtPreload {
  MapArtPreload._();

  /// What the building pictures may take of the 200 MB ImageCache
  /// (`main.dart`): the rest stays free for icons, roads, cards and network
  /// art, so nothing warmed here is evicted again before it is drawn.
  static const int budgetBytes = 150 << 20;

  /// What one decoded picture of [asset] costs at decode [width] (null: the
  /// asset's own width), from the file's own header — no decode needed.
  /// Cached per asset; an unreadable header guesses a square.
  static Future<int> bytesOf(String asset, int? width) async {
    final dims = await _dims(asset);
    if (dims == null) {
      final w = width ?? 1024;
      return w * w * 4;
    }
    final (sw, sh) = dims;
    final dw = width == null || width >= sw ? sw : width;
    return dw * (sh * dw / sw).round() * 4;
  }

  static final Map<String, Future<(int, int)?>> _dimsCache = {};

  /// Reads an asset's bytes — a test swaps in a file read (the test
  /// binding's asset channel does not answer inside `runAsync`).
  @visibleForTesting
  static Future<ByteData> Function(String asset) loadAsset = rootBundle.load;

  static Future<(int, int)?> _dims(String asset) =>
      _dimsCache[asset] ??= loadAsset(asset)
          .then<(int, int)?>((d) => imageDims(d.buffer.asUint8List(
                d.offsetInBytes,
                d.lengthInBytes,
              )))
          .catchError((Object _) => null);

  /// Width × height from a PNG or WebP header; null for anything else.
  @visibleForTesting
  static (int, int)? imageDims(Uint8List b) {
    if (b.length < 30) return null;
    final d = ByteData.sublistView(b);
    if (b[0] == 0x89 && b[1] == 0x50) return (d.getUint32(16), d.getUint32(20));
    if (String.fromCharCodes(b.sublist(0, 4)) != 'RIFF') return null;
    int u24(int o) => b[o] | b[o + 1] << 8 | b[o + 2] << 16;
    switch (String.fromCharCodes(b.sublist(12, 16))) {
      case 'VP8X':
        return (1 + u24(24), 1 + u24(27));
      case 'VP8 ':
        return (
          d.getUint16(26, Endian.little) & 0x3fff,
          d.getUint16(28, Endian.little) & 0x3fff,
        );
      case 'VP8L':
        final v = d.getUint32(21, Endian.little);
        return ((v & 0x3fff) + 1, ((v >> 14) & 0x3fff) + 1);
    }
    return null;
  }

  /// The pictures to warm, tier by tier (see the class doc), each with the
  /// asset and decode width its bytes are measured at. Pure: the same
  /// providers the map's widgets resolve.
  static List<MapArtItem> plan(
    BuildContext context,
    Iterable<PlacedBuilding> buildings, {
    required int view,
  }) {
    final out = <MapArtItem>[];
    // By asset + width (ResizeImage has no ==; its ImageCache key is exactly
    // that pair), by URL for a network picture.
    final seen = <String>{};
    void add(
      int tier,
      ImageProvider? p,
      String? asset,
      int? width, {
      String? url,
    }) {
      if (p == null || !seen.add(asset != null ? '$asset@$width' : 'url:$url')) {
        return;
      }
      out.add(MapArtItem(tier, p, asset, width));
    }

    double widthOf(BuildingDef d) {
      final box = artBoxOf(d);
      return artPlacement(
        isoLocalBounds(d.gridW, d.gridH),
        baseWidth: box.baseWidth,
        anchorX: box.anchorX,
        lift: box.lift,
      ).width;
    }

    void still(int tier, BuildingDef d) {
      final w = widthOf(d);
      final asset = buildingAsset(d.artId);
      add(
        tier,
        BuildingIcon.providerFor(context, d.artId, w, imageUrl: d.imageUrl),
        asset,
        asset == null ? null : BuildingIcon.decodeWidthFor(context, w),
        url: '${d.imageUrl}@${BuildingIcon.decodeWidthFor(context, w)}',
      );
    }

    void moving(int tier, BuildingDef d, BuildingAnimSpec spec) {
      final w = widthOf(d);
      final id = d.artId;
      add(
        tier,
        AnimatedBuildingArt.baseProvider(context, id, spec, w),
        spec.baseAsset(id),
        BuildingIcon.decodeWidthFor(context, w),
      );
      add(
        tier,
        AnimatedBuildingArt.atlasProvider(id),
        BuildingAnimSpec.atlasAsset(id),
        null,
      );
    }

    /// [world] seen from map view [v] — what the tile draws then.
    BuildingDef? seenAs(BuildingDef world, int v) =>
        !world.canRotate || v % 4 == 0
        ? world
        : defRotated(world.id, world.rotation + v);

    /// What the map draws for [b] at view [v]: the moving picture of a
    /// finished, running building with moving parts, the still one otherwise
    /// (settlement_map's `_BuildingTile._livingArt`).
    void drawn(int tier, PlacedBuilding b, int v) {
      final world = placedDefOf(b);
      if (world == null || world.isRoad || b.isStored) return;
      final d = seenAs(world, v);
      if (d == null) return;
      final spec = animFor(d.artId, d.gridW, d.gridH);
      final animated = spec != null && buildingAsset(d.artId) != null;
      if (animated && b.isComplete && !b.isPaused) {
        moving(tier, d, spec);
      } else {
        still(tier, d);
      }
    }

    final list = buildings.toList();
    for (final b in list) {
      drawn(0, b, view);
    }
    for (final b in list) {
      final world = placedDefOf(b);
      if (world == null || world.isRoad) continue;
      final d = seenAs(world, view);
      if (d == null) continue;
      still(1, d);
      final spec = animFor(d.artId, d.gridW, d.gridH);
      if (!b.isComplete && spec != null && buildingAsset(d.artId) != null) {
        moving(1, d, spec);
      }
    }
    for (final id in kBundledBuildingArt) {
      final base = kBuildingDefs[id];
      if (base == null || base.isRoad) continue;
      final d = seenAs(base, view);
      if (d != null) still(2, d);
    }
    for (var turn = 1; turn < 4; turn++) {
      for (final b in list) {
        drawn(3, b, view + turn);
      }
    }
    return out;
  }

  /// [plan], cut to [budgetBytes]: tier 0 always, then each later item while
  /// it still fits (a big one that does not fit is skipped, smaller ones
  /// after it may still go in). Returns the chosen items and their bytes.
  static Future<({List<MapArtItem> items, int bytes, int skippedBytes})>
  budgeted(List<MapArtItem> plan, int budgetBytes) async {
    final chosen = <MapArtItem>[];
    var used = 0, skipped = 0;
    for (final item in plan) {
      final cost = item.asset == null
          ? 0
          : await bytesOf(item.asset!, item.decodeWidth);
      if (item.tier == 0 || used + cost <= budgetBytes) {
        chosen.add(item);
        used += cost;
      } else {
        skipped += cost;
      }
    }
    return (items: chosen, bytes: used, skippedBytes: skipped);
  }
}

extension MapArtWarm on MapArtPreload {
  /// Decodes [items] in their order, [workers] at a time (not all at once:
  /// a phone's decoder starves, and every finished picture sits in memory
  /// while the rest are still in flight), each capped at 15 s. Never throws.
  static Future<void> warm(
    BuildContext context,
    List<MapArtItem> items, {
    int workers = 4,
    void Function()? onEach,
  }) {
    var next = 0;
    Future<void> worker() async {
      while (next < items.length && context.mounted) {
        final item = items[next++];
        await precacheImage(item.provider, context)
            .timeout(const Duration(seconds: 15), onTimeout: () {})
            .catchError((Object _) {});
        onEach?.call();
      }
    }

    return Future.wait([
      for (var i = 0; i < workers; i++) worker(),
    ]).then<void>((_) {});
  }
}

/// One picture of [MapArtPreload.plan].
class MapArtItem {
  final int tier;
  final ImageProvider provider;

  /// The bundled asset behind [provider] (null: a network picture — its
  /// size is unknown and it is not counted against the budget).
  final String? asset;

  /// The decode width [provider] asks for; null for the asset's own.
  final int? decodeWidth;

  const MapArtItem(this.tier, this.provider, this.asset, this.decodeWidth);
}
