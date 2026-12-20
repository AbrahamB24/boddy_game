import 'dart:math' as math;

import '../data/goods_definitions.dart';

// Gold: the currency that buys TIME (user design 2026-07-16, made scarce and
// dear on 2026-09-22).
//
// Gold gates nothing (no building, tech or dungeon costs it), so a player who
// ignores it loses no content — they only wait. It is now EARNED, not farmed:
//
//   daily goals · expeditions · the gold mine  →  gold  →  skip a wait
//
// Selling surplus pays next to nothing any more ([kSellPayoutFactor]) and a
// skipped minute costs ten coins ([kSecondsPerGold]), so a coin means something.
//
// Pure math only, no widgets and no controller: the trade sheet and the three
// speed-up buttons all read from here, so a rate can't drift between them.

// ── Selling ─────────────────────────────────────────────────

/// Trade value, in gold, of a bulk resource (wood, stone): 10 → 1. What barter and
/// the shop price against; a SALE pays a thousandth of it ([kSellPayoutFactor]).
const double kBasicSellRate = 0.1;

/// Gold per unit of a special resource (fish, meat, and whatever later eras
/// add). Worth ~3.5× a log because goods are scarce AND have a real sink —
/// healing. Selling them is meant to be a genuine trade-off, not free money.
const double kGoodsSellRate = 0.35;

/// What one unit of [resource] is WORTH, in gold, when it is traded — the
/// relative value that goods↔goods barter and buying goods with gold are priced
/// on. Gold itself is untradeable.
///
/// This is NOT what selling pays out (see [sellPayoutRate]): since 2026-09-22 a
/// sale pays only a thousandth of it, so a resource is worth its full value to
/// trade with and next to nothing to dump for gold.
///
/// Derived, never a per-resource table: era-scoped goods all price the same, so
/// a resource a later era introduces trades the day it appears with no change
/// here (see goods_definitions.dart).
double sellRate(String resource) {
  if (resource == 'gold') return 0;
  if (kGoodsDefs.containsKey(resource)) return kGoodsSellRate;
  return kBasicSellRate;
}

/// How much of a resource's trade value a SALE pays out (user 2026-09-22: "Holz
/// und Stein etc. können zu noch viel schlechteren Preisen verkauft werden, bsp.
/// 10000 für 1 Gold"). 1/1000: wood and stone go for 10 000 → 🪙 1, a special
/// resource for about 2 900 → 🪙 1.
///
/// The point is that gold must be WORTH something. Turning surplus into gold used
/// to be the easy way to get it (a day of wood ≈ 85 gold); now selling is a
/// drain for stock you cannot store, and gold comes from where it is EARNED —
/// daily goals, expeditions, the gold mine. Trading and buying keep the old
/// values ([sellRate]), so barter and the shop are unchanged.
const double kSellPayoutFactor = 0.001;

/// Gold per unit when SELLING [resource] for gold — [sellRate] cut down by
/// [kSellPayoutFactor].
double sellPayoutRate(String resource) =>
    sellRate(resource) * kSellPayoutFactor;

/// Gold from selling [amount] of [resource]. Floors: selling must never invent
/// a fraction of a coin.
int sellValue(String resource, double amount) =>
    (amount * sellPayoutRate(resource) + 1e-9).floor();

/// The smallest amount of [resource] worth selling — below this it rounds to 0
/// gold and would silently eat the resources.
double minSellable(String resource) {
  final rate = sellPayoutRate(resource);
  return rate <= 0 ? double.infinity : (1 / rate).ceilToDouble();
}

// ── Buying time ─────────────────────────────────────────────

/// Seconds of waiting one gold removes.
///
/// 1 gold ≈ 6 seconds, so a minute costs 10 gold and an hour 600 (user
/// 2026-09-22: "die Zeit abzukürzen ist viel viel teurer als jetzt" — it was 1
/// gold a minute). Gold is EARNED (daily goals and their chest, expeditions, the
/// gold mine), not bought with surplus any more — see [kSellPayoutFactor] — and
/// it is spent on the waits that matter: a day's worth of gold buys a quarter of an
/// hour, not an evening.
const double kSecondsPerGold = 6;

/// How the price grows with the time left: gold = (one minute's price) ×
/// minutes^[kSkipTimeExponent]. 1 = the old straight line (600 🪙/h).
///
/// 0.75 since 2026-11-28b (docs/balancing.md §9, §11 — the Clash-of-Clans
/// gem curve: 1 h ≈ 20× a minute, 1 day ≈ 13× an hour). The FIRST minute keeps
/// its 2026-09-22 price (10 🪙 — "viel viel teurer"), the curve only flattens
/// for long waits: 10 min 56, 1 h 216, 4 h 611, 1 day 2 340 (was 600 / 2 400
/// / 14 400). With build times now growing ×2 per level, a linear price made
/// every wait past level 4 cost days of earned gold — skipping meant nothing.
const double kSkipTimeExponent = 0.75;

/// Gold to skip [remainingSeconds] of a timer. Always at least 1 for a wait
/// that hasn't finished — a skip is never free.
///
/// Priced on the time REMAINING, not the total: paying to skip the last
/// minute of an eight-hour breeding job costs one minute's worth. Letting a
/// timer run down is always the cheaper play — and because the curve is
/// concave, splitting a wait into several skips only ever costs more — so gold
/// stays a convenience rather than the intended path.
int goldToSkip(Duration remaining) {
  if (remaining.inSeconds <= 0) return 0;
  final perMinute = 60 / kSecondsPerGold;
  final minutes = remaining.inSeconds / 60;
  // Under a minute stays linear (a 30-second skip is not 10 coins).
  final price = minutes <= 1
      ? perMinute * minutes
      : perMinute * math.pow(minutes, kSkipTimeExponent);
  return math.max(1, price.ceil());
}

/// Price factor on skipping a HEALING treatment with gold, on top of
/// [goldToSkip] (user 2026-12-17, balance Ära I). The optimiser style (3 hunts a
/// day, 60+ min of play, gold into every heal wait) reached the Era-I boss on
/// day 2.9–4.4, below the 5-day floor; paying the hut's wait with gold was part
/// of that. Measured with docs/qa/balance/2026-12-16-aera1/sim_aera1.js: x5
/// moves the optimiser to day 3.6–4.8 (x1: 2.9–4.4); the rest of the gap is
/// double playtime and the guild tower, which a price cannot close. Building,
/// training and expedition skips keep the plain price, and the tutorial's heal
/// skip is exempt (its purse is ~40–80 gold).
const double kHealSkipGoldMult = 5.0;

/// Assumed walking pace — ~100 steps/min — used ONLY to price a step skip at
/// the same gold/minute value every other wait already has
/// ([kSecondsPerGold]); it never gates or paces anything real (user
/// 2026-10-02: hunts run on real steps, see Expedition.isStepGated).
const double kAssumedStepsPerSecond = 100 / 60;

/// Gold to skip [remainingSteps] of a hunt. Same shape as [goldToSkip], just
/// converted through [kAssumedStepsPerSecond] first so a hunt reuses the
/// exact same gold economy instead of a second, unrelated rate.
int goldToSkipSteps(int remainingSteps) {
  if (remainingSteps <= 0) return 0;
  final equivalent = remainingSteps / kAssumedStepsPerSecond;
  return goldToSkip(Duration(seconds: equivalent.ceil()));
}
