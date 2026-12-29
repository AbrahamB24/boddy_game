import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/creatures/widgets/monster_sheet.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  test('turtle sheets are bundled and sane', () {
    expect(MonsterSheets.hasBaked('tidewhisker'), isTrue);
    final sets = [
      for (var stage = 0; stage < 3; stage++) ...[
        MonsterSheets.battle('tidewhisker', stage, back: false)!,
        MonsterSheets.battle('tidewhisker', stage, back: true)!,
        for (final h in ['se', 'ne', 'nw', 'sw'])
          MonsterSheets.map('tidewhisker', stage, h)!,
        MonsterSheets.battleIso('tidewhisker', stage, mine: true)!,
      ],
    ];
    for (final s in sets) {
      for (final a in s.anims.values) {
        expect(File(a.asset).existsSync(), isTrue, reason: a.asset);
        expect(a.frames, inInclusiveRange(2, 40));
        expect(a.fps, inInclusiveRange(4, 30));
        expect((a.frames + s.cols - 1) ~/ s.cols, lessThanOrEqualTo(5));
      }
    }
    expect(MonsterSheets.forUrl('https://x/creature-images/tidewhisker_1.png'), isNotNull);
  }, skip: 'art retired 2026-12-29: the species shows the placeholder');
}
