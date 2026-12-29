import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// How many of each item arrived since the Bag was last opened (user
/// 2026-08-29: the QuickPad's bag badge used to show the TOTAL held —
/// always a number, whether or not you'd looked. "Wenn ich einmal den
/// entsprechenden Reiter geöffnet habe, dann soll der Counter für neue
/// Items verschwinden. Dafür die entsprechenden Items markieren, welche neu
/// sind und wieviele").
///
/// Loot drops and finished crafts count; a deliberate Trade Center purchase
/// does not — you were already looking straight at it when it happened, the
/// same reason [GameEventLog] doesn't announce things you did yourself.
///
/// Per-device, like [GameEventLog]: this is "what's new to ME", not
/// settlement state, so it is never written to the DB.
class NewItems extends ChangeNotifier {
  static final NewItems _instance = NewItems._();
  factory NewItems() => _instance;
  NewItems._() {
    _load();
  }

  static const _prefsKey = 'new_items.v1';

  final Map<String, int> _counts = {};
  bool _loaded = false;

  /// itemId → how many are unseen. The badge's own number is [total]; the
  /// Bag screen reads this directly (via [snapshot]) to mark individual
  /// slots.
  int get total => _counts.values.fold(0, (s, n) => s + n);

  /// [total], but never more of an item than [owned] still holds.
  int totalWithin(Map<String, int> owned) => _counts.entries.fold(0, (s, e) {
    final held = owned[e.key] ?? 0;
    return s + (e.value < held ? e.value : held);
  });

  Future<void> _load() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      _seenEggs.addAll(prefs.getStringList(_eggKey) ?? const []);
      final raw = prefs.getString(_prefsKey);
      if (raw != null) {
        final decoded = (jsonDecode(raw) as Map).cast<String, dynamic>();
        for (final e in decoded.entries) {
          final n = (e.value as num).toInt();
          if (n > 0) _counts[e.key] = n;
        }
      }
    } catch (_) {
      // A corrupt or missing store starts empty — never worth blocking on.
    }
    _loaded = true;
    notifyListeners();
  }

  Future<void> _persist() async {
    if (!_loaded) return;
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString(_prefsKey, jsonEncode(_counts));
    } catch (_) {
      // Non-fatal: a failed write just means this session's tail isn't kept.
    }
  }

  /// [itemId] gained [n] more, unseen.
  void add(String itemId, int n) {
    if (n <= 0) return;
    _counts[itemId] = (_counts[itemId] ?? 0) + n;
    _persist();
    notifyListeners();
  }

  /// One of [itemId] was used up: what is gone cannot still be new.
  void used(String itemId) {
    final n = _counts[itemId];
    if (n == null) return;
    if (n <= 1) {
      _counts.remove(itemId);
    } else {
      _counts[itemId] = n - 1;
    }
    _persist();
    notifyListeners();
  }

  /// A copy of the live counts, for the Bag screen to hold onto for its own
  /// lifetime. Read this BEFORE calling [markSeen] — that clears the live
  /// map (so the QuickPad badge goes to 0 immediately), but the screen
  /// itself keeps showing what WAS new, off its own snapshot, for as long
  /// as it stays open.
  Map<String, int> snapshot() => Map.of(_counts);

  /// Clears the live counts of [ids]. Called for a Bag drawer when it is
  /// opened (user 2026-12-26): a drawer you never looked into keeps its news
  /// for the next visit.
  void markSeen(Iterable<String> ids) {
    var changed = false;
    for (final id in ids.toList()) {
      if (_counts.remove(id) != null) changed = true;
    }
    if (!changed) return;
    _persist();
    notifyListeners();
  }

  // ── Eggs ──────────────────────────────────────────────────
  // Eggs are breeding jobs, not bag counts, so what is new among them is told
  // by the ids already looked at.
  static const _eggKey = 'seen_eggs.v1';
  final Set<String> _seenEggs = {};

  bool isNewEgg(String jobId) => _loaded && !_seenEggs.contains(jobId);

  /// The eggs drawer was opened with these eggs in it.
  Future<void> markEggsSeen(Iterable<String> jobIds) async {
    final ids = jobIds.toSet();
    if (!_loaded || ids.every(_seenEggs.contains)) return;
    // Hatched eggs drop out, so the list never grows past the bag.
    _seenEggs
      ..clear()
      ..addAll(ids);
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setStringList(_eggKey, _seenEggs.toList());
    } catch (_) {
      // Non-fatal, as in [_persist].
    }
  }
}
