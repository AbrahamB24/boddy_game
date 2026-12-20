import 'package:flutter/foundation.dart';
import 'package:supabase_flutter/supabase_flutter.dart';

/// Funnel analytics: tutorial steps, level-ups, battles, purchases …
///
/// Events go to `public.analytics_events` (migration 0076). Fire-and-forget:
/// a failure (offline, table not migrated yet) is swallowed and never reaches
/// the player. Keep names short, snake_case, and the set small (see
/// docs/analytics.md).
class GameAnalytics {
  GameAnalytics._();

  static bool enabled = true;

  static void log(String name, [Map<String, Object?> props = const {}]) {
    if (!enabled) return;
    try {
      final user = Supabase.instance.client.auth.currentUser;
      if (user == null) return;
      // ignore: discarded_futures
      Supabase.instance.client
          .from('analytics_events')
          .insert({'user_id': user.id, 'name': name, 'props': props})
          .then((_) {}, onError: (Object e) => debugPrint('[analytics] $e'));
    } catch (e) {
      // Supabase not initialised (tests, very early start): never the
      // player's problem.
      debugPrint('[analytics] $e');
    }
  }
}
