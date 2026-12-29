import 'package:boddygame/features/creatures/widgets/monster_sheet.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

// The decoded monster sheets have a byte budget (performance round 2,
// 2026-12-03): past it the least recently used go — never the player's own
// monsters (pinned) and never a sheet that is on screen.
void main() {
  late int savedBudget;
  setUp(() {
    savedBudget = sheetCacheBudgetBytes;
    debugSheetGrace = Duration.zero;
  });
  tearDown(() {
    sheetCacheBudgetBytes = savedBudget;
    debugSheetGrace = const Duration(seconds: 60);
  });

  bool held(String folder) =>
      debugSheetKeys.any((k) => k.contains('/$folder/'));

  testWidgets('over budget, the oldest unused sheets go first', (t) async {
    sheetCacheBudgetBytes = 1 << 40;
    await t.runAsync(() => precacheMonsterWalkSheets('tidelord', 1));
    final one = sheetCacheBytes;
    expect(one, greaterThan(0));
    expect(held('axolotl_s1'), isTrue);
    // Room for one species' walk sheets: the next one pushes the old out.
    sheetCacheBudgetBytes = one;
    await t.runAsync(() => precacheMonsterWalkSheets('tidelord', 2));
    expect(held('axolotl_s2'), isTrue);
    expect(held('axolotl_s1'), isFalse);
    expect(sheetCacheBytes, lessThanOrEqualTo(sheetCacheBudgetBytes));
  });

  testWidgets('the player\'s own monsters are pinned', (t) async {
    sheetCacheBudgetBytes = 1 << 40;
    // Pins tidelord stage 0 (and loads its resting poses).
    await t.runAsync(
      () => precacheMonsterSheets([(speciesId: 'tidelord', stage: 0)]),
    );
    await t.runAsync(() => precacheMonsterWalkSheets('tidelord', 0));
    sheetCacheBudgetBytes = 1; // nothing unpinned may stay
    await t.runAsync(() => precacheMonsterWalkSheets('vineguard', 1));
    expect(held('axolotl_s0'), isTrue);
    expect(held('hedgehog_s1'), isFalse);
  });

  testWidgets('the loading screen works out the cards\' crop up front', (
    t,
  ) async {
    sheetCacheBudgetBytes = 1 << 40;
    // What a monster card crops to used to be read back from the GPU on the
    // card's first build — part of the first-open hitch (round 3).
    await t.runAsync(
      () => precacheMonsterSheets([(speciesId: 'vineguard', stage: 2)]),
    );
    final front = MonsterSheets.battle('vineguard', 2, back: false)!;
    expect(debugCropKnown(front.anims['idle']!.asset), isTrue);
  });

  testWidgets('a monster caught mid-session is pinned at once', (t) async {
    sheetCacheBudgetBytes = 1 << 40;
    pinMonsterSheets([(speciesId: 'tidelord', stage: 0)]);
    await t.runAsync(() => precacheMonsterWalkSheets('vineguard', 0));
    // The new catch: the collection now holds a vineguard too.
    pinMonsterSheets([
      (speciesId: 'tidelord', stage: 0),
      (speciesId: 'vineguard', stage: 0),
    ]);
    sheetCacheBudgetBytes = 1;
    await t.runAsync(() => precacheMonsterWalkSheets('tidelord', 2));
    expect(held('hedgehog_s0'), isTrue);
    pinMonsterSheets(const []);
  });

  testWidgets('a sheet on screen stays', (t) async {
    sheetCacheBudgetBytes = 1 << 40;
    final set = MonsterSheets.map('vineguard', 2, 'se')!;
    await t.runAsync(() => precacheMonsterWalkSheets('vineguard', 2));
    await t.pumpWidget(
      Directionality(
        textDirection: TextDirection.ltr,
        child: Center(
          child: MonsterSheetPlayer(set: set, anim: 'walk', height: 120),
        ),
      ),
    );
    sheetCacheBudgetBytes = 1;
    await t.runAsync(() => precacheMonsterWalkSheets('vineguard', 0));
    final walk = set.anims['walk']!.asset;
    expect(debugSheetKeys.any((k) => k.startsWith(walk)), isTrue);
    await t.pumpWidget(const SizedBox());
  });
}
