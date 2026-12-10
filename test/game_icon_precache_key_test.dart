import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/core/theme/voxel_icons.dart';

// Performance round 9 (2026-12-10): the loading screen decodes every game icon
// (CardScene.precache) so the Monsters screen's first open no longer loads 13
// of them mid-build. That only helps while the precached provider has the
// SAME ImageCache key as the one GameIcon draws with.
void main() {
  testWidgets('GameIcon draws with the provider the loading screen warms', (
    t,
  ) async {
    await t.pumpWidget(
      const MaterialApp(
        home: Center(
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              GameIcon('crown', size: 15),
              GameIcon('crown', size: 22),
              GameIcon('male', size: 48),
            ],
          ),
        ),
      ),
    );
    final images = t.widgetList<Image>(find.byType(Image)).toList();
    expect(images, hasLength(3));
    final config = createLocalImageConfiguration(t.element(find.byType(Row)));
    for (final (i, name) in [(0, 'crown'), (1, 'crown'), (2, 'male')]) {
      final drawn = await t.runAsync(() => images[i].image.obtainKey(config));
      final warmed = await t.runAsync(
        () => AssetImage(gameIconAsset(name)).obtainKey(config),
      );
      expect(drawn, warmed, reason: '$name #$i');
    }
  });
}
