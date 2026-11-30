/// What the gate decided about one request to play a sound.
class SfxDecision {
  const SfxDecision(this.play, [this.evict = const []]);

  /// Whether the cue may play at all.
  final bool play;

  /// Voices (by handle) that must be stopped to make room for it.
  final List<String> evict;
}

class _Voice {
  _Voice(this.handle, this.priority, this.end);
  final String handle;
  final int priority;
  final DateTime end;
}

/// Decides which sound effects actually play, so a busy moment stays readable
/// instead of turning into mush (user 2026-11-30: "wo ist es evtl. zu viel").
///
/// Two rules, both pure (no audio, so they are unit-tested):
///  * **Minimum gap per cue.** The same cue cannot start again within [gap] (a
///    button handler and the central tap click, a multi-hit landing together).
///  * **Voice limit with priorities.** At most [maxVoices] cues sound at once.
///    A new cue that outranks the quietest running one replaces it; one that does
///    not is dropped. Priorities run 1 (a tick) to 5 (victory, level-up).
class SfxGate {
  SfxGate({this.maxVoices = 8});

  final int maxVoices;
  final Map<String, DateTime> _last = {};
  final List<_Voice> _voices = [];

  /// Counters for the debug log / tests.
  int played = 0, dropped = 0, evicted = 0, peak = 0;

  int get active => _voices.length;

  /// [group] identifies the cue (all takes of a cue share one); [handle] is the
  /// concrete clip that would play, so it can be stopped if evicted later.
  SfxDecision request({
    required String group,
    required String handle,
    required int priority,
    required Duration length,
    required Duration gap,
    required DateTime now,
  }) {
    _voices.removeWhere((v) => !v.end.isAfter(now));
    final last = _last[group];
    if (last != null && now.difference(last) < gap) {
      dropped++;
      return const SfxDecision(false);
    }
    // The same clip restarts on its own player: it is not a second voice.
    _voices.removeWhere((v) => v.handle == handle);
    final evict = <String>[];
    if (_voices.length >= maxVoices) {
      _Voice? quietest;
      for (final v in _voices) {
        // List order is start order, so on a tie the OLDEST voice goes first.
        if (quietest == null || v.priority < quietest.priority) quietest = v;
      }
      if (quietest != null && quietest.priority < priority) {
        _voices.remove(quietest);
        evict.add(quietest.handle);
        evicted++;
      } else {
        dropped++;
        return const SfxDecision(false);
      }
    }
    _last[group] = now;
    _voices.add(_Voice(handle, priority, now.add(length)));
    played++;
    if (_voices.length > peak) peak = _voices.length;
    return SfxDecision(true, evict);
  }

  void reset() {
    _last.clear();
    _voices.clear();
    played = dropped = evicted = peak = 0;
  }
}
