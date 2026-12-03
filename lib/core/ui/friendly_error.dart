import 'package:flutter/foundation.dart' show debugPrint;

/// A sentence a PLAYER can act on, for any caught error (UX pass 2026-11-26).
///
/// Raw exceptions (`'$e'`: "PostgrestException(message: …, code: PGRST204)",
/// "ClientException: Failed to fetch") used to reach the screen as they were.
/// The raw text still goes to the debug log under [where].
String friendlyError(Object e, {String where = 'app', String? action}) {
  debugPrint('[$where] $e');
  final s = '$e'.toLowerCase();
  final offline =
      s.contains('socket') ||
      s.contains('failed to fetch') ||
      s.contains('network') ||
      s.contains('connection') ||
      s.contains('timeout') ||
      s.contains('timed out');
  if (offline) {
    return 'Could not reach the server. Check your connection and try again.';
  }
  final what = action == null ? 'That did not work' : '$action did not work';
  return '$what. Please try again in a moment.';
}
