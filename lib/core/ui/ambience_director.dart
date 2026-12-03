import 'dart:async';

import 'package:audioplayers/audioplayers.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';

import 'audio_player_pool.dart';

/// The quiet world under the music: wind and birds by day, wind and crickets by
/// night (cross-faded by the map's own night amount), and, only while its screen
/// is open, the hospital's bubbling pot with soft chimes.
///
/// Rules (user 2026-11-30): no building sounds yet. Buildings get theirs when each
/// is finished; the hospital is the only finished one, so it is the only building
/// layer here. Add a new building's loop to [_files] when that building is done.
///
/// The world layer is heard only while the settlement map is the screen on top: a
/// battle, a hunt or a menu pushed over it silences the wind, so a fight is pure
/// music and effects. [AudioRouteObserver] keeps the cover count.
class AmbienceDirector with WidgetsBindingObserver {
  AmbienceDirector._();

  static final AmbienceDirector _instance = AmbienceDirector._();

  static const _files = {
    'day': 'ambience/amb_day.mp3',
    'night': 'ambience/amb_night.mp3',
    'hospital': 'ambience/amb_hospital.mp3',
  };

  /// Where each loop sits (the files are mastered very low, -33 dB RMS). Turned
  /// down from 0.8 (user 2026-11-30: too loud by default).
  static const _level = {'day': 0.3, 'night': 0.3, 'hospital': 0.45};

  /// The effects switch (ambience is part of "Sound effects").
  static bool enabled = true;

  /// The effects volume slider, 0..1.
  static double gain = 1.0;

  /// Set by Feel.debugMute: widget tests have no audio platform channel.
  static bool silentForTests = false;

  static bool _appActive = true;
  static int _worldWanted = 0; // screens that want the world layer (the map)
  static int _covered = 0; // full screens pushed over the map
  static int _hospital = 0;
  static double Function() _night = () => 0;

  static final Map<String, AudioPlayer> _players = {};
  static final Map<String, double> _current = {};
  static Timer? _ramp;
  static Timer? _clock;

  /// What each loop should be at right now (0..1, before [gain]). Test hook too.
  @visibleForTesting
  static Map<String, double> get targets {
    final on = enabled && _appActive;
    final n = _night().clamp(0.0, 1.0);
    final world = on && _worldWanted > 0 && _covered == 0;
    return {
      'day': world ? (1 - n) * _level['day']! : 0,
      'night': world ? n * _level['night']! : 0,
      'hospital': on && _hospital > 0 ? _level['hospital']! : 0,
    };
  }

  static void attachLifecycle() => WidgetsBinding.instance.addObserver(_instance);

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    final active = state == AppLifecycleState.resumed;
    if (active == _appActive) return;
    _appActive = active;
    _update();
  }

  /// The settlement map is on screen: wind and birds (or crickets) may play.
  static void enterWorld(double Function() night) {
    _worldWanted++;
    _night = night;
    if (!(silentForTests && !kIsWeb)) {
      _clock ??= Timer.periodic(const Duration(seconds: 20), (_) => _update());
    }
    _update();
  }

  static void leaveWorld() {
    if (_worldWanted > 0) _worldWanted--;
    if (_worldWanted == 0) {
      _clock?.cancel();
      _clock = null;
    }
    _update();
  }

  /// A full screen was pushed over / popped off the map (dialogs do not count).
  static void cover(int delta) {
    _covered = (_covered + delta).clamp(0, 1000);
    _update();
  }

  static void enterHospital() {
    _hospital++;
    _update();
  }

  static void leaveHospital() {
    if (_hospital > 0) _hospital--;
    _update();
  }

  /// Browsers hold audio back until the first tap: try again on the next one.
  static void nudge() {
    if (silentForTests && !kIsWeb) return;
    for (final k in _files.keys) {
      final p = _players[k];
      if ((targets[k] ?? 0) > 0 && p != null && p.state != PlayerState.playing) {
        _players.remove(k);
        _current.remove(k);
        _fireAndForget(AudioPlayerPool.give(p));
      }
    }
    _update();
  }

  @visibleForTesting
  static void debugReset() {
    _worldWanted = 0;
    _covered = 0;
    _hospital = 0;
    _night = () => 0;
    enabled = true;
    gain = 1.0;
    _appActive = true;
  }

  static void _update() {
    if (silentForTests && !kIsWeb) return;
    final t = targets;
    for (final k in _files.keys) {
      final want = (t[k] ?? 0) * gain;
      if (want > 0 && _players[k] == null) _start(k);
    }
    _ramp ??= Timer.periodic(const Duration(milliseconds: 100), (_) => _step());
  }

  static void _start(String key) {
    try {
      // A parked player on the web (see AudioPlayerPool).
      final p = AudioPlayerPool.take();
      _players[key] = p;
      _current[key] = 0;
      unawaited(
        () async {
          try {
            await p.setReleaseMode(ReleaseMode.loop);
            await p.play(AssetSource(_files[key]!), volume: 0);
          } catch (e) {
            debugPrint('[Ambience] $key not started: $e');
            _players.remove(key);
            _current.remove(key);
            _fireAndForget(AudioPlayerPool.give(p));
          }
        }(),
      );
    } catch (e) {
      debugPrint('[Ambience] could not start $key: $e');
    }
  }

  /// Moves every loop toward its target by a small step: a slow, even fade.
  static void _step() {
    final t = targets;
    var moving = false;
    for (final k in _files.keys.toList()) {
      final p = _players[k];
      if (p == null) continue;
      final want = (t[k] ?? 0) * gain;
      var cur = _current[k] ?? 0;
      const step = 0.02;
      if ((want - cur).abs() <= step) {
        cur = want;
      } else {
        cur += want > cur ? step : -step;
        moving = true;
      }
      // Only talk to the platform when the level actually moved: a settled loop
      // used to get a setVolume channel call every 100 ms, forever (perf, 2026-11-30).
      if (cur != (_current[k] ?? 0)) {
        _current[k] = cur;
        _fireAndForget(p.setVolume(cur.clamp(0.0, 1.0)));
      }
      if (cur == 0 && want == 0) {
        // Silent for good: free the player instead of looping inaudibly.
        _players.remove(k);
        _current.remove(k);
        _fireAndForget(AudioPlayerPool.give(p));
      }
    }
    if (!moving && _players.isEmpty) {
      _ramp?.cancel();
      _ramp = null;
    }
  }

  static void _fireAndForget(Future<void> work) {
    work.catchError((Object e) {
      debugPrint('[Ambience] $e');
    });
  }
}
