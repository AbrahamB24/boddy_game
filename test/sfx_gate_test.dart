import 'package:boddygame/core/ui/ambience_director.dart';
import 'package:boddygame/core/ui/feel.dart';
import 'package:boddygame/core/ui/sfx_gate.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  final t0 = DateTime(2026, 11, 30, 12);
  SfxDecision ask(
    SfxGate g,
    String group, {
    int priority = 3,
    int lengthMs = 500,
    int gapMs = 40,
    required int atMs,
    String? handle,
  }) => g.request(
    group: group,
    handle: handle ?? group,
    priority: priority,
    length: Duration(milliseconds: lengthMs),
    gap: Duration(milliseconds: gapMs),
    now: t0.add(Duration(milliseconds: atMs)),
  );

  group('SfxGate: minimum gap', () {
    test('the same cue cannot start twice inside its gap', () {
      final g = SfxGate();
      expect(ask(g, 'tap', atMs: 0).play, isTrue);
      expect(ask(g, 'tap', atMs: 30).play, isFalse);
      expect(ask(g, 'tap', atMs: 50).play, isTrue);
      expect(g.dropped, 1);
    });

    test('different cues do not block each other', () {
      final g = SfxGate();
      expect(ask(g, 'a', atMs: 0).play, isTrue);
      expect(ask(g, 'b', atMs: 1).play, isTrue);
    });
  });

  group('SfxGate: voice limit and priority', () {
    test('never more than maxVoices sound at once', () {
      final g = SfxGate(maxVoices: 4);
      for (var i = 0; i < 20; i++) {
        ask(g, 'cue$i', atMs: i, priority: 3);
      }
      expect(g.peak, lessThanOrEqualTo(4));
      expect(g.active, lessThanOrEqualTo(4));
    });

    test('a louder cue replaces the quietest running one; an equal one is dropped', () {
      final g = SfxGate(maxVoices: 2);
      expect(ask(g, 'tick', atMs: 0, priority: 1).play, isTrue);
      expect(ask(g, 'hit', atMs: 1, priority: 3).play, isTrue);
      final equal = ask(g, 'hit2', atMs: 2, priority: 3);
      expect(equal.play, isTrue, reason: 'beats the priority-1 tick');
      expect(equal.evict, ['tick']);
      expect(ask(g, 'hit3', atMs: 3, priority: 3).play, isFalse, reason: 'nothing quieter left');
      final big = ask(g, 'victory', atMs: 4, priority: 5);
      expect(big.play, isTrue);
      expect(big.evict, hasLength(1));
    });

    test('voices free up when their clip has ended', () {
      final g = SfxGate(maxVoices: 1);
      expect(ask(g, 'a', atMs: 0, lengthMs: 100).play, isTrue);
      expect(ask(g, 'b', atMs: 50, priority: 3).play, isFalse);
      expect(ask(g, 'b', atMs: 150, priority: 3).play, isTrue);
    });

    test('the same clip restarting is not a second voice', () {
      final g = SfxGate(maxVoices: 1);
      expect(ask(g, 'x', atMs: 0, handle: 'x_v2', lengthMs: 400, gapMs: 0).play, isTrue);
      expect(ask(g, 'x2', atMs: 10, handle: 'x_v2', lengthMs: 400, gapMs: 0).play, isTrue);
      expect(g.active, 1);
    });

    test('a worst-case battle action stays within the voice limit', () {
      // swing + wide + 3 hits x (weight + impact) + sting + status + debuff + heal + tick
      final g = SfxGate();
      var n = 0;
      void fire(String c, int p) => ask(g, c, atMs: 5 * n++, priority: p, lengthMs: 700);
      for (final c in ['swing', 'wide', 'w1', 'i1', 'w2', 'i2', 'w3', 'i3', 'sting', 'status', 'debuff', 'heal', 'tick']) {
        fire(c, 3);
      }
      expect(g.peak, lessThanOrEqualTo(8));
    });
  });

  group('Feel: central click and volumes', () {
    setUp(() => Feel.debugMute());

    test('volumes clamp to 0..1', () async {
      await Feel.setSfxVolume(7);
      expect(Feel.sfxVolume, 1.0);
      await Feel.setMusicVolume(-1);
      expect(Feel.musicVolume, 0.0);
      Feel.debugReset();
    });
  });

  group('AmbienceDirector targets', () {
    setUp(() {
      Feel.debugMute();
      AmbienceDirector.debugReset();
    });
    tearDown(AmbienceDirector.debugReset);

    test('silent until the map asks for it', () {
      expect(AmbienceDirector.targets.values.every((v) => v == 0), isTrue);
    });

    test('day and night cross-fade with the night amount', () {
      var night = 0.0;
      AmbienceDirector.enterWorld(() => night);
      expect(AmbienceDirector.targets['day'], greaterThan(0));
      expect(AmbienceDirector.targets['night'], 0);
      night = 1.0;
      expect(AmbienceDirector.targets['day'], 0);
      expect(AmbienceDirector.targets['night'], greaterThan(0));
      night = 0.5;
      expect(AmbienceDirector.targets['day'], AmbienceDirector.targets['night']);
      AmbienceDirector.leaveWorld();
    });

    test('a full screen over the map silences the wind; the hospital plays alone', () {
      AmbienceDirector.enterWorld(() => 0);
      AmbienceDirector.cover(1);
      expect(AmbienceDirector.targets['day'], 0);
      AmbienceDirector.enterHospital();
      expect(AmbienceDirector.targets['hospital'], greaterThan(0));
      expect(AmbienceDirector.targets['day'], 0);
      AmbienceDirector.leaveHospital();
      AmbienceDirector.cover(-1);
      expect(AmbienceDirector.targets['day'], greaterThan(0));
      AmbienceDirector.leaveWorld();
    });

    test('the effects switch mutes the ambience', () {
      AmbienceDirector.enterWorld(() => 0);
      AmbienceDirector.enabled = false;
      expect(AmbienceDirector.targets.values.every((v) => v == 0), isTrue);
      AmbienceDirector.leaveWorld();
    });
  });
}
