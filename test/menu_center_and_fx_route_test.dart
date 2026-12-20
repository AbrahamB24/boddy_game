import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/core/theme/ui_kit.dart';
import 'package:boddygame/core/ui/feel.dart';
import 'package:boddygame/core/ui/fx_kit.dart';
import 'package:boddygame/features/creatures/widgets/level_up_fx.dart';

// Sound/animation pass 2026-12-11, found in the live web build:
//  * MenuScaffold drew its [center] slot UNDER the title row, whose full-width
//    title text took every tap — the bag's tabs could not be switched.
//  * Effect scenes (showFx) are dialog routes; the route observer played the
//    dialog whoosh under the scene's own sound. They now carry a route name the
//    observer skips.
void main() {
  setUp(Feel.debugMute);

  testWidgets('a control in MenuScaffold.center receives taps', (t) async {
    t.view.physicalSize = const Size(932, 430);
    t.view.devicePixelRatio = 1;
    addTearDown(t.view.reset);
    var taps = 0;
    await t.pumpWidget(
      MaterialApp(
        home: MenuScaffold(
          title: 'Bag',
          center: GestureDetector(
            behavior: HitTestBehavior.opaque,
            onTap: () => taps++,
            child: const SizedBox(key: Key('tab'), width: 120, height: 30),
          ),
          child: const SizedBox(),
        ),
      ),
    );
    await t.tap(find.byKey(const Key('tab')));
    await t.pump();
    expect(taps, 1);
  });

  testWidgets('an effect scene runs on a route named kFxRouteName', (t) async {
    String? seen;
    await t.pumpWidget(
      MaterialApp(
        home: Builder(
          builder: (context) => TextButton(
            onPressed: () => showFx(
              context,
              duration: const Duration(milliseconds: 300),
              builder: (ctx, _, _) {
                seen = ModalRoute.of(ctx)?.settings.name;
                return const SizedBox();
              },
            ),
            child: const Text('play'),
          ),
        ),
      ),
    );
    await t.tap(find.text('play'));
    await t.pump();
    await t.pump(const Duration(milliseconds: 200));
    expect(seen, kFxRouteName);
    await t.pumpAndSettle(const Duration(milliseconds: 100));
  });

  test('the level-up sound lands inside its scene, at the headline', () {
    expect(kLevelUpCueAt < kLevelUpSceneDuration, isTrue);
    // The "LEVEL a → b" headline pops in over t = .26–.36 of the scene.
    final t = kLevelUpCueAt.inMilliseconds / kLevelUpSceneDuration.inMilliseconds;
    expect(t, inInclusiveRange(.26, .36));
  });
}
