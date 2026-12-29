import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/creatures/widgets/monster_sheet.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  test('jelly sheets are bundled and sane', () {
    expect(MonsterSheets.hasBaked('snowmote'), isTrue);
    final sets = [
      for (var stage = 0; stage < 3; stage++) ...[
        MonsterSheets.battle('snowmote', stage, back: false)!,
        MonsterSheets.battle('snowmote', stage, back: true)!,
        for (final h in ['se', 'ne', 'nw', 'sw'])
          MonsterSheets.map('snowmote', stage, h)!,
        MonsterSheets.battleIso('snowmote', stage, mine: true)!,
      ],
    ];
    for (final s in sets) {
      for (final a in s.anims.values) {
        expect(File(a.asset).existsSync(), isTrue, reason: a.asset);
        expect(a.frames, inInclusiveRange(2, 60));
        expect(a.fps, inInclusiveRange(4, 30));
        expect((a.frames + s.cols - 1) ~/ s.cols, lessThanOrEqualTo(8));
      }
    }
    expect(MonsterSheets.forUrl('https://x/creature-images/snowmote_1.png'), isNotNull);
  }, skip: 'art retired 2026-12-29: the species shows the placeholder');
}
