import 'package:boddygame/features/avatar/hero_creator_screen.dart';
import 'package:boddygame/features/avatar/hero_look.dart';
import 'package:boddygame/features/avatar/player_portrait.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'shot_sized.dart';

void main() {
  test('hero code round-trips and tolerates junk', () {
    final l = HeroLook.random(5);
    expect(HeroLook.parse(l.code), l);
    expect(PortraitRef.parse(l.code)?.hero, l);
    expect(HeroLook.parse('hero:')!.v.every((x) => x == 0), true);
    expect(HeroLook.parse('hero:zzzzzzzzzzzzzzzz'), isNotNull);
    expect(HeroLook.parse('blazeling:1'), isNull);
    expect(l.code.length, lessThan(60));
  });

  testWidgets('hero gallery + creator', (t) async {
    final looks = [
      HeroLook.wizard(),
      for (var i = 0; i < 9; i++) HeroLook.random(i * 17 + 3),
    ];
    await t.runAsync(() async {
      for (final l in looks) {
        await HeroComposer.instance.get(l);
      }
      await HeroComposer.instance.get(HeroLook.wizard().with_('hair', 1));
    });
    await shootSized(
      t,
      'hero_gallery',
      Container(
        color: const Color(0xFFE9DDBF),
        padding: const EdgeInsets.all(8),
        child: Wrap(
          spacing: 6,
          runSpacing: 6,
          children: [for (final l in looks) HeroView(look: l, size: 200)],
        ),
      ),
      const Size(1100, 440),
    );
    await shootSized(
      t,
      'hero_bust',
      Container(
        color: const Color(0xFFE9DDBF),
        padding: const EdgeInsets.all(8),
        child: Wrap(
          spacing: 8,
          children: [
            for (final l in looks) HeroView(look: l, size: 64, bust: true),
          ],
        ),
      ),
      const Size(800, 90),
    );
    await t.runAsync(() => HeroComposer.instance.get(HeroLook.wizard()));
    await shootSized(t, 'hero_creator', const HeroCreatorScreen(), const Size(932, 430));
    await shootSized(t, 'hero_creator_head', const HeroCreatorScreen(tab: 1), const Size(932, 430));
  });
}
