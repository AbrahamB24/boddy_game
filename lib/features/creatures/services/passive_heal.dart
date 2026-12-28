// Passive healing (user 2026-12-26: "Heilung soll passiv funktionieren, aber
// sehr sehr langsam. Hospital kann es weiterhin deutlich beschleunigen").
//
// Every hurt monster that is not in the Hospital mends on its own: from empty to
// full in [kPassiveHealFull]. Lazy, like every other timer in the game — the
// hours the app was closed count, because only "since when" is stored.
//
// The stored time is per monster and only moves forward by the time the HP
// points actually paid out used up, so slow healing never loses its remainder.

/// From 0 HP to full without a Hospital. A treatment there takes minutes to a
/// few hours, so this stays the fallback and not the plan.
const Duration kPassiveHealFull = Duration(hours: 48);

/// One monster's step: how many HP are due, and the new "since when".
/// [since] null means the clock starts now.
({int gained, DateTime since}) passiveHealStep({
  required int hp,
  required int maxHp,
  required DateTime? since,
  required DateTime now,
}) {
  if (since == null || since.isAfter(now)) return (gained: 0, since: now);
  final missing = maxHp - hp;
  if (missing <= 0 || maxHp <= 0) return (gained: 0, since: now);
  final perPoint = kPassiveHealFull.inMicroseconds / maxHp;
  final due = (now.difference(since).inMicroseconds / perPoint).floor();
  if (due <= 0) return (gained: 0, since: since);
  if (due >= missing) return (gained: missing, since: now);
  return (
    gained: due,
    since: since.add(Duration(microseconds: (due * perPoint).round())),
  );
}
