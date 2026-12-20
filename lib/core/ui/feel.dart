import 'dart:math' as math;

import 'package:audioplayers/audioplayers.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../../features/creatures/models/creature_enums.dart';
import '../../features/creatures/models/status_effects.dart';
import 'ambience_director.dart';
import 'audio_player_pool.dart';
import 'music_director.dart';
import 'sfx_gate.dart';
import 'sfx.g.dart';

export 'music_director.dart' show Music;
export 'sfx.g.dart' show Sfx;

// ── How an action FEELS (user 2026-07-30) ────────────────────
// "Finde in der gesamten App Verbesserungen zum Ui und UX, so dass es sich
// besser anfühlt, das Spiel zu spielen."
//
// Before this, the whole game was silent and only the BATTLE buzzed: three
// HapticFeedback calls in battle_screen and nothing anywhere else. Placing a
// building, hiring a worker, sending an expedition, finishing a craft — every
// one of them landed with no sensation at all, which is why they felt like form
// submissions rather than things that happened.
//
// One facade for both channels, named by WHAT HAPPENED rather than by which
// vibration or clip to use ([Feel.tap], [Feel.place], [Feel.success] …). Call
// sites therefore say what the moment is, and the mapping stays in one file —
// which is the only way a game keeps a consistent voice as it grows.
//
// Both channels are OPTIONAL and independently switchable, persisted with
// shared_preferences and default to on. The switches live in the Profile's
// Preferences (user 2026-09-20 — the old header speaker icon is gone).
//
// Everything is fire-and-forget and error-swallowing: a missing asset, a device
// with no vibrator, a headless test — none of them may break a tap. Note that
// this needs [_fireAndForget] rather than a try/catch, because the failure of a
// call nobody awaits arrives later and lands as an unhandled async error.
enum FeelEvent {
  /// An ordinary confirm: a button that did something small.
  tap,

  /// Something was SET DOWN in the world — a building placed or dropped after a
  /// drag, a road painted.
  place,

  /// A thing finished or was accepted: a worker hired, an expedition sent, a
  /// treatment started.
  success,

  /// Resources or items arrived — loot claimed, a craft collected, a trade paid.
  collect,

  /// Earned something bigger: a level, an evolution, an era.
  fanfare,

  /// REFUSED. Not enough goods, no room, not your turn.
  deny,

  /// Somebody or something is waiting on you: a friend in the PvP lobby, a
  /// message, your turn in a match you stepped out of (user 2026-09-19).
  alert,
}

/// How hard a cue taps the phone, for cues played through [Feel.sfx].
enum FeelHaptic { light, medium, heavy }

/// The one place that decides what each moment sounds and feels like.
class Feel {
  Feel._();

  static const _soundKey = 'feel_sound_on';
  static const _hapticsKey = 'feel_haptics_on';
  static const _musicKey = 'feel_music_on';
  static const _sfxVolumeKey = 'feel_sfx_volume';
  static const _musicVolumeKey = 'feel_music_volume';

  static bool _soundOn = true;
  static bool _hapticsOn = true;
  static bool _musicOn = true;
  static bool _loaded = false;
  static double _sfxVolume = 1.0;
  static double _musicVolume = 1.0;

  /// Whether sound effects play. Persisted.
  static bool get soundOn => _soundOn;

  /// Whether background music plays. Persisted, separate from [soundOn]: effects
  /// without music (or the reverse) is an ordinary preference. A player who had
  /// muted "Sound & music" before this switch existed stays muted (see [load]).
  static bool get musicOn => _musicOn;

  /// Master volume of the sound effects and the ambience, 0..1. Persisted.
  static double get sfxVolume => _sfxVolume;

  /// Master volume of the music, 0..1. Persisted.
  static double get musicVolume => _musicVolume;

  /// Whether the phone buzzes. Persisted. Independent of [soundOn] on purpose:
  /// silent-but-buzzing is a real preference (and the usual one in public).
  static bool get hapticsOn => _hapticsOn;

  /// One player per CLIP (each take of a cue has its own), so a fanfare cannot cut
  /// off a tap, takes of a frequent cue overlap instead of cutting each other, and
  /// the same clip re-triggering restarts cleanly. Created lazily: a session that
  /// never makes a sound never opens an audio channel.
  static final Map<String, AudioPlayer> _voicePlayers = {};

  /// Upper bound on live clip players (least recently used is disposed first).
  static const int _kMaxVoicePlayers = 14;

  /// Which cues may sound at once, and how often (see [SfxGate]).
  static final SfxGate _gate = SfxGate();
  static final math.Random _rng = math.Random();
  static final Map<String, int> _lastTake = {};

  /// The last time anything richer than a plain click played, so the central
  /// button click can stand down when a real sound already answers the tap.
  static DateTime _lastRichAt = DateTime.fromMillisecondsSinceEpoch(0);

  /// Loads the two switches. Safe to call more than once; safe to skip entirely
  /// (the defaults are on).
  static Future<void> load() async {
    if (_loaded) return;
    _loaded = true;
    try {
      final prefs = await SharedPreferences.getInstance();
      _soundOn = prefs.getBool(_soundKey) ?? true;
      _hapticsOn = prefs.getBool(_hapticsKey) ?? true;
      _musicOn = prefs.getBool(_musicKey) ?? _soundOn;
      MusicDirector.enabled = _musicOn;
      _sfxVolume = (prefs.getDouble(_sfxVolumeKey) ?? 1.0).clamp(0.0, 1.0);
      _musicVolume = (prefs.getDouble(_musicVolumeKey) ?? 1.0).clamp(0.0, 1.0);
      MusicDirector.gain = _musicVolume;
      AmbienceDirector.gain = _sfxVolume;
      AmbienceDirector.enabled = _soundOn;
    } catch (e) {
      debugPrint('[Feel] preferences unavailable, using defaults: $e');
    }
    // ── "der Sound am Handy verschwindet nach der ersten Aktion" (user
    //    2026-08-29) ──
    // A known audioplayers/mobile gotcha, not a bug in any one clip: every
    // FeelEvent, every attack element and the battle theme each get their OWN
    // AudioPlayer (see _sound/attackSound/startBattleMusic above), and without
    // an explicit AudioContext, iOS leaves the shared AVAudioSession in
    // whatever ad-hoc state the FIRST player's own activate/deactivate cycle
    // left it in — the second player's .play() can then land on a session
    // that already tore itself down and produce nothing, silently. Setting
    // ONE global context up front (mixWithOthers, so no player's session
    // lifecycle fights another's for exclusive focus) is the documented fix.
    try {
      await AudioPlayer.global.setAudioContext(
        AudioContextConfig(
          focus: AudioContextConfigFocus.mixWithOthers,
        ).build(),
      );
    } catch (e) {
      debugPrint('[Feel] audio context unavailable: $e');
    }
  }

  static Future<void> setSoundOn(bool on) async {
    _soundOn = on;
    // SAVED FIRST (user 2026-09-28: "wenn ich Musik und Sounds ausschalte, bleibt
    // dies nicht gespeichert"). Stopping the players used to come before this
    // write, and an audioplayers `stop()` that never completes — it can, in a
    // browser — meant the switch was never stored at all.
    await _write(_soundKey, on);
    AmbienceDirector.enabled = on;
    if (!on) {
      for (final p in _voicePlayers.values) {
        try {
          await p.stop();
        } catch (_) {}
      }
    }
  }

  static Future<void> setMusicOn(bool on) async {
    _musicOn = on;
    MusicDirector.enabled = on;
    await _write(_musicKey, on);
  }

  /// Effects volume (and the ambience under them), 0..1.
  static Future<void> setSfxVolume(double v) async {
    _sfxVolume = v.clamp(0.0, 1.0);
    AmbienceDirector.gain = _sfxVolume;
    await _writeDouble(_sfxVolumeKey, _sfxVolume);
  }

  /// Music volume, 0..1.
  static Future<void> setMusicVolume(double v) async {
    _musicVolume = v.clamp(0.0, 1.0);
    MusicDirector.setGain(_musicVolume);
    await _writeDouble(_musicVolumeKey, _musicVolume);
  }

  static Future<void> _writeDouble(String key, double value) async {
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setDouble(key, value);
    } catch (e) {
      debugPrint('[Feel] could not persist $key: $e');
    }
  }

  static Future<void> setHapticsOn(bool on) async {
    _hapticsOn = on;
    // Confirm the switch with the thing it switches — the only honest preview.
    if (on) _fireAndForget(HapticFeedback.selectionClick(), 'haptics');
    await _write(_hapticsKey, on);
  }

  static Future<void> _write(String key, bool value) async {
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setBool(key, value);
    } catch (e) {
      debugPrint('[Feel] could not persist $key: $e');
    }
  }

  /// THE call site's whole job: say what happened.
  ///
  /// Never awaited by callers and never throws — a moment that cannot be felt
  /// still has to happen.
  static void of(FeelEvent event) {
    if (event != FeelEvent.tap) _lastRichAt = DateTime.now();
    _haptic(event);
    _sound(event);
  }

  /// The central button click, played by [Pressable] for EVERY button (user
  /// 2026-11-30: 145 buttons, 11 of them had a sound). It waits a moment and
  /// stands down if something richer already answered the tap (a dialog opening,
  /// a screen change, a success chime), so one tap is never two sounds.
  static void click() {
    if (!_soundOn) return;
    if (kIsWeb == false && _muteForTests) return;
    final at = DateTime.now();
    Future<void>.delayed(const Duration(milliseconds: 35), () {
      if (_lastRichAt.isAfter(at.subtract(const Duration(milliseconds: 5)))) return;
      _sound(FeelEvent.tap);
    });
  }

  // Shorthands, so a call reads as the moment rather than as a lookup.
  static void tap() => of(FeelEvent.tap);
  static void place() => of(FeelEvent.place);
  static void success() => of(FeelEvent.success);
  static void collect() => of(FeelEvent.collect);
  static void fanfare() => of(FeelEvent.fanfare);
  static void deny() => of(FeelEvent.deny);
  static void alert() => of(FeelEvent.alert);

  /// The refusal for an error toast: played unless the call site already
  /// answered the moment (a [deny] or any richer cue in the last 300 ms), so a
  /// toast never doubles a sound and never stays silent either.
  static void denyUnlessAnswered() {
    if (DateTime.now().difference(_lastRichAt) <
        const Duration(milliseconds: 300)) {
      return;
    }
    deny();
  }

  /// The lightest click there is, with NO sound: a building crossing into the
  /// next grid cell while it is dragged (user 2026-11-05, "Bauen soll sich gut
  /// anfühlen"). Haptic only — a clip per cell would be a machine gun.
  static void tick() {
    if (!_hapticsOn) return;
    try {
      _fireAndForget(HapticFeedback.selectionClick(), 'haptics');
    } catch (e) {
      debugPrint('[Feel] no haptics here: $e');
    }
  }

  /// A dragged building changed between "fits" and "does not fit". Haptic only:
  /// a soft tap when it starts to fit, a firmer one when it stops.
  static void snap({required bool fits}) {
    if (!_hapticsOn) return;
    try {
      _fireAndForget(
        fits ? HapticFeedback.lightImpact() : HapticFeedback.mediumImpact(),
        'haptics',
      );
    } catch (e) {
      debugPrint('[Feel] no haptics here: $e');
    }
  }

  /// Starts [work] and DISCARDS its outcome, errors included.
  ///
  /// Both channels are async platform calls, and a plain try/catch around a call
  /// that is never awaited catches nothing: the failure arrives later, as an
  /// unhandled async error. That is a red screen in debug and log noise in
  /// production for something as inconsequential as a device with no vibrator.
  static void _fireAndForget(Future<void> work, String what) {
    work.catchError((Object e) {
      debugPrint('[Feel] $what unavailable: $e');
    });
  }

  static void _haptic(FeelEvent event) {
    if (!_hapticsOn) return;
    try {
      switch (event) {
        // A selection click is the lightest thing the OS offers — right for
        // something that happens dozens of times a session.
        case FeelEvent.tap:
        case FeelEvent.collect:
          _fireAndForget(HapticFeedback.selectionClick(), 'haptics');
        case FeelEvent.success:
          _fireAndForget(HapticFeedback.lightImpact(), 'haptics');
        case FeelEvent.alert:
        case FeelEvent.place:
          _fireAndForget(HapticFeedback.mediumImpact(), 'haptics');
        case FeelEvent.fanfare:
          _fireAndForget(HapticFeedback.heavyImpact(), 'haptics');
        // A refusal should feel like one: the sharpest pattern available, so it
        // registers as "no" without a dialog.
        case FeelEvent.deny:
          _fireAndForget(HapticFeedback.vibrate(), 'haptics');
      }
    } catch (e) {
      debugPrint('[Feel] no haptics here: $e');
    }
  }

  static String _asset(FeelEvent event) => switch (event) {
    FeelEvent.tap => 'sfx/tap.wav',
    FeelEvent.place => 'sfx/place.wav',
    FeelEvent.success => 'sfx/success.wav',
    FeelEvent.collect => 'sfx/collect.wav',
    FeelEvent.fanfare => 'sfx/fanfare.wav',
    FeelEvent.deny => 'sfx/deny.wav',
    // No clip of its own yet: the success chime is the closest to "look here".
    FeelEvent.alert => 'sfx/message.mp3',
  };

  /// The takes of a FeelEvent clip: the frequent ones have several slightly
  /// different versions (generated by tool/audio), so repetition does not tire.
  static List<String> _takes(FeelEvent event) {
    final base = _asset(event);
    final key = base.substring(4, base.lastIndexOf('.'));
    return kLegacyTakes[key] ?? [base];
  }

  static int _priority(FeelEvent e) => switch (e) {
    FeelEvent.tap => 1,
    FeelEvent.place || FeelEvent.collect => 2,
    FeelEvent.success || FeelEvent.deny || FeelEvent.alert => 3,
    FeelEvent.fanfare => 5,
  };

  /// Every bundled clip, readied before the game shows (user 2026-11-03:
  /// "alle Assets beim Ladescreen vorladen"). On a phone an [AssetSource] is
  /// first copied out of the app bundle into a temp file the native player
  /// can open — the first tap or the first hit of a battle paid that copy
  /// as an audible delay. [AudioCache] does the copy now, behind the loading
  /// bar; the players then find the file already there. Never throws.
  static Future<void> preloadClips() async {
    if (kIsWeb == false && _muteForTests) return;
    final clips = <String>{
      for (final e in FeelEvent.values) ..._takes(e),
      for (final el in CreatureElement.values) ..._attackTakes(el),
      for (final c in Sfx.values) ...c.assets,
      // Only what plays at launch (the rotation always opens with the village
      // piece); the other themes stream when their turn comes (about 2 MB each
      // would otherwise delay the loading screen).
      Music.village.asset,
    };
    await Future.wait([
      for (final clip in clips)
        // One at a time per clip, so a missing one (not every element has
        // its own attack clip yet) cannot fail the rest.
        AudioCache.instance.load(clip).then<void>((_) {}, onError: (Object _) {}),
    ]);
    // Web: open every audio context the game will use NOW, behind the loading
    // bar — the voices' players plus a few for the music's cross-fades and the
    // ambience loops (see AudioPlayerPool).
    await AudioPlayerPool.warm(_kMaxVoicePlayers + 6, _takes(FeelEvent.tap).first);
  }

  /// Which of [count] takes of the cue [group] plays next: random, but never
  /// the one that played last. Pure apart from that memory; tested.
  @visibleForTesting
  static int nextTake(String group, int count) {
    if (count <= 1) return 0;
    var i = _rng.nextInt(count);
    if (i == (_lastTake[group] ?? -1)) i = (i + 1) % count;
    _lastTake[group] = i;
    return i;
  }

  /// THE one place a clip is started. Picks a take (never the same one twice in a
  /// row), asks the [SfxGate] whether the moment has room for it, and plays it on
  /// the clip's own low-latency player. Never throws.
  static void _playCue(
    List<String> takes, {
    required int priority,
    required int lengthMs,
    double volume = 1.0,
    int gapMs = 40,
    void Function()? onError,
  }) {
    if (!_soundOn) return;
    // Tests and headless runs have no audio platform channel; trying to open one
    // there logs a wall of noise for no benefit.
    if (kIsWeb == false && _muteForTests) return;
    final group = takes.first;
    final asset = takes[nextTake(group, takes.length)];
    final decision = _gate.request(
      group: group,
      handle: asset,
      priority: priority,
      length: Duration(milliseconds: lengthMs),
      gap: Duration(milliseconds: gapMs),
      now: DateTime.now(),
    );
    if (!decision.play) return;
    for (final h in decision.evict) {
      final p = _voicePlayers[h];
      if (p != null) _fireAndForget(p.stop(), 'evict');
    }
    try {
      // Android can only hold so many native players/SoundPools: with one per
      // clip (100+) the pool eventually refuses every new one and ALL sound
      // dies, music included (user 2026-11-30). Keep the most recent few and
      // dispose the least recently used.
      final existing = _voicePlayers.remove(asset);
      if (existing != null) _voicePlayers[asset] = existing; // mark most recent
      while (_voicePlayers.length >= _kMaxVoicePlayers && existing == null) {
        final oldest = _voicePlayers.keys.first;
        final old = _voicePlayers.remove(oldest);
        _lastTake.remove(oldest);
        if (old != null) {
          // Parked for reuse on the web (its audio context is expensive to
          // open again), disposed elsewhere — see AudioPlayerPool.
          _fireAndForget(AudioPlayerPool.give(old), 'dispose');
        }
      }
      final player = _voicePlayers.putIfAbsent(asset, () {
        final p = AudioPlayerPool.take();
        // LOW LATENCY is the mode for short cues (SoundPool on Android,
        // AVAudioPlayer preloaded on iOS). The default mediaPlayer mode spins up
        // a full media pipeline per play: on a 130 ms click that is audible as a
        // delay, and short clips are sometimes dropped outright — which is
        // exactly the "I hear nothing" this had (user 2026-07-30).
        _fireAndForget(p.setPlayerMode(PlayerMode.lowLatency), 'player mode');
        // One-shot: never loop, and release nothing between plays so a repeated
        // cue does not re-prepare its source every time.
        _fireAndForget(p.setReleaseMode(ReleaseMode.stop), 'release mode');
        return p;
      });
      player
          .play(AssetSource(asset), volume: (volume * _sfxVolume).clamp(0.0, 1.0))
          .catchError((Object e) {
            debugPrint('[Feel] $asset unavailable: $e');
            onError?.call();
          });
    } catch (e) {
      debugPrint('[Feel] could not play $asset: $e');
    }
  }

  static void _sound(FeelEvent event) {
    final length = kLegacyLengthMs[_asset(event).substring(4, _asset(event).lastIndexOf('.'))] ?? 600;
    _playCue(
      _takes(event),
      priority: _priority(event),
      lengthMs: length,
      // The tap is also fired by the central click: a wider gap makes the two
      // collapse into one sound whichever comes first.
      gapMs: event == FeelEvent.tap ? 80 : 40,
    );
  }

  // ── Attack sounds, by element (user 2026-08-29) ──────────────
  // "Hier sind die Sound effects für die Attacken. Bitte für die jeweiligen
  // Elemente hinzufügen." One clip per CreatureElement (including `neutral`,
  // the basic attack's type), played through the same engine as every other cue.

  /// Elements whose own clip has FAILED to load at least once this session
  /// (2026-09-14: not every element has one bundled yet). Routed to neutral's
  /// clip from then on instead of re-attempting — and re-failing — the same
  /// missing asset on every single hit.
  static final Set<CreatureElement> _missingAttackClip = {};

  /// The takes of an element's swing (original, -4.5 %, +4.5 %; generated
  /// [kAttackTakes], user decision 2026-12-11): the most frequent fight sound
  /// no longer repeats the identical clip.
  static List<String> _attackTakes(CreatureElement element) {
    final el = _missingAttackClip.contains(element)
        ? CreatureElement.neutral
        : element;
    return kAttackTakes[el.name] ?? ['sfx/${el.name}_attack.mp3'];
  }

  /// Plays the element's attack clip. Called from battle_screen at the
  /// moment a struck event lands (hit or miss — the clip is the attack being
  /// thrown, not the impact).
  static void attackSound(CreatureElement element, {double volume = 1.0}) {
    _lastRichAt = DateTime.now();
    _playCue(
      _attackTakes(element),
      priority: 3,
      lengthMs: 900,
      volume: volume,
      gapMs: 60,
      onError: () {
        // First failure for this element: fall back to neutral's clip
        // immediately rather than leaving this hit silent. `.add` returns
        // false on a repeat, so a broken neutral clip can't recurse forever.
        if (element != CreatureElement.neutral && _missingAttackClip.add(element)) {
          attackSound(element, volume: volume);
        }
      },
    );
  }

  // ── Cues from tool/audio, by name ───────────────────────────
  // Everything beyond the seven UI moments above: construction, coins, level-up,
  // battle hits, catching, hatching, monster voices. The enum is GENERATED
  // (sfx.g.dart) together with the files, so a name cannot drift from its clip.

  /// Plays a named cue. [volume] scales it (1.0 = as mastered). [haptic] adds a
  /// matching tap on the phone. Never throws.
  static void sfx(Sfx cue, {double volume = 1.0, FeelHaptic? haptic}) {
    _lastRichAt = DateTime.now();
    if (haptic != null) _buzz(haptic);
    _playCue(
      cue.assets,
      priority: cue.priority,
      lengthMs: cue.lengthMs,
      volume: volume,
    );
  }

  static void _buzz(FeelHaptic h) {
    if (!_hapticsOn) return;
    try {
      _fireAndForget(switch (h) {
        FeelHaptic.light => HapticFeedback.lightImpact(),
        FeelHaptic.medium => HapticFeedback.mediumImpact(),
        FeelHaptic.heavy => HapticFeedback.heavyImpact(),
      }, 'haptics');
    } catch (e) {
      debugPrint('[Feel] no haptics here: $e');
    }
  }

  /// [sfx] after a delay — a hatchling's cry lands after the egg has cracked.
  static void sfxLater(Sfx cue, Duration after, {double volume = 1.0, FeelHaptic? haptic}) {
    // Not even scheduled when muted: a pending Timer would fail every widget test
    // that opens a screen with a delayed cue.
    if (!_soundOn || (kIsWeb == false && _muteForTests)) return;
    Future<void>.delayed(after, () => sfx(cue, volume: volume, haptic: haptic));
  }

  /// How the engine is doing: cues played, dropped (too soon or no room), evicted,
  /// and the most voices ever sounding at once. For tests and the debug log.
  static String get soundStats =>
      'played ${_gate.played}, dropped ${_gate.dropped}, evicted ${_gate.evicted}, peak voices ${_gate.peak}';

  /// A jingle is about to play: quiet the music under it for a moment.
  static void duckMusic([Duration hold = const Duration(milliseconds: 3200)]) =>
      MusicDirector.duck(hold);

  // ── Music ───────────────────────────────────────────────────
  // Two situations only: a fight, and everything else. Logic in [MusicDirector].

  /// Starts the calm rotation (village, title and wild pieces taking turns) for
  /// everything outside a fight: login, map, hunts, menus. Idempotent.
  static void startCalmMusic() => MusicDirector.startCalm();

  /// Browsers hold audio back until the first tap; the app root calls this on
  /// every pointer-down so music starts with the player's first touch.
  static void unlockAudio() {
    MusicDirector.nudge();
    AmbienceDirector.nudge();
  }

  /// Battle theme: on when a fight screen opens, off when it closes (win, loss,
  /// flee, navigating away); the calm rotation fades back in with its next piece.
  static void startBattleMusic() => MusicDirector.enterBattle();
  static void stopBattleMusic() => MusicDirector.leaveBattle();

  /// Set by the test harness (and anything else that must stay silent) so a
  /// widget test does not try to open six audio channels.
  static bool _muteForTests = false;

  @visibleForTesting
  static void debugMute() {
    _muteForTests = true;
    MusicDirector.silentForTests = true;
    AmbienceDirector.silentForTests = true;
  }

  @visibleForTesting
  static void debugReset() {
    _muteForTests = false;
    MusicDirector.silentForTests = false;
    AmbienceDirector.silentForTests = false;
    MusicDirector.enabled = true;
    _sfxVolume = 1.0;
    _musicVolume = 1.0;
    _gate.reset();
    _musicOn = true;
    _soundOn = true;
    _hapticsOn = true;
    _loaded = false;
  }
}

// ── Which cue belongs to which game concept ──────────────────
// Kept next to the cues so a new element or status gets its sound in one place
// and the compiler (exhaustive switches) says when one is missing.

extension ElementSfx on CreatureElement {
  /// A short flavour layer under the hit (neutral has none: its weight clip is
  /// the whole sound).
  Sfx? get impactSfx => switch (this) {
    CreatureElement.fire => Sfx.impactFire,
    CreatureElement.ice => Sfx.impactIce,
    CreatureElement.plant => Sfx.impactPlant,
    CreatureElement.lightning => Sfx.impactLightning,
    CreatureElement.water => Sfx.impactWater,
    CreatureElement.stone => Sfx.impactStone,
    CreatureElement.light => Sfx.impactLight,
    CreatureElement.shadow => Sfx.impactShadow,
    CreatureElement.neutral => null,
  };

  /// A monster's voice by type.
  Sfx get crySfx => switch (this) {
    CreatureElement.fire => Sfx.cryFire,
    CreatureElement.ice => Sfx.cryIce,
    CreatureElement.plant => Sfx.cryPlant,
    CreatureElement.lightning => Sfx.cryLightning,
    CreatureElement.water => Sfx.cryWater,
    CreatureElement.stone => Sfx.cryStone,
    CreatureElement.light => Sfx.cryLight,
    CreatureElement.shadow => Sfx.cryShadow,
    CreatureElement.neutral => Sfx.cryMid,
  };
}

extension MainStatusSfx on MainStatusKind {
  Sfx get sfx => switch (this) {
    MainStatusKind.burn => Sfx.statusBurn,
    MainStatusKind.frost => Sfx.statusFrost,
    MainStatusKind.freeze => Sfx.statusFreeze,
    MainStatusKind.poison => Sfx.statusPoison,
    MainStatusKind.fear => Sfx.statusFear,
    MainStatusKind.sleep => Sfx.statusSleep,
    MainStatusKind.petrify => Sfx.statusPetrify,
    MainStatusKind.paralysis => Sfx.statusParalysis,
    MainStatusKind.soaked => Sfx.statusSoaked,
    MainStatusKind.dazzled => Sfx.statusDazzled,
    MainStatusKind.confusion => Sfx.statusConfusion,
  };
}

extension DebuffSfx on SecondaryDebuffKind {
  Sfx get sfx => switch (this) {
    SecondaryDebuffKind.blind => Sfx.debuffBlind,
    SecondaryDebuffKind.speedDown => Sfx.debuffSlow,
    SecondaryDebuffKind.attackDown => Sfx.debuffAttack,
    SecondaryDebuffKind.defenseDown => Sfx.debuffDefense,
    SecondaryDebuffKind.regression => Sfx.debuffRegress,
  };
}

extension SelfBuffSfx on SelfBuffKind {
  Sfx get sfx => switch (this) {
    SelfBuffKind.armor => Sfx.buffArmor,
    SelfBuffKind.rage => Sfx.buffRage,
    SelfBuffKind.haste => Sfx.buffHaste,
  };
}
