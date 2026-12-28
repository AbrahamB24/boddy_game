import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart' show ByteData;
import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/settlement/data/building_art.dart';
import 'package:boddygame/features/settlement/data/building_model.dart';
import 'package:boddygame/features/settlement/models/placed_building.dart';
import 'package:boddygame/features/settlement/widgets/animated_building_art.dart';
import 'package:boddygame/features/settlement/widgets/map_art_preload.dart';

// Performance round 10 (2026-12-25): the loading screen used to decode every
// side of every building (~1 GB on a phone) into a 200 MB ImageCache. Now it
// takes what the map draws first and the rest only within a byte budget.
void main() {
  MapArtPreload.loadAsset = (a) async =>
      ByteData.sublistView(File(a).readAsBytesSync());

  PlacedBuilding placed(String type, {int rot = 0, bool done = true}) =>
      PlacedBuilding(
        id: type,
        settlementId: 's',
        buildingTypeId: type,
        gridX: 0,
        gridY: 0,
        level: 1,
        constructionSecondsRequired: 0,
        constructionSecondsBuilt: 0,
        isComplete: done,
        placedAt: DateTime.utc(2026),
        rotation: rot,
      );

  test('reads PNG and WebP sizes from the header', () async {
    final png = File('assets/images/buildings/castle_depth.png');
    final webp = File('assets/images/buildings/castle.webp');
    expect(MapArtPreload.imageDims(png.readAsBytesSync()), isNotNull);
    final d = MapArtPreload.imageDims(webp.readAsBytesSync())!;
    expect(d.$1, greaterThan(100));
    expect(d.$2, greaterThan(100));
  });

  testWidgets('a full village stays within the budget, map pictures first', (
    tester,
  ) async {
    late BuildContext ctx;
    await tester.pumpWidget(
      MediaQuery(
        data: const MediaQueryData(devicePixelRatio: 2.75),
        child: Builder(
          builder: (c) {
            ctx = c;
            return const SizedBox();
          },
        ),
      ),
    );
    final types = kBundledBuildingArt
        .where((id) => !RegExp(r'_r\d$').hasMatch(id))
        .toList();
    final village = [
      for (final t in types) placed(t, rot: t.length % 4, done: t != 'storehouse'),
    ];
    final plan = MapArtPreload.plan(ctx, village, view: 0);
    // No picture twice (a duplicate is a wasted second decode in the budget).
    final keys = [for (final i in plan) '${i.asset}@${i.decodeWidth}'];
    expect(keys.toSet().length, keys.length);
    // A finished castle draws its moving picture: base + atlas in tier 0.
    final castle = village.firstWhere((b) => b.buildingTypeId == 'castle');
    final castleArt = castle.rotation == 0 ? 'castle' : 'castle_r${castle.rotation}';
    expect(
      plan.where((i) => i.tier == 0).map((i) => i.asset),
      contains(BuildingAnimSpec.atlasAsset(castleArt)),
    );
    // Tiers come in order.
    for (var k = 1; k < plan.length; k++) {
      expect(plan[k].tier, greaterThanOrEqualTo(plan[k - 1].tier));
    }
    late ({List<MapArtItem> items, int bytes, int skippedBytes}) cut;
    var tier0 = 0;
    await tester.runAsync(() async {
      cut = await MapArtPreload.budgeted(plan, MapArtPreload.budgetBytes);
      for (final i in plan.where((i) => i.tier == 0)) {
        tier0 += await MapArtPreload.bytesOf(i.asset!, i.decodeWidth);
      }
    });
    expect(cut.items.where((i) => i.tier == 0).length,
        plan.where((i) => i.tier == 0).length);
    expect(cut.bytes, lessThanOrEqualTo(
        tier0 > MapArtPreload.budgetBytes ? tier0 : MapArtPreload.budgetBytes));
    // The atlas provider is the widget's own (same ImageCache key).
    expect(
      plan.any((i) => i.provider == AnimatedBuildingArt.atlasProvider(castleArt)),
      isTrue,
    );
  });
}
