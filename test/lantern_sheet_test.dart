import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/creatures/widgets/monster_sheet.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  test('lantern golem sheets and lamp anchors are bundled and sane', () {
    expect(MonsterSheets.hasBaked('monolith'), isTrue);
    for (var stage = 0; stage < 3; stage++) {
      final sets = [
        MonsterSheets.battle('monolith', stage, back: false)!,
        MonsterSheets.battle('monolith', stage, back: true)!,
        for (final h in ['se', 'ne', 'nw', 'sw'])
          MonsterSheets.map('monolith', stage, h)!,
      ];
      for (final s in sets) {
        for (final a in s.anims.values) {
          expect(File(a.asset).existsSync(), isTrue, reason: a.asset);
          expect(a.frames, inInclusiveRange(2, 60));
          expect((a.frames + s.cols - 1) ~/ s.cols, lessThanOrEqualTo(8));
        }
        expect(s.lampAsset, isNotNull);
      }
      final j =
          jsonDecode(File(sets.first.lampAsset!).readAsStringSync())
              as Map<String, dynamic>;
      final views = j['views'] as Map<String, dynamic>;
      for (final v in ['front', 'back', 'se', 'nw', 'sw']) {
        expect(views.containsKey(v), isTrue, reason: 'stage $stage view $v');
      }
      final calm = (views['front'] as Map)['calm'] as List;
      expect(calm.length, 40);
      expect((calm.first as List).length % 11, 0);
      expect((calm.first as List).length, greaterThanOrEqualTo(11));
      expect(((views['se'] as Map)['walk'] as List).length, 8);
    }
    expect(
      MonsterSheets.forUrl('https://x/creature-images/monolith_2_back.png'),
      isNotNull,
    );
  }, skip: 'art retired 2026-12-29: the species shows the placeholder');
}
