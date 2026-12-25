import 'dart:io';

import 'package:boddygame/features/avatar/hero_look.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'shot_sized.dart';

/// QA sheets: HERO_QA=items|hair|gear|outfits|combo  (big, so clipping and recognisability can be judged).
/// combo: HERO_COMBO="body hair beard gear item[ hairColor skin gearColor],..." one figure per comma entry.
void main() {
  testWidgets('hero qa', (t) async {
    final what = Platform.environment['HERO_QA'] ?? 'items';
    final base = HeroLook.of(const {
      'body': 1, 'bodyColor': 0, 'skin': 1, 'hair': 0, 'hairColor': 1,
      'beard': 0, 'gear': 0, 'gearColor': 1, 'item': 0, 'accent': 0,
    });
    final looks = <HeroLook>[
      if (what == 'items') for (final i in (Platform.environment['HERO_ITEMS'] ?? '1,2,3,4,5,6,7,8').split(',').map(int.parse)) base.with_('item', i).with_('accent', i % 3 == 0 ? 2 : (i % 2 == 0 ? 4 : 0)),
      if (what == 'hair') ...[
        for (var i = 1; i < 5; i++) base.with_('hair', i),
        for (var i = 1; i < 5; i++) base.with_('hair', i).with_('hairColor', 5).with_('body', 0),
      ],
      if (what == 'gear') ...[
        for (var i = 1; i < 7; i++) base.with_('gear', i).with_('hair', 2),
        base.with_('gear', 3).with_('hair', 1),
        base.with_('gear', 5).with_('beard', 2),
      ],
      if (what == 'combo')
        for (final e in (Platform.environment['HERO_COMBO'] ?? '1 0 0 0 0').split(','))
          _combo(e.trim().split(' ').map(int.parse).toList()),
      if (what == 'outfits') ...[
        for (var i = 0; i < 4; i++) base.with_('body', i).with_('beard', 2).with_('hair', 1),
        for (var i = 0; i < 4; i++) base.with_('body', i).with_('hair', 2).with_('beard', 1).with_('item', 1 + i),
      ],
    ];
    await t.runAsync(() async {
      for (final l in looks) {
        await HeroComposer.instance.get(l);
      }
    });
    final s = double.parse(Platform.environment['HERO_SIZE'] ?? '380');
    final cols = (1520 / s).floor();
    await shootSized(
      t,
      'hero_qa_$what${Platform.environment['HERO_BUST'] == '1' ? '_bust' : ''}',
      Container(
        color: const Color(0xFFE9DDBF),
        child: Wrap(children: [
          for (final l in looks)
            HeroView(look: l, size: s, bust: Platform.environment['HERO_BUST'] == '1'),
        ]),
      ),
      Size(s * cols, s * (looks.length / cols).ceil()),
    );
  });
}

HeroLook _combo(List<int> d) => HeroLook.of({
  'body': d[0], 'hair': d[1], 'beard': d[2], 'gear': d[3], 'item': d[4],
  'bodyColor': 0, 'skin': d.length > 6 ? d[6] : 1, 'hairColor': d.length > 5 ? d[5] : 1,
  'gearColor': d.length > 7 ? d[7] : 1, 'accent': 0,
});
