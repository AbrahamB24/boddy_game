import 'dart:math' as math;

import 'building_definitions.dart' show BuildingEffect, WorkshopRole;
import 'goods_definitions.dart'
    show GoodsKind, kGoodsDefs, kMaxRegionOrder, resourceIdsOfRegion;
import '../../creatures/models/creature_enums.dart' show CreatureStat;

// ── WHICH effects a building has (user 2026-07-29) ─────────────────────────
// "Die Effekte bei den Gebäuden ist viel zu kompliziert aktuell. Bitte schreibe
// die aktuellen Effekte in den Code zu den Gebäuden, ich muss nicht neue
// Effekte hinzufügen können, diese nur einstellen."
//
// So the SHAPE lives here and the NUMBERS live in authoring. A building's set of
// effects — which posts it has, which resources it trickles, whether it grants
// housing or hunt lengths — is a design decision that belongs in the repo,
// where it is reviewable and cannot be half-deleted by a stray tap. What the
// author retunes constantly is the values, and those still come from the
// database and still apply to everyone instantly.
//
// That split is what let the authoring effects editor lose its type dropdown,
// its "+ Add Effect" and its per-row delete: with the shape fixed, the form is
// a list of numbers, which is all it ever needed to be.
//
// ── Authoring ──
// One entry per building id. Adding an effect to a building means adding a line
// HERE — that is the intended workflow, not a gap. A building missing from this
// map simply has no effects (roads, building plots, the pure housing pens).
//
// Seeded on 2026-07-29 from the author's live database, so code and game agreed
// from the first run. test/building_effects_test.dart pins the shapes that
// carry rules (the Scout Post's grants, the civil-service posts, housing).
//
// ── NO `xp` effect here (user 2026-07-30) ──
// "Jedes Gebäude, welches Monster «anstellt» soll EP geben. Jedes Gebäude gibt
// genau gleich viel EP."
//
// XP is not a per-building number any more, so it is not a shape either: any
// building with a `workshops` entry pays the settlement-wide work rate, and one
// with none pays nothing. See XpConfig.workPerHour and
// CreaturesController.xpRatePerHour — one rule, one dial in Species-Budget → XP.
//
// It WAS a per-building effect, authored on the eleven era-I buildings this
// table was seeded from and on none of the ~40 later ones with work posts. So
// every clay pit, refinery, luxury yard and special building from era II up
// stationed monsters that earned nothing, and adding an `xp` line to each would
// have left fifty numbers to keep equal by hand.

/// What a post's output grows by with every building level: +5 %, compounding
/// (user 2026-09-28: "Gebäude sollte immer n% durch jede Stufe bei den Effekten
/// steigen … dadurch soll es sinnvoll sein, die Gebäude upzugraden und nicht
/// jeweils ein neues zu bauen").
///
/// Every worker post uses it — production, build speed, healing, trade, breeding,
/// hatching, crafting, the trips' amplifiers — on top of the new monster seats a
/// level unlocks (the seats stay the main gain: they are absolute steps, this is
/// the percentage on each seat). A resource trickle and a store's room already
/// carry their own per-level percentages, and housing, queue/build slots and hunt
/// options stay absolute on purpose: a home for 7 monsters is not "+5 %".
const double kWorkerLevelGrowth = 1.05;

/// Wood/stone per hour ONE point of a posted monster's `production` stat makes
/// in a lumber camp or quarry (docs/balancing.md §2/§4).
///
/// Was 2 until the 2026-11-28 build-economy pass: a single starter (production
/// 36) in a level-1 Small Wood Camp then made 72 wood/h — 3.6× the whole
/// Castle and more than the same monster brings home from a gather trip — and
/// the full era-I settlement was paid for by day 4 of a 5–7-day era. At 0.5 a
/// posted monster earns about what it would on a trip (~1.2 wood/h per
/// gathering point), and the full build lands on day 6.
///
/// 0.5 → 0.2 in the second pass the same day (2026-11-28b), when every
/// producer got an IDLE BASE (BuildingDef.idleProductionAt) and the energy
/// stopped gating it: the base now carries the floor, a posted monster is the
/// bonus on top (~4 wood/h for an average one, as much as the empty L1 camp
/// itself). With 0.5 on top of the base the buildings made ~70 % of all wood
/// and stone and the stores overflowed from day 3. The live value sits in
/// `building_defs.effects` (supabase/balance_aufbau_kurven_2026-11.sql, which
/// supersedes the 0.5 of balance_aufbau_2026-11.sql).
const double kWoodStonePostMult = 0.2;

// ── Worker seats for 80 levels (user 2026-12-22) ───────────────────────────
// "Alle Gebäude können bis maximal Level 80 gehen und maximal 20 Monster haben
// … ich will nicht bei jedem Gebäude die genau gleiche Verteilung haben."
// docs/balancing.md §14. Every work post climbs from 1 seat at level 1 to
// [kMaxSeatsPerBuilding] at level 80 along one of three curves,
//   seats(L) = round(1 + 19 · ((L − 1) / 79)^p),  monotone, at most +1 a level,
// so a building fills up EARLY, EVENLY or LATE. A building with two posts (the
// Trade Center) splits the 20 between them.

/// Most monsters one building can station, at level 80.
const int kMaxSeatsPerBuilding = 20;

/// The three seat curves. End of each era (L10/20/…/80):
///   early  6 / 9 / 11 / 13 / 15 / 17 / 19 / 20 — the producers: their seats
///          ARE the output, and era I has to give a growing roster work.
///   even   3 / 6 /  8 / 10 / 13 / 15 / 18 / 20 — the services (heal, breed,
///          hatch, build, scout, craft, trade): a seat shortens a timer.
///   late   2 / 4 /  6 /  8 / 11 / 14 / 17 / 20 — stores and training: room
///          and XP that matter once the roster is big.
enum SeatCurve {
  early(0.6),
  even(1.0),
  late(1.4);

  final double exponent;
  const SeatCurve(this.exponent);

  /// Seats at [level] (1..80) for a post that reaches [top] at level 80.
  int seatsAt(int level, {int top = kMaxSeatsPerBuilding}) {
    var prev = 1;
    for (var l = 2; l <= level.clamp(1, 80); l++) {
      final raw = (1 + (top - 1) * math.pow((l - 1) / 79, exponent)).round();
      prev = raw.clamp(prev, prev + 1);
    }
    return prev;
  }
}

/// The per-level seat increments ([WorkshopRole.slotSteps]) of [curve] —
/// level 1 is the post's own `slots: 1`.
Map<int, int> seatSteps(SeatCurve curve, {int top = kMaxSeatsPerBuilding}) {
  final out = <int, int>{};
  for (var l = 2; l <= 80; l++) {
    final d = curve.seatsAt(l, top: top) - curve.seatsAt(l - 1, top: top);
    if (d > 0) out[l] = d;
  }
  return out;
}

/// +[by] at each of [levels] — the shape every count ladder (slots, queues,
/// hunt lengths, housing) is authored in.
Map<int, double> stepsAt(List<int> levels, {double by = 1}) => {
  for (final l in levels) l: by,
};

/// +[by] every [every] levels from [from] to [to] inclusive.
Map<int, double> stepsEvery(int from, int to, int every, {double by = 1}) => {
  for (var l = from; l <= to; l += every) l: by,
};

/// One building's authored effects, split the way BuildingDef stores them.
class BuildingEffects {
  /// Work posts — creatures stationed here and what their stat produces.
  final List<WorkshopRole> workshops;

  /// Everything worker-free: production trickles, housing, slot grants, the
  /// per-era palette.
  final List<BuildingEffect> effects;

  const BuildingEffects({this.workshops = const [], this.effects = const []});

  static const none = BuildingEffects();
}

/// The authored SHAPE of [id]'s effects, with each one's numbers taken from
/// [dbWorkshops] / [dbEffects] where the database has a match.
///
/// This is what makes "shape in code, numbers in authoring" actually work at
/// runtime. A authoring row replaces the whole def on load (see
/// GameDefsController), so without this a shape added or removed HERE would
/// never reach a settlement whose row was saved before the change — the code
/// table would be authoritative only for a fresh database.
///
/// Matching is by identity, not position: a workshop by its `resource`, an
/// effect by its (type, key). So reordering the table is harmless, an effect
/// the database no longer has keeps its code value, and one the database has
/// but the code does not is DROPPED — which is the point of fixing the shape.
///
/// A building the table doesn't know keeps its row untouched: authoring can
/// still create a brand-new building, and it must not come back effect-less.
BuildingEffects reconcileEffects(
  String id, {
  required List<WorkshopRole> dbWorkshops,
  required List<BuildingEffect> dbEffects,
}) {
  final authored = kBuildingEffects[id];
  if (authored == null) {
    return BuildingEffects(workshops: dbWorkshops, effects: dbEffects);
  }
  return BuildingEffects(
    workshops: [
      for (final a in authored.workshops)
        _mergeWorkshop(
          a,
          dbWorkshops.where((w) => w.resource == a.resource).firstOrNull,
        ),
    ],
    effects: [
      for (final a in authored.effects)
        _mergeEffect(
          a,
          dbEffects
              .where((e) => e.type == a.type && e.key == a.key)
              .firstOrNull,
        ),
    ],
  );
}

/// The code's post with the database's TUNABLE numbers. `stat` and `resource`
/// are shape and always come from the code — they decide what the post IS.
WorkshopRole _mergeWorkshop(WorkshopRole code, WorkshopRole? db) => db == null
    ? code
    : WorkshopRole(
        stat: code.stat,
        resource: code.resource,
        mult: db.mult,
        slots: db.slots,
        // A row saved while every post was flat (1) — or with no factor at all —
        // adopts the code's percentage, or the new growth would never reach a
        // settlement whose rows predate it. Any OTHER number is a deliberate
        // authoring tuning and stays.
        levelFactor: db.levelFactor == null || db.levelFactor == 1
            ? code.levelFactor
            : db.levelFactor,
        slotSteps: db.slotSteps,
        mults: db.mults.isEmpty ? code.mults : db.mults,
      );

/// The code's effect with the database's tunable numbers. `type` and `key` are
/// shape — and so is HOW IT GROWS.
///
/// The growth MODE follows the code, the values follow the row. An effect the
/// code authors as a percentage takes its factor from the row; one the code
/// authors as an explicit ladder takes its rungs from the row. What a row may
/// NOT do is bring back a ladder for an effect the code has since moved onto a
/// percentage — because `levelSteps` silently overrides `levelFactor`
/// (BuildingEffect.valueAtLevel), that leftover would make the percentage field
/// inert with nothing on screen saying why.
///
/// That is exactly what happened to the Storehouse (user 2026-07-30: "growth
/// per level (%) bei storehaus funktioniert nicht"): its rows were written
/// while it was authored as a 23-rung ladder, and every percentage typed
/// afterwards was swallowed by rungs nobody could see.
BuildingEffect _mergeEffect(BuildingEffect code, BuildingEffect? db) {
  if (db == null) return code;
  final codeUsesLadder = code.levelSteps.isNotEmpty;
  return BuildingEffect(
    type: code.type,
    key: code.key,
    value: db.value,
    era: db.era,
    levelFactor: db.levelFactor ?? code.levelFactor,
    levelSteps: codeUsesLadder ? db.levelSteps : const {},
  );
}

/// One `storage` effect per resource, all growing the same way — the shorthand
/// the two stores are authored with.
///
/// Per-resource because that is how the ceiling is set (user 2026-07-30: "jede
/// Ressource will ich einzeln pro Level einstellen können"); this only saves
/// repeating the same two numbers five times. Split any one of them out to give
/// it its own — that is the intended edit, not a workaround.
///
/// Growth is a PERCENTAGE (user 2026-07-30: "gold und storehaus will ich auch
/// einen prozentualen anstieg festlegen können"), so levelling compounds and
/// the one knob in authoring really governs the curve. It was an absolute
/// 23-rung ladder, which said the same thing in 23 numbers and — because an
/// authored step overrides the factor — made the percentage field inert.
///
/// Enter per-level steps in authoring to go back to exact rungs for a resource;
/// that still wins, as it does for every other effect.
List<BuildingEffect> _storageFor(
  List<String> resources, {
  required double atLevelOne,
  required double growthPerLevel,
}) => [
  for (final r in resources)
    BuildingEffect(
      type: 'storage',
      key: r,
      value: atLevelOne,
      levelFactor: growthPerLevel,
    ),
];

/// The Castle's base stock for every era from II on: room (500, +25 %/level)
/// for each resource the era deals in, and a small trickle of the era's raw
/// and luxury. Each effect starts at its own era ([BuildingEffect.era]), so a
/// resource appears on the Castle's card exactly when the settlement reaches
/// that era. The building ELEMENT gets room but no trickle: it is assembled by
/// a refinery from the era before's goods, never produced for free.
List<BuildingEffect> _castleEraBase() => [
  for (var r = 2; r <= kMaxRegionOrder; r++)
    for (final id in resourceIdsOfRegion(r)) ...[
      BuildingEffect(
        type: 'storage',
        key: id,
        value: 500,
        levelFactor: 1.25,
        era: r,
      ),
      if (!(kGoodsDefs[id]?.isElement ?? false))
        BuildingEffect(
          type: 'production',
          key: id,
          value: kGoodsDefs[id]?.kind == GoodsKind.raw ? 10 : 5,
          levelFactor: 1.5,
          era: r,
        ),
    ],
];

/// THE table. Keyed by building id; see [BuildingEffects].
final Map<String, BuildingEffects> kBuildingEffects = {
  // ── The stores (user 2026-07-30) ──
  // The Storehouse takes the era-I production resources and luxury goods; the
  // Vault takes coin. Later eras' goods have no entry yet, so they sit at the
  // base dial until one is added here — one line each.
  // Both stores are STAFFED since 2026-07-30 (user: "Die Lagerhäuser können wie
  // die Produktionsgebäude Monster beherbergen, wobei ihre Punkte in Logistics
  // die Lagerkapazität definieren"): the authored `storage` effects are the
  // empty building's room, and every posted logistician adds their own.
  //
  // The post's per-level factor is the SAME +25 %/level the ceilings use, so a
  // levelled store's staff keeps pace with the store instead of becoming a
  // rounding error against a 96k ceiling.
  'storehouse': BuildingEffects(
    workshops: [
      WorkshopRole(
        stat: CreatureStat.logistics,
        resource: WorkshopRole.kStorageRoom,
        // ONE DIAL PER RESOURCE (user 2026-07-30: "Ich muss den output pro
        // worker für jede Ressource einzeln einstellen können") — a store holds
        // several goods and a point of logistics need not be worth the same room
        // in each. Keyed by resource id; see WorkshopRole.mults.
        //
        // Seeded EQUAL at 10, which is exactly what the single flat dial did
        // before, so splitting the dial changed no number in the game — it only
        // made four numbers out of one. Room per point: a default species rolls
        // ~10 base +1/level, so a Lv-10 worker carries ~19 points ≈ +190 room
        // per resource against this store's own 500 at L1.
        mults: {'wood': 10, 'stone': 10, 'fish': 10, 'meat': 10, 'clay': 10, 'frame': 10},
        // The fallback for a resource with no dial of its own — a later era's
        // goods added to the ceilings above but not here.
        mult: 10,
        slots: 1,
        levelFactor: 1.25,
        slotSteps: seatSteps(SeatCurve.late),
      ),
    ],
    effects: [
      // +25 %/level, compounding: L1 500, L5 ≈ 1220, L10 ≈ 3725, L24 ≈ 96k —
      // room that keeps pace with a settlement whose production is itself on
      // a per-level curve.
      ..._storageFor(
        const ['wood', 'stone', 'fish', 'meat'],
        atLevelOne: 500,
        growthPerLevel: 1.25,
      ),
      // Era II (2026-12-24, storage rule: room >= the dearest single step): the
      // Storehouse also holds clay and bricks, or a level-17 brick bill (~1 100)
      // would not fit the Castle's 625.
      ..._storageFor(
        const ['clay', 'frame'],
        atLevelOne: 500,
        growthPerLevel: 1.25,
      ),
    ],
  ),
  'gold_vault': BuildingEffects(
    workshops: [
      WorkshopRole(
        stat: CreatureStat.logistics,
        resource: WorkshopRole.kStorageRoom,
        // ×4 the Storehouse's dial, because the Vault holds ONE resource and the
        // Storehouse's four each get the full amount — the same worker is worth
        // four times as much over there otherwise. Its own ceiling is 4× too.
        //
        // One resource, so one dial — but it is still keyed, so the Vault reads
        // the same way as the Storehouse and a second coin-like good would get
        // its own number rather than inheriting this one.
        mults: {'gold': 40},
        mult: 40,
        slots: 1,
        levelFactor: 1.25,
        slotSteps: seatSteps(SeatCurve.late),
      ),
    ],
    effects: [
      ..._storageFor(const ['gold'], atLevelOne: 2000, growthPerLevel: 1.25),
    ],
  ),
  'castle': BuildingEffects(
    effects: [
      BuildingEffect(
        type: 'production',
        key: 'wood',
        value: 20,
        levelFactor: 1.5,
      ),
      BuildingEffect(
        type: 'production',
        key: 'stone',
        value: 20,
        levelFactor: 1.5,
      ),
      BuildingEffect(
        type: 'housing',
        value: 5,
        levelSteps: {2: 5, 3: 5, 4: 5, 5: 5, 6: 5, 7: 5, 8: 5},
      ),
      BuildingEffect(
        type: 'production',
        key: 'gold',
        value: 1,
        levelFactor: 1.5,
      ),
      // ── The settlement's starting storage, now the Castle's own (user
      // 2026-08-31: "alle Anfangslagerplätze sollen vom Castle kommen") ──
      // Wood/stone/gold used to start from a flat dial nothing on screen
      // could point at (Dials.baseStorage/baseGoldStorage in
      // settlement_controller.dart — still there, but only as the fallback
      // for a resource no building, Castle included, stores yet). Same
      // starting numbers as that dial, so this changes no ceiling today; it
      // only gives them a building, and — like every other storage effect
      // in this table — a level to grow with.
      //
      // Fish joined them (user 2026-09-20: "der Startstorage kommt vom Castle
      // und nicht von der Siedlung") — it is the one luxury a player holds
      // from the first minute, so without a line here it sat on the flat dial
      // and showed up as "The settlement itself" until a Storehouse existed.
      ..._storageFor(
        const ['wood', 'stone', 'fish'],
        atLevelOne: 500,
        growthPerLevel: 1.25,
      ),
      // Gold: only a SMALL room here (2026-12-16, user: "Gold Vault bedeutender
      // machen"). At 2 000 the Castle held a week's income, so the Gold Vault
      // (+100 live) was worth nothing. At 400 the Castle fills in ~2 days of
      // play and the Vault (2 000 each, below) is what you build to SAVE.
      ..._storageFor(const ['gold'], atLevelOne: 400, growthPerLevel: 1.25),
      // ── Every new era gives the Castle a base stock too (user 2026-11-30:
      // "bei einem Ärawechsel soll das Castle auch von den neuen Ressourcen
      // einen Grundstock produzieren und Lager bieten") ──
      ..._castleEraBase(),
    ],
  ),
  'small_wood_camp': BuildingEffects(
    workshops: [
      WorkshopRole(
        stat: CreatureStat.production,
        resource: 'wood',
        mult: kWoodStonePostMult,
        slots: 1,
        levelFactor: kWorkerLevelGrowth,
        // Early curve (§14): 6 seats at L10, 20 at L80.
        slotSteps: seatSteps(SeatCurve.early),
      ),
    ],
  ),
  'small_quarry': BuildingEffects(
    workshops: [
      WorkshopRole(
        stat: CreatureStat.production,
        resource: 'stone',
        mult: kWoodStonePostMult,
        slots: 1,
        levelFactor: kWorkerLevelGrowth,
        // Early curve (§14): 6 seats at L10, 20 at L80.
        slotSteps: seatSteps(SeatCurve.early),
      ),
    ],
  ),
  'small_house': BuildingEffects(
    effects: [
      // Era I unchanged (2, +1 at L5 and L10 → 4); then +1 every 5 levels →
      // 18 at L80 (§14). Housing is not a work seat, so the 20-seat rule does
      // not cap it; it follows the catch-and-breed flow instead.
      BuildingEffect(
        type: 'housing',
        value: 2,
        levelSteps: {...stepsAt(const [5, 10]), ...stepsEvery(15, 80, 5)},
      ),
      // Gold 1 → 0.25 /h (gold balance pass 2026-11-02): houses are built by
      // the dozen, so a flat 1 /h each was a ~250 🪙/day income for doing
      // nothing — more than every earned source together.
      // supabase/balance_gold_2026_11.sql carries it to the live rows.
      BuildingEffect(
        type: 'production',
        key: 'gold',
        value: 0.25,
        levelFactor: 1.12,
      ),
    ],
  ),
  'large_house': BuildingEffects(
    effects: [
      BuildingEffect(
        type: 'housing',
        value: 5,
        // Era I unchanged (5 → 12 → 21 → 32 at L4/L7/L10), then +2 every 5
        // levels → 60 at L80 (§14).
        levelSteps: {4: 7, 7: 9, 10: 11, ...stepsEvery(15, 80, 5, by: 2)},
      ),
      // Gold 1 → 0.25 /h — see small_house.
      BuildingEffect(
        type: 'production',
        key: 'gold',
        value: 0.25,
        levelFactor: 1.1,
      ),
    ],
  ),
  // The era-II dwellings (§14). They had no effect, so their flat population
  // (25 / 35) ran on the global +50 %/level curve — 1 000+ monsters per pen at
  // level 80. An explicit ladder instead: L20 (end of era II) 40 / 55, L80
  // 85 / 115 — denser per cell than the Large House (60 on 9 cells).
  'pen_a_e2': BuildingEffects(
    effects: [
      BuildingEffect(
        type: 'housing',
        value: 25,
        levelSteps: stepsEvery(4, 80, 4, by: 3),
      ),
    ],
  ),
  'pen_b_e2': BuildingEffects(
    effects: [
      BuildingEffect(
        type: 'housing',
        value: 35,
        levelSteps: stepsEvery(4, 80, 4, by: 4),
      ),
    ],
  ),
  'fish_shop': BuildingEffects(
    workshops: [
      WorkshopRole(
        stat: CreatureStat.production,
        resource: 'fish',
        mult: 0.5,
        slots: 1,
        levelFactor: kWorkerLevelGrowth,
        // Early curve (§14): 6 seats at L10, 20 at L80.
        slotSteps: seatSteps(SeatCurve.early),
      ),
    ],
  ),
  'builder_camp': BuildingEffects(
    workshops: [
      WorkshopRole(
        stat: CreatureStat.construction,
        resource: WorkshopRole.kConstruction,
        mult: 0.5,
        slots: 1,
        levelFactor: kWorkerLevelGrowth,
        slotSteps: seatSteps(SeatCurve.even),
      ),
    ],
    effects: [
      // Queue places (§14): +1 at L8 (era I) and L18 (era II) as before,
      // then L40 / L70 — 1 + 4 = 5 waiting in the endgame.
      BuildingEffect(
        type: 'queueSlots',
        value: 0,
        levelSteps: stepsAt(const [8, 18, 40, 70]),
      ),
      // The second build slot comes with the Builder Camp ITSELF (was its
      // level 3; 2026-11-28b, docs/balancing.md §11): "1 slot at the start,
      // 2 early" — the camp unlocks at battle 4, i.e. on day 1–2.
      // Build sites (§14): +1 with the hall, +1 at L10 (end of era I), L30
      // and L55 — with the base 2: 3 → 4 → 5 → 6. The hall is unique
      // (maxCount 1), so this is the whole ladder.
      BuildingEffect(
        type: 'buildSlots',
        value: 1,
        levelSteps: stepsAt(const [10, 30, 55]),
      ),
    ],
  ),
  'healing_hut': BuildingEffects(
    workshops: [
      WorkshopRole(
        stat: CreatureStat.medicine,
        resource: WorkshopRole.kHealSpeed,
        mult: 0.002, // 2026-12-24 Stat-Hebel (was 0.00003 ≈ 0.1 %): an allrounder crew ≈ 25 %
        slots: 1,
        levelFactor: kWorkerLevelGrowth,
        slotSteps: seatSteps(SeatCurve.even),
      ),
    ],
    effects: [
      BuildingEffect(
        type: 'healSlots',
        value: 1,
        // Beds track the party (§14): 4 by L9 for the era-I party of 4, then
        // one per party seat / roster step — 4/5/6/7/7/8/9/9 by era.
        levelSteps: stepsAt(const [3, 6, 9, 15, 25, 40, 55, 70]),
      ),
      BuildingEffect(
        type: 'healQueue',
        value: 0,
        // The line behind the beds: 3 in era I as before, 9 at L75.
        levelSteps: stepsAt(const [2, 5, 8, 12, 20, 30, 45, 60, 75]),
      ),
    ],
  ),
  // Combat School (user 2026-09-05) — same shape as the Healing Hut just
  // above (slots + a line, both level-scaled), but NO `workshops` list: this
  // mirrors the old `caravanserai`, not `healing_hut`/`scout_post`. Staffing it would
  // mean picking one of the 8 fixed civilian work stats to reuse for
  // something thematically unrelated, and inventing a new one is the one
  // kind of change that re-rolls every creature's genes — not warranted
  // here. So an authored building always contributes its capacity, worked or
  // not.
  'trading_post': BuildingEffects(
    workshops: [
      WorkshopRole(
        stat: CreatureStat.trade,
        resource: WorkshopRole.kTradeRate,
        mult: 0.00003,
        slots: 1,
        levelFactor: kWorkerLevelGrowth,
        // Two posts share the 20 seats (§14): 10 each at L80.
        slotSteps: seatSteps(SeatCurve.even, top: 10),
      ),
      // The TRANSPORT post (was the Caravanserai's): one seat count, a dial per
      // part — cargo reads `carry`, road time reads `speed`. No `goods` part:
      // a transport's return is PRICED at send.
      WorkshopRole(
        stat: CreatureStat.carry,
        resource: WorkshopRole.kCaravan,
        slots: 1,
        levelFactor: kWorkerLevelGrowth,
        mults: {'carry': 0.003, 'travel': 0.002},
        // Two posts share the 20 seats (§14): 10 each at L80.
        slotSteps: seatSteps(SeatCurve.even, top: 10),
      ),
    ],
    effects: [
      // Percentage points off the spread: 5 at L1, +0.25 per level → 9.75
      // at L20 (its first era), 24.75 at L80. It ran on the global +50 %/level
      // curve, which hit the 60 % ceiling (tradeMaxDiscount) at L23 and left
      // every trader past that worthless (§14).
      BuildingEffect(
        type: 'trade',
        value: 5,
        levelSteps: stepsEvery(2, 80, 1, by: 0.25),
      ),
      // TRANSPORT seats (user 2026-12-20: the Caravanserai is folded into the
      // Trade Center — "ein Gebäude, in welchem ich handle und die Waren
      // aussende"). Same ladder the Caravanserai had: 1 at L1, +1 at L4 and L8.
      // The effect key stays `caravanSlots` (live config + DB use it).
      // Caravans on the road (§14): 1, +1 at L5 / 15 / 30 / 50 / 70 → 6.
      BuildingEffect(
        type: 'caravanSlots',
        value: 1,
        levelSteps: stepsAt(const [5, 15, 30, 50, 70]),
      ),
    ],
  ),
  'breeding_hut': BuildingEffects(
    workshops: [
      WorkshopRole(
        stat: CreatureStat.breeding,
        resource: WorkshopRole.kBreeding,
        mult: 1,
        slots: 1,
        levelFactor: kWorkerLevelGrowth,
        slotSteps: seatSteps(SeatCurve.even),
      ),
    ],
    effects: [
      BuildingEffect(
        type: 'breeding',
        value: 1,
        // Matings at once (§14): 3 in era I as before (L4, L10), then 8 at L80.
        levelSteps: stepsAt(const [4, 10, 20, 35, 50, 65, 80]),
      ),
    ],
  ),
  'hatchery': BuildingEffects(
    workshops: [
      WorkshopRole(
        stat: CreatureStat.breeding,
        resource: WorkshopRole.kHatching,
        mult: 1,
        slots: 1,
        levelFactor: kWorkerLevelGrowth,
        slotSteps: seatSteps(SeatCurve.even),
      ),
    ],
    effects: [
      BuildingEffect(
        type: 'breeding',
        value: 1,
        // Incubators (§14): a level behind the Breeding Farm's matings — 8 at L80.
        levelSteps: stepsAt(const [5, 11, 21, 36, 51, 66, 80]),
      ),
    ],
  ),
  // ONE post for the whole trip (user 2026-07-29: "travel time speed, carrying
  // capacity sind im gleichen effekt. D.h ich will einmal die Monster slots
  // eingeben und für beide effekte den wert angeben, welche sich auf die
  // gleichen Monster beziehen").
  //
  // It was two posts, each with its own seat count, so the same scout had to be
  // hired twice to be worth anything on both counts. Now: one seat count, and
  // one dial per part. Each part still reads the stat it amplifies — a fast
  // scout shortens the trip, a strong-backed one widens the load — so who you
  // post still matters, it just isn't two decisions any more.
  //
  // The two mults are the ones the old posts carried. `goods` is 0: gathering
  // yield is no building's job any more. Turn it up in authoring if the Scout
  // Post should raise it — the dial is there, it is simply off.
  'scout_post': BuildingEffects(
    workshops: [
      WorkshopRole(
        // The SLOT key and the hire ranking. Travel is what a scout post is
        // chiefly for, so the list is ordered by speed.
        stat: CreatureStat.speed,
        resource: WorkshopRole.kExpedition,
        slots: 1,
        levelFactor: kWorkerLevelGrowth,
        mults: {'travel': 0.0015, 'carry': 0.01, 'goods': 0},
        slotSteps: seatSteps(SeatCurve.even),
      ),
    ],
    effects: [
      BuildingEffect(
        type: 'huntOptions',
        value: 1,
        levelFactor: 1,
        // There are only FIVE hunt lengths (kCaptureHuntOptions), so four
        // grants open all of them: 500/1 000 at L1, 2 000 at L3, 5 000 at L7,
        // 10 000 at L11 (era II). Steps past that bought nothing (§14).
        levelSteps: stepsAt(const [3, 7, 11]),
      ),
      // TWO crews from level 1 (was one; 2026-11-28b, docs/balancing.md §11):
      // with a single trip slot the buildings made ~70–80 % of all wood and
      // stone. The Scout Post stays the whole supply (user 2026-07-29: "ohne
      // scout post darf keine expedition möglich sein") — it just supplies
      // more, earlier.
      BuildingEffect(
        type: 'expeditionSlots',
        value: 2,
        levelFactor: 1,
        levelSteps: {4: 1, 20: 1, 40: 1, 60: 1},
      ),
    ],
  ),
  'clay_camp_e2': BuildingEffects(
    workshops: [
      WorkshopRole(
        stat: CreatureStat.production,
        resource: 'clay',
        // ONE seat at L1 on the early curve (§14) instead of a flat 6; the
        // mult is 6 × the old 0.8, so the idle base (L1 seats × mult) and a
        // full L1 crew make exactly what they did.
        mult: 4.8,
        slots: 1,
        levelFactor: kWorkerLevelGrowth,
        slotSteps: seatSteps(SeatCurve.early),
      ),
    ],
  ),
  'clay_works_e2': BuildingEffects(
    workshops: [
      WorkshopRole(
        stat: CreatureStat.production,
        resource: 'clay',
        // 1 seat × 13 = the old 10 × 1.3 at L1, early curve (§14).
        mult: 13,
        slots: 1,
        levelFactor: kWorkerLevelGrowth,
        slotSteps: seatSteps(SeatCurve.early),
      ),
    ],
  ),
  // The Brickworks (era II, placeholder art, 2026-12-24): makes the era's building
  // material from clay + wood 1:1 (goods_definitions.dart). Same seat curve as the
  // camps, so one posted crew keeps up with one clay camp.
  'refinery_e2': BuildingEffects(
    workshops: [
      WorkshopRole(
        stat: CreatureStat.production,
        resource: 'frame',
        mult: 4.8,
        slots: 1,
        levelFactor: kWorkerLevelGrowth,
        slotSteps: seatSteps(SeatCurve.early),
      ),
    ],
  ),
  'workshop': BuildingEffects(
    workshops: [
      WorkshopRole(
        stat: CreatureStat.crafting,
        resource: WorkshopRole.kCrafting,
        mult: 40,
        slots: 1,
        levelFactor: kWorkerLevelGrowth,
        slotSteps: seatSteps(SeatCurve.even),
      ),
    ],
    // THE BENCHES AND THE LINE (user 2026-07-30). Each bench runs at the full
    // crafting rate, so a second one really doubles the Workshop's output —
    // hence a slower ladder for benches than for the queue behind them.
    effects: [
      BuildingEffect(
        type: 'craftSlots',
        value: 1,
        // Benches (§14): 4 at L20 (its first era), 8 at L80.
        levelSteps: stepsAt(const [5, 12, 20, 35, 50, 65, 80]),
      ),
      BuildingEffect(
        type: 'craftQueue',
        value: 2,
        levelSteps: stepsAt(const [4, 10, 16, 25, 40, 55, 70]),
      ),
    ],
  ),
  'training_grounds': BuildingEffects(
    workshops: [
      WorkshopRole(
        stat: CreatureStat.construction,
        resource: WorkshopRole.kTraining,
        mult: 0,
        // LATE curve (§14): 1 seat at L1, 4 at L20 (the old flat 4, reached by
        // the end of its first era), 20 at L80. 250 XP/h a seat is the
        // strongest XP tap in the game, so it opens last.
        slots: 1,
        slotSteps: seatSteps(SeatCurve.late),
      ),
    ],
    // The Combat School is gone (user 2026-12-23): lessons are learned here now.
    effects: [
      BuildingEffect(
        type: 'trainSlots',
        value: 1,
        levelSteps: stepsAt(const [5, 10, 20, 35, 50, 65, 80]),
      ),
      BuildingEffect(
        type: 'trainQueue',
        value: 0,
        levelSteps: stepsAt(const [2, 6, 12, 25, 40, 60, 75]),
      ),
    ],
  ),
};
