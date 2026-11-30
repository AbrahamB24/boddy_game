import 'dart:io';

import 'package:boddygame/core/ui/feel.dart';
import 'package:boddygame/core/ui/music_director.dart';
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
      expect(MusicDirector.current, Music.battle);
      Feel.stopBattleMusic();
      expect(Music.calm, contains(MusicDirector.current));
    });

    test('overlapping fight screens are counted, not flagged', () {
      // Navigator order: the NEXT screen initStates before the previous one
      // disposes. The leaver must not silence the arriving screen.
      Feel.startCalmMusic();
      Feel.startBattleMusic(); // first fight screen
      Feel.startBattleMusic(); // a second one opens on top
      Feel.stopBattleMusic(); // the first is disposed
      expect(MusicDirector.current, Music.battle);
      Feel.stopBattleMusic();
      expect(MusicDirector.current, isNot(Music.battle));
    });

    test('a stray extra stop never goes negative', () {
      Feel.startCalmMusic();
      Feel.stopBattleMusic();
      Feel.stopBattleMusic();
      Feel.startBattleMusic();
      expect(MusicDirector.current, Music.battle);
    });

    test('the music switch silences everything and restores it', () {
      Feel.startCalmMusic();
      Feel.startBattleMusic();
      MusicDirector.setEnabled(false);
      expect(MusicDirector.current, isNull);
      MusicDirector.setEnabled(true);
      expect(MusicDirector.current, Music.battle);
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
      expect(order, isNot(contains(Music.battle)));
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
      ];
      expect(missing, isEmpty);
    });
  });
}
