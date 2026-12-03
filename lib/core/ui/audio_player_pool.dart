import 'dart:async';

import 'package:audioplayers/audioplayers.dart';
import 'package:flutter/foundation.dart';

/// Recycled [AudioPlayer]s for the WEB (performance round 3, 2026-12-03).
///
/// On the web every new [AudioPlayer] opens its own `AudioContext` the first
/// time it is given a source (audioplayers_web's `WrappedPlayer.recreateNode`:
/// `_audioContext ??= AudioContext()`), and creating one blocks the main
/// thread — measured 0.5–1.9 s per screen opening in a CPU profile, the
/// biggest part of the hitch when the Monsters screen first opened. A player
/// keeps its context when it is merely given another source, so instead of
/// disposing a released player it is parked here and handed out again; the
/// loading screen creates the contexts up front ([warm]).
///
/// The sound is unchanged: the same clip at the same volume through the same
/// kind of player — only WHICH JavaScript object plays it differs. Off the web
/// [take] makes a fresh player and [give] disposes, exactly as before.
abstract final class AudioPlayerPool {
  static final List<AudioPlayer> _spare = [];

  /// How many parked players to keep at most; anything beyond is disposed.
  static const int maxSpare = 24;

  @visibleForTesting
  static int get spareCount => _spare.length;

  /// A player to use: a parked one on the web when there is one, else new.
  static AudioPlayer take() =>
      kIsWeb && _spare.isNotEmpty ? _spare.removeLast() : AudioPlayer();

  /// Takes [p] back: stopped and parked on the web, disposed elsewhere.
  /// Never throws.
  static Future<void> give(AudioPlayer p) async {
    try {
      await p.stop();
    } catch (_) {}
    if (kIsWeb && _spare.length < maxSpare) {
      _spare.add(p);
      return;
    }
    try {
      await p.dispose();
    } catch (_) {}
  }

  /// Creates [count] players and gives each [asset] as its source, which on
  /// the web is what opens its audio context — so no screen, cue or piece of
  /// music has to open one later, mid-game. Web only; never throws.
  static Future<void> warm(int count, String asset) async {
    if (!kIsWeb) return;
    for (var i = 0; i < count; i++) {
      final p = AudioPlayer();
      try {
        await p.setSource(AssetSource(asset));
      } catch (_) {}
      _spare.add(p);
    }
  }
}
