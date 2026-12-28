/// Everything the settlement stores besides wood, stone and gold — the luxury
/// supplies, the raw resources later regions unlock, and the building elements
/// they are assembled into.
///
/// ── They belong to a REGION ──
/// A good is introduced by a region and stays available from then on. That is
/// what makes their SINKS scale (user requirement 2026-07-16: "es müsste etwas
/// sein, was skalierbar ist, da in einer neuen Ära auch neue Ressourcen
/// dazukommen"): nothing that spends supplies names `fish` or `meat` literally —
/// it asks for [goodsForRegion] and spends whatever that region has. Add a
/// GoodsDef with a later `regionOrder` and every sink picks it up with no
/// further code.
///
/// Storage is a jsonb blob (`resources.goods`, migration 0006), so a new good
/// needs no schema change either — that used to be a hardcoded column per good
/// plus two lines in ResourceModel, which is exactly what made "add a resource
/// next region" expensive.
library;

import 'dart:math' as math;

/// What ROLE a good plays. The three are spent by different systems and must
/// never be confused: a healing bill that could eat your clay would silently
/// stall construction.
enum GoodsKind {
  /// Gathered luxury (fish, meat) — what ACTIONS bill: healing, dungeon entry,
  /// crafting supplies.
  supply,

  /// A raw resource a region unlocks on the map (clay, lime, ore …). Gathered,
  /// never assembled, and only ever an input to that region's building element.
  raw,

  /// The region's BUILDING ELEMENT: assembled from the previous region's
  /// element plus the PREVIOUS region's raw. Buildings cost it PLUS the
  /// region's own fresh raw.
  element,
}

class GoodsDef {
  final String id;
  final String name;
  final String emoji;

  /// Region that introduces this good (matches AreaDef.battleStage — 1 = the
  /// first region).
  final int regionOrder;

  final GoodsKind kind;

  /// How many units one person consumes per hour, settlement-wide (population
  /// × this). All 0 today: goods are spent by ACTIONS (healing, dungeon
  /// entry), not by passive upkeep — a drain that runs while you're away
  /// punishes taking a break, and building upkeep was just removed for the
  /// same reason.
  final double consumptionPerCapitaPerHour;

  /// What one unit is ASSEMBLED from: `{'frame': 2, 'clay': 2}` = two of the
  /// region before's element plus two of the region before's raw. Empty for
  /// anything gathered (supplies and raws).
  ///
  /// Inputs may be the settlement's own fields ('wood'/'stone'/'gold') or
  /// another good. See GameEngine._tickGoods, which throttles production to
  /// what the inputs actually cover.
  final Map<String, double> refinedFrom;

  const GoodsDef({
    required this.id,
    required this.name,
    required this.emoji,
    required this.regionOrder,
    this.kind = GoodsKind.supply,
    this.consumptionPerCapitaPerHour = 0,
    this.refinedFrom = const {},
  });

  bool get isElement => kind == GoodsKind.element;
  bool get isSupply => kind == GoodsKind.supply;
}

/// ── The region ladder (user 2026-07-24) ──
/// Every region from II on introduces ONE new raw resource AND ONE building
/// element. The element ASSEMBLES the region before's element with the region
/// before's raw; the region's OWN new raw is spent RAW — a separate, visible
/// build ingredient on top of the element — and only the NEXT region gets it
/// folded in:
///
///     element(N)  = 2 × element(N−1) + 2 × rawForRegion(N−1)
///     building(N) costs  element(N) + rawForRegion(N)   ← the fresh raw
///
/// So a raw is "fresh" for exactly one region, then disappears into the next
/// element (user 2026-07-24: "in Ära 3 werden die beiden Güter aus Ära 2 zu
/// einem neuen Gut verarbeitet und ein neues kommt dazu"). Region I is the
/// root: wood AND stone are both region-I raws (both ResourceModel fields),
/// and region-II's element (the Timber Frame) is the one rung assembled from
/// two raws instead of element + raw.
///
/// Nothing ever transmutes. A Daub Wall literally contains the Timber Frame it
/// was daubed onto; stone never "becomes" steel. Two properties fall out of the
/// element chain and both are wanted:
///
///  * **Wood and stone stay equal, forever** — 128 each per region-VIII
///    element. They sit together in the first element, so every later
///    doubling hits both ("Stein soll sich gleichermassen weiterentwickeln",
///    for free).
///  * **The older the resource, the more of it you need.** Each newer raw
///    halves down the chain: 128 wood → 2 crystal. The fresh raw of the top
///    region (Aether) is never folded further — it caps the ladder.
///
/// One region-VIII element still costs 382 raw units against a region-II
/// element's 4.
const kGoodsDefs = <String, GoodsDef>{
  // ── Supplies: the luxury line, spent by ACTIONS ──
  // ONE luxury per region (user 2026-09-12, down from two: "dann nur ein
  // Gut" — two per region read as redundant padding rather than real
  // variety, since both are billed the same way by the same sinks). Still
  // cumulative and billed richest-first (goodsCost) — a region ADDS a
  // comfort good to the economy rather than replacing the old one; fish
  // still counts in region VIII. Names/emojis are free to retune in Dev
  // Mode. The other half of each former pair (honey, herbs, cheese, cloth,
  // silk, chocolate, porcelain, jewelry) was cut outright rather than pushed
  // to a later region — nothing else in the game named them (no item recipe
  // ever used them as an ingredient), so nothing else needed updating.
  'fish': GoodsDef(id: 'fish', name: 'Fish', emoji: '🐟', regionOrder: 1),
  // Renamed from 'fur' (user 2026-08-31: "Ab jetzt ist es nicht mehr fur
  // sondern meat") — id changed, not just the label, so existing saves need
  // supabase/rename_fur_to_meat.sql.
  //
  // MOVED to region 2 (user 2026-09-12: "Butcher kommt in die 2. Region") —
  // region 1 keeps fish as its one luxury; the Butcher Shop becomes region
  // 2's, taking the slot honey and herbs used to share.
  'meat': GoodsDef(id: 'meat', name: 'Meat', emoji: '🥩', regionOrder: 2),
  'wine': GoodsDef(id: 'wine', name: 'Wine', emoji: '🍷', regionOrder: 3),
  'spices': GoodsDef(
    id: 'spices',
    name: 'Spices',
    emoji: '🌶️',
    regionOrder: 4,
  ),
  'salt': GoodsDef(id: 'salt', name: 'Salt', emoji: '🧂', regionOrder: 5),
  'coffee': GoodsDef(id: 'coffee', name: 'Coffee', emoji: '☕', regionOrder: 6),
  'tea': GoodsDef(id: 'tea', name: 'Tea', emoji: '🍵', regionOrder: 7),
  'perfume': GoodsDef(
    id: 'perfume',
    name: 'Perfume',
    emoji: '🌸',
    regionOrder: 8,
  ),

  // ── The fresh raw each region unlocks (region II on). Region I's raws are
  //    wood AND stone — both live on ResourceModel's own fields, so they are
  //    not listed here. Each raw is the FRESH build ingredient of its own
  //    region and gets folded into the NEXT region's element (see the
  //    region-ladder note above).
  'clay': GoodsDef(
    id: 'clay',
    name: 'Clay',
    emoji: '🟤',
    regionOrder: 2,
    kind: GoodsKind.raw,
  ),
  'lime': GoodsDef(
    id: 'lime',
    name: 'Lime',
    emoji: '⚪',
    regionOrder: 3,
    kind: GoodsKind.raw,
  ),
  'ore': GoodsDef(
    id: 'ore',
    name: 'Ore',
    emoji: '⛏️',
    regionOrder: 4,
    kind: GoodsKind.raw,
  ),
  'coal': GoodsDef(
    id: 'coal',
    name: 'Coal',
    emoji: '⬛',
    regionOrder: 5,
    kind: GoodsKind.raw,
  ),
  'sand': GoodsDef(
    id: 'sand',
    name: 'Sand',
    emoji: '🟡',
    regionOrder: 6,
    kind: GoodsKind.raw,
  ),
  'crystal': GoodsDef(
    id: 'crystal',
    name: 'Marble',
    emoji: '💎',
    regionOrder: 7,
    kind: GoodsKind.raw,
  ),
  // Region VIII's fresh raw — the capstone. It is the one raw NEVER folded
  // into an element (there is no region-IX element), so it stays a pure
  // build ingredient at the very top of the ladder.
  'aether': GoodsDef(
    id: 'aether',
    name: 'Silver',
    emoji: '✨',
    regionOrder: 8,
    kind: GoodsKind.raw,
  ),

  // ── The building elements, one per region from II on ──
  'frame': GoodsDef(
    id: 'frame',
    name: 'Brick',
    emoji: '🪚',
    regionOrder: 2,
    kind: GoodsKind.element,
    // Wood 0.25, not 1 (balance-tester 2026-12-25, docs/balancing.md §16): a
    // Brickworks makes ~7× the UNITS per hour of a same-level Woodcutter (era
    // scale in the post mult), and it drains the wood STOCK every tick. At 1:1
    // half of all era-II wood became Brick that then sat at the store cap
    // (~700 h in 14 sim days) while wood stayed near 0 and nothing that costs
    // wood was affordable. Still a pyramid: Brick eats clay AND wood.
    refinedFrom: {'clay': 1, 'wood': 0.25},
  ),
  'daub': GoodsDef(
    id: 'daub',
    name: 'Mortar',
    emoji: '🧱',
    regionOrder: 3,
    kind: GoodsKind.element,
    refinedFrom: {'frame': 1, 'lime': 1},
  ),
  'plaster': GoodsDef(
    id: 'plaster',
    name: 'Iron Fittings',
    emoji: '🏛️',
    regionOrder: 4,
    kind: GoodsKind.element,
    refinedFrom: {'daub': 1, 'ore': 1},
  ),
  'truss': GoodsDef(
    id: 'truss',
    name: 'Steel',
    emoji: '🔩',
    regionOrder: 5,
    kind: GoodsKind.element,
    refinedFrom: {'plaster': 1, 'coal': 1},
  ),
  'clinker': GoodsDef(
    id: 'clinker',
    name: 'Glass',
    emoji: '🔥',
    regionOrder: 6,
    kind: GoodsKind.element,
    refinedFrom: {'truss': 1, 'sand': 1},
  ),
  'glasswork': GoodsDef(
    id: 'glasswork',
    name: 'Marble Work',
    emoji: '🔷',
    regionOrder: 7,
    kind: GoodsKind.element,
    refinedFrom: {'clinker': 1, 'crystal': 1},
  ),
  'vault': GoodsDef(
    id: 'vault',
    name: 'Silverwork',
    emoji: '💠',
    regionOrder: 8,
    kind: GoodsKind.element,
    refinedFrom: {'glasswork': 1, 'aether': 1},
  ),
};

/// The furthest region ANY good is authored for — the full material ladder's
/// own reach, regardless of how many regions have a map ([AreaDef]) yet
/// (user 2026-09-05: "alle Ressourcen angezeigt bekommen, welche im Spiel
/// vorhanden sind oder sein werden" — the eras menu used to loop over
/// [kAreaDefs] instead, which stopped at region III and silently dropped
/// every later region's goods, Crystal Vault included, even though this
/// file already defines them up to VIII).
int get kMaxRegionOrder =>
    kGoodsDefs.values.map((g) => g.regionOrder).fold(1, math.max);

/// The building element region [regionOrder] introduces, or null for region I
/// — which builds from raw wood and stone alone. THE one place the "what does
/// this region build with" rule lives; price a new region's buildings against
/// this PLUS rawForRegion(regionOrder) (the fresh raw), never against a
/// hardcoded id.
GoodsDef? elementForRegion(int regionOrder) {
  for (final g in kGoodsDefs.values) {
    if (g.isElement && g.regionOrder == regionOrder) return g;
  }
  return null;
}

/// The fresh raw resource region [regionOrder] unlocks on its map spots, or
/// null for region I — whose two raws (wood AND stone) are the settlement's
/// own fields.
GoodsDef? rawForRegion(int regionOrder) {
  for (final g in kGoodsDefs.values) {
    if (g.kind == GoodsKind.raw && g.regionOrder == regionOrder) return g;
  }
  return null;
}

/// Everything a settlement in region [regionOrder] holds that is NOT a
/// supply — the raws it has unlocked plus the elements it can assemble.
/// Cumulative: an older element stays the input of the newer one, and an
/// older raw keeps being mined. What the header strip shows next to the
/// luxuries.
List<GoodsDef> materialsForRegion(int regionOrder) =>
    kGoodsDefs.values
        .where((g) => !g.isSupply && g.regionOrder <= regionOrder)
        .toList()
      ..sort((a, b) {
        final byRegion = a.regionOrder.compareTo(b.regionOrder);
        return byRegion != 0 ? byRegion : a.id.compareTo(b.id);
      });

/// THE TWO THINGS REGION [regionOrder]'S BUILDINGS ARE PAID IN: its element
/// and its fresh raw (`building(N) = element(N) + rawForRegion(N)`). NOT
/// cumulative, on purpose — unlike [materialsForRegion], which lists
/// everything ever unlocked.
///
/// Region I returns empty: its two build resources are wood and stone, which
/// are ResourceModel's own fields rather than goods, so the caller pairs
/// them in.
///
/// The header strip's build half (user 2026-07-29: "Bauressourcen des
/// aktuellen Zeitalters"). An older element is still held and still consumed
/// by the workshop that assembles the current one — but it is the
/// workshop's business, not something you watch while deciding what to
/// build, and by region VIII the cumulative list was fourteen cells of
/// strip.
List<GoodsDef> buildGoodsOfRegion(int regionOrder) {
  final element = elementForRegion(regionOrder);
  final raw = rawForRegion(regionOrder);
  return [if (element != null) element, if (raw != null) raw];
}

/// The luxury region [regionOrder] itself introduces — again NOT cumulative
/// (that is [goodsForRegion], which sinks still bill against).
List<GoodsDef> luxuriesOfRegion(int regionOrder) =>
    kGoodsDefs.values
        .where((g) => g.isSupply && g.regionOrder == regionOrder)
        .toList()
      ..sort((a, b) => a.id.compareTo(b.id));

/// EVERY RESOURCE REGION [regionOrder] itself deals in, by id: its build pair
/// (region I: wood and stone, which are not goods) and its luxury. What one era's
/// shelf on the Resources page holds. Gold belongs to no region and is not here.
List<String> resourceIdsOfRegion(int regionOrder) => [
  if (regionOrder <= 1) ...const ['wood', 'stone'] else
    for (final g in buildGoodsOfRegion(regionOrder)) g.id,
  for (final g in luxuriesOfRegion(regionOrder)) g.id,
];

/// What one unit of [goodId] costs in RAW resources, all the way down the
/// ladder. The economy's headline number — 1 Crystal Vault = 128 wood +
/// 128 stone + 64 clay + 32 lime + 16 ore + 8 coal + 4 sand + 2 crystal — and
/// the honest way to price a late-region building.
Map<String, double> rawCostOf(String goodId, {double units = 1}) {
  final def = kGoodsDefs[goodId];
  if (def == null || def.refinedFrom.isEmpty) return {goodId: units};
  final out = <String, double>{};
  def.refinedFrom.forEach((input, per) {
    rawCostOf(
      input,
      units: units * per,
    ).forEach((raw, n) => out[raw] = (out[raw] ?? 0) + n);
  });
  return out;
}

// ── Was eine Raffinerie verbrennt (user 2026-07-31) ─────────
// "clay rafinery soll anzeigen, welche Ressourcen verbraucht werden, um die
// neue herzustellen"
//
// The recipe was in the data and enforced by the tick, and said nowhere: the
// Clay Refinery's card announced "+7/h 🪚" and never mentioned the 14 wood and
// 14 stone an hour that pays for it. A building whose whole nature is a TRADE
// has to state both halves, or its output reads as free.

/// The recipes among [goodIds] that are assembled rather than gathered, keyed by
/// the good. One step down the ladder only — what this building actually burns,
/// not what the good is worth in raw wood ([rawCostOf] answers that).
Map<String, Map<String, double>> refiningRecipes(Iterable<String> goodIds) {
  final out = <String, Map<String, double>>{};
  for (final id in goodIds) {
    final def = kGoodsDefs[id];
    if (def == null || def.refinedFrom.isEmpty) continue;
    out[id] = def.refinedFrom;
  }
  return out;
}

/// What producing [ratesPerHour] (units/h, keyed by good) burns per hour, keyed
/// by input. Rates for goods that are gathered rather than refined contribute
/// nothing — a Butcher Shop consumes no inputs.
Map<String, double> refiningInputsPerHour(Map<String, double> ratesPerHour) {
  final out = <String, double>{};
  ratesPerHour.forEach((good, rate) {
    if (rate <= 0) return;
    kGoodsDefs[good]?.refinedFrom.forEach((input, per) {
      out[input] = (out[input] ?? 0) + rate * per;
    });
  });
  return out;
}

/// The supplies a settlement in region [regionOrder] deals in: everything
/// introduced up to and including that region. Cumulative on purpose — a
/// region adds to your economy rather than replacing it, so fish still
/// matter in region III.
///
/// THE one place sinks ask about goods. Raws and elements are excluded: they
/// are construction currency, and a healing bill must never eat them.
List<GoodsDef> goodsForRegion(int regionOrder) {
  final supplies = kGoodsDefs.values.where((g) => g.isSupply);
  final list = supplies.where((g) => g.regionOrder <= regionOrder).toList()
    ..sort((a, b) {
      final byRegion = a.regionOrder.compareTo(b.regionOrder);
      return byRegion != 0 ? byRegion : a.id.compareTo(b.id);
    });
  // Defensive: a settlement whose region predates every supply would
  // otherwise have no currency for its sinks at all. Fall back to the
  // earliest ones.
  if (list.isEmpty && supplies.isNotEmpty) {
    final earliest = supplies
        .map((g) => g.regionOrder)
        .reduce((a, b) => a < b ? a : b);
    return supplies.where((g) => g.regionOrder == earliest).toList()
      ..sort((a, b) => a.id.compareTo(b.id));
  }
  return list;
}

/// Bills [total] units of "supplies" against region [regionOrder]'s goods,
/// paying from what the settlement ACTUALLY HAS ([stock]) — richest good
/// first.
///
/// ── Why not an even split ──
/// It used to divide the total evenly across the region's goods and round
/// each up, so **every** cost demanded at least one of EVERY good. That
/// deadlocked the game: region I's goods are fish AND meat, region 1 has no
/// meat spot, and meat first appears in region 2 — behind a boss you need to
/// heal to beat. Run out of meat and healing stops entirely, which is
/// exactly the trap the Healing Hut was ungated to avoid (docs/balancing.md
/// §4b). The old rule made *any* region good that lacks an early source a
/// soft-lock waiting to happen.
///
/// Paying from stock removes the whole class: as long as you have SOME of the
/// region's goods, you can pay. Supplies are supplies.
///
/// Richest-first on purpose: it spends the surplus you're sitting on and
/// protects the scarce good, which is what a player would do by hand.
///
/// When [stock] can't cover it the shortfall is still demanded (from the
/// richest good), so the caller's affordability check fails with a real number
/// instead of the cost silently shrinking to what you can afford.
Map<String, double> goodsCost(
  double total,
  int regionOrder,
  Map<String, double> stock,
) {
  final goods = goodsForRegion(regionOrder);
  if (goods.isEmpty || total <= 0) return const {};

  // Whole units only — a cost of "0.4 fish" can't be paid or displayed.
  var remaining = math.max(1, total.ceil());

  final byStock = goods.map((g) => g.id).toList()
    ..sort((a, b) {
      final byHave = (stock[b] ?? 0).compareTo(stock[a] ?? 0);
      // Id as the tie-break so an untouched settlement (all zero) still gets a
      // deterministic bill rather than one that depends on map order.
      return byHave != 0 ? byHave : a.compareTo(b);
    });

  final cost = <String, double>{};
  for (final id in byStock) {
    if (remaining <= 0) break;
    final take = math.min((stock[id] ?? 0).floor(), remaining);
    if (take <= 0) continue;
    cost[id] = take.toDouble();
    remaining -= take;
  }
  if (remaining > 0) {
    // Unaffordable: name the shortfall so the refusal can say what's missing.
    final id = byStock.first;
    cost[id] = (cost[id] ?? 0) + remaining;
  }
  return cost;
}
