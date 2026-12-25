import 'game_tuning.dart';

// ── 80 levels, one era band of 10 at a time (user 2026-12-22) ─────────────
// "Alle Gebäude können bis maximal Level 80 gehen … mit jedem Äraaufstieg
// werden die nächsten 10 Level freigeschaltet." docs/balancing.md §14.
//
// Every per-level factor in the game was tuned for ten levels (era I). Carried
// on unchanged to 80 they explode — ×1.3^79 put a level-80 lumber camp at
// 4·10⁹ wood/h, ×1.25^79 a storehouse at 2·10¹⁰ room, ×1.05^79 the work XP of
// a post at 470/h (above the Training Grounds' 250). So the growth is split:
// levels 1–10 keep their exact curve, and every level after that adds only
// [Dials.lateLevelGrowthShare] of a level's exponent.

/// Levels per era band — the building cap rises by this with each era, the
/// same step the monsters' level cap takes ([Dials.levelsPerEra]).
int get kBuildingLevelsPerBand => GameTuning.i.count(Dials.levelsPerEra);

/// The exponent a compounding per-level factor is raised to at [level]:
/// `level − 1` up to the end of the first band (unchanged era-I curve), then
/// [Dials.lateLevelGrowthShare] per level. `factor^lateLevelExponent(L)` is
/// what replaced `factor^(L − 1)` everywhere a level compounds.
double lateLevelExponent(int level) {
  final band = kBuildingLevelsPerBand;
  final l = level < 1 ? 1 : level;
  final early = (l < band ? l : band) - 1;
  final late = l > band ? l - band : 0;
  return early + GameTuning.i.raw(Dials.lateLevelGrowthShare) * late;
}

/// The era band (1-based) [level] lies in: 1–10 → 1, 11–20 → 2 … 71–80 → 8.
int levelBandOf(int level) {
  final band = kBuildingLevelsPerBand;
  final l = level < 1 ? 1 : level;
  return (l - 1) ~/ band + 1;
}

/// The first level of [band] (1, 11, 21 …).
int firstLevelOfBand(int band) => (band - 1) * kBuildingLevelsPerBand + 1;
