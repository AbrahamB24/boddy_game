import 'package:boddygame/features/avatar/hero_look.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'shot_sized.dart';

void main() {
  testWidgets('hero zoom', (t) async {
    final looks = [
      HeroLook.wizard(),
      HeroLook.of(const {'body': 1, 'bodyColor': 2, 'skin': 1, 'hair': 1, 'hairColor': 1, 'beard': 0, 'gear': 0, 'gearColor': 3, 'item': 2, 'accent': 1}),
      HeroLook.of(const {'body': 2, 'bodyColor': 1, 'skin': 2, 'hair': 2, 'hairColor': 2, 'beard': 3, 'gear': 3, 'gearColor': 6, 'item': 8, 'accent': 2}),
      HeroLook.of(const {'body': 3, 'bodyColor': 7, 'skin': 0, 'hair': 3, 'hairColor': 3, 'beard': 1, 'gear': 5, 'gearColor': 2, 'item': 5, 'accent': 5}),
    ];
    // every option of every style field, on a plain base
    final base = HeroLook.of(const {'body': 1, 'bodyColor': 0, 'skin': 1, 'hair': 1, 'hairColor': 1, 'beard': 0, 'gear': 0, 'gearColor': 1, 'item': 0, 'accent': 0});
    final sheet = <HeroLook>[
      for (var i = 0; i < 4; i++) base.with_('body', i).with_('item', 0),
      for (var i = 0; i < 5; i++) base.with_('hair', i),
      for (var i = 0; i < 4; i++) base.with_('beard', i).with_('hair', 0),
      for (var i = 0; i < 7; i++) base.with_('gear', i),
      for (var i = 0; i < 9; i++) base.with_('item', i),
    ];
    await t.runAsync(() async {
      for (final l in [...looks, ...sheet]) {
        await HeroComposer.instance.get(l);
      }
    });
    await shootSized(
      t,
      'hero_zoom',
      Container(
        color: const Color(0xFFE9DDBF),
        child: Row(children: [for (final l in looks) HeroView(look: l, size: 400)]),
      ),
      const Size(1600, 400),
    );
    await shootSized(
      t,
      'hero_sheet',
      Container(
        color: const Color(0xFFE9DDBF),
        child: Wrap(children: [for (final l in sheet) HeroView(look: l, size: 150)]),
      ),
      const Size(1500, 450),
    );
  });
}
