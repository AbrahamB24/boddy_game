import 'dart:io';

import 'package:boddygame/core/ui/feel.dart';
import 'package:boddygame/core/ui/music_director.dart';
import 'package:boddygame/core/ui/sfx.g.dart';
import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  setUp(() {
    Feel.debugMute(); // scene logic only, no audio channel
    MusicDirector.debugReset(seed: 7);
  });

  group('two situations: a fight, and everything else', () {
    test('nothing plays until the calm rotation is started', () {
      expect(MusicDirector.current, isNull);
    });

    test('outside a fight one of the calm pieces plays, the first is the village', () {
      Feel.startCalmMusic();
      expect(MusicDirector.current, Music.village);
      expect(Music.calm, contains(MusicDirector.current));
    });

    test('a fight plays the battle piece and the rotation comes back after it', () {
      Feel.startCalmMusic();
      Feel.startBattleMusic();
      expect(MusicDirector.current?.isFight, isTrue);
      Feel.stopBattleMusic();
      expect(Music.calm, contains(MusicDirector.current));
    });

    test('consecutive fights never repeat a piece, and one fight keeps its piece', () {
      Feel.startCalmMusic();
      Music? last;
      final seen = <Music>{};
      for (var i = 0; i < 12; i++) {
        Feel.startBattleMusic();
        final m = MusicDirector.current!;
        expect(m, isNot(last));
        expect(m.isFight, isTrue);
        Feel.startBattleMusic(); // a second screen of the same fight
        expect(MusicDirector.current, m);
        Feel.stopBattleMusic();
        Feel.stopBattleMusic();
        seen.add(m);
        last = m;
      }
      expect(seen, Music.fights.toSet());
    });

    test('overlapping fight screens are counted, not flagged', () {
      // Navigator order: the NEXT screen initStates before the previous one
      // disposes. The leaver must not silence the arriving screen.
      Feel.startCalmMusic();
      Feel.startBattleMusic(); // first fight screen
      Feel.startBattleMusic(); // a second one opens on top
      Feel.stopBattleMusic(); // the first is disposed
      expect(MusicDirector.current?.isFight, isTrue);
      Feel.stopBattleMusic();
      expect(MusicDirector.current?.isFight, isNot(true));
    });

    test('a stray extra stop never goes negative', () {
      Feel.startCalmMusic();
      Feel.stopBattleMusic();
      Feel.stopBattleMusic();
      Feel.startBattleMusic();
      expect(MusicDirector.current?.isFight, isTrue);
    });

    test('the music switch silences everything and restores it', () {
      Feel.startCalmMusic();
      Feel.startBattleMusic();
      MusicDirector.setEnabled(false);
      expect(MusicDirector.current, isNull);
      MusicDirector.setEnabled(true);
      expect(MusicDirector.current?.isFight, isTrue);
    });
  });

  group('calm rotation', () {
    test('every piece gets a turn and none repeats back to back', () {
      Feel.startCalmMusic();
      final order = <Music>[MusicDirector.current!];
      for (var i = 0; i < 40; i++) {
        order.add(MusicDirector.debugNextCalm());
      }
      for (var i = 1; i < order.length; i++) {
        expect(order[i], isNot(order[i - 1]), reason: 'repeat at step $i');
      }
      expect(order.toSet(), Music.calm.toSet());
      expect(order.where((m) => m.isFight), isEmpty);
    });
  });

  group('shipped audio files', () {
    test('every Sfx and Music asset exists in assets/', () {
      final missing = <String>[
        for (final c in Sfx.values)
          for (final take in c.assets)
            if (!File('assets/$take').existsSync()) take,
        for (final f in const [
          'ambience/amb_day.mp3',
          'ambience/amb_night.mp3',
          'ambience/amb_hospital.mp3',
        ])
          if (!File('assets/$f').existsSync()) f,
        for (final m in Music.values)
          if (!File('assets/${m.asset}').existsSync()) m.asset,
        // The FeelEvent cues and their takes (tap, place, deny …).
        for (final takes in kLegacyTakes.values)
          for (final take in takes)
            if (!File('assets/$take').existsSync()) take,
        for (final name in kLegacyLengthMs.keys)
          if (!File('assets/sfx/$name.wav').existsSync()) 'sfx/$name.wav',
      ];
      expect(missing, isEmpty);
    });

    test('every element swing has three takes, all shipped', () {
      for (final el in CreatureElement.values) {
        final takes = kAttackTakes[el.name];
        expect(takes, isNotNull, reason: el.name);
        expect(takes, hasLength(3), reason: el.name);
        for (final t in takes!) {
          expect(File('assets/$t').existsSync(), isTrue, reason: t);
        }
      }
    });

    test('round-robin never plays the same take twice in a row, and uses all', () {
      for (final n in [2, 3, 4]) {
        var last = -1;
        final seen = <int>{};
        for (var k = 0; k < 2000; k++) {
          final i = Feel.nextTake('rr-test-$n', n);
          expect(i, isNot(last));
          expect(i, inInclusiveRange(0, n - 1));
          seen.add(i);
          last = i;
        }
        expect(seen, hasLength(n));
      }
      expect(Feel.nextTake('rr-single', 1), 0);
    });

    test('a frequent cue has several takes, a big moment stays one sound', () {
      // Variety where it is heard over and over …
      for (final c in [Sfx.hitLight, Sfx.hitHeavy, Sfx.uiTab, Sfx.coin, Sfx.heal, Sfx.buff, Sfx.buildStart]) {
        expect(c.assets.length, greaterThan(1), reason: '$c');
      }
      expect(kLegacyTakes['deny']?.length ?? 1, greaterThan(1));
      // … and ONE gesture for the rare, meaningful ones (user 2026-11-30).
      for (final c in [Sfx.victory, Sfx.defeat, Sfx.levelup, Sfx.evolve, Sfx.hatch, Sfx.faint]) {
        expect(c.assets, hasLength(1), reason: '$c');
      }
    });
  });
}
