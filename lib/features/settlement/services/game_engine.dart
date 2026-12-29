import 'dart:math' as math;

import '../data/building_definitions.dart';
import '../data/building_model.dart';
import '../data/goods_definitions.dart';
import '../data/water_cells.dart';

import '../models/energy_model.dart';
import '../models/placed_building.dart';
import '../models/resource_model.dart';
import 'daily_tasks.dart' show dateKeyFor;

// One row in the "where does this come from" breakdown tooltip — buildings
// of the same type are grouped together (count > 1) since the player thinks
// in terms of "my Lumber Camps", not individual grid positions. A negative
// amount is used for the goods-consumption row.
class ProductionSource {
  final String emoji;
  final String? imageUrl;
  // The BuildingDef's id, so a row can show the bundled asset [BuildingIcon]
  // ships for it instead of falling back to imageUrl/emoji — null for the
  // handful of non-building synthetic rows (population upkeep, eras).
  final String? defId;
  final String label;
  final int count;
  final double amount;

  const ProductionSource({
    this.emoji = '',
    this.imageUrl,
    this.defId,
    required this.label,
    required this.count,
    required this.amount,
  });
}

class GameTickResult {
  final EnergyModel energy;
  final ResourceModel resources;
  final List<PlacedBuilding> buildings;

  /// Hours of this tick that actually produced (energy-gated) — lets the
  /// controller accrue tick-proportional extras (passive BP) at exactly the
  /// same uptime the engine used.
  final double effectiveHours;

  /// The REAL hours this tick spans, whatever the energy was — what timers (a
  /// build, a craft) run on, since they no longer stretch with energy.
  final double realHours;

  /// Building id → the wall-clock moment it FINISHED, for any building that
  /// completed during this tick. A load-time catch-up folds hours of offline
  /// time into one tick, so a building that finished long ago would otherwise
  /// be reported "just now"; this lets the controller timestamp the event to
  /// the real finish. Empty when nothing completed.
  final Map<String, DateTime> completedAt;

  const GameTickResult({
    required this.energy,
    required this.resources,
    required this.buildings,
    this.effectiveHours = 0,
    this.realHours = 0,
    this.completedAt = const {},
  });
}

// ── Creature-worker economy ───────────────────────────────────────────────────
// TWO STREAMS since 2026-11-28b (user: "Produktion läuft immer weiter, auch
// wenn kein Monster im Gebäude ist oder alle zugewiesenen Monster K.O. sind"):
//   * `basePower` — what the BUILDINGS make on their own: every producer's
//     idle base (BuildingDef.idleProductionAt) plus authored `production`
//     effects on stock resources (the Castle). Runs in REAL time, whatever the
//     energy, so a settlement with an empty pool or a knocked-out crew still
//     ticks over.
//   * `workshopPower` — the MONSTERS' bonus on top, energy-gated as before.
// Live tick and offline catch-up are the same call, so they cannot disagree.
//
// The worker stream is the sum of its stationed creatures' relevant civilian stat (see
// WorkshopRole / SettlementController.workshopPower, which does the summing and
// hands tick() a ready-made `workshopPower` map keyed by resource, plus the
// pseudo-outputs 'construction' and 'research'). tick() therefore never touches
// creatures directly — it just spends that per-hour power, energy-gated, exactly
// as it used to spend the old building base+perWorker rates.
//
// Population is gone: captured creatures ARE the population. Housing buildings
// provide capacity (BuildingDef.housingCapacity) that caps how many creatures a
// player can own; nothing is "reserved" and there's no idle pool.
// ─────────────────────────────────────────────────────────────────────────────
class GameEngine {
  GameEngine._();

  // ── Road connectivity ─────────────────────────────────────
  // A building only "functions" (contributes production/housing/bonuses) if it
  // touches a road tile — edge-adjacent only, no diagonals — that is itself
  // part of a road network reachable from the Main Hall. Roads therefore aren't
  // gated by this check themselves; they ARE the network.
  static int _cellKey(int x, int y) => y * kGridCols + x;

  /// [_cellKey] of a cell, or null when it lies off the map.
  static int? _cellOf((int, int) c) {
    final (x, y) = c;
    if (x < 0 || y < 0 || x >= kGridCols || y >= kGridRows) return null;
    return _cellKey(x, y);
  }

  static Iterable<int> _borderCells(int x, int y, int w, int h) sync* {
    for (int i = 0; i < w; i++) {
      if (y - 1 >= 0) yield _cellKey(x + i, y - 1);
      if (y + h < kGridRows) yield _cellKey(x + i, y + h);
    }
    for (int j = 0; j < h; j++) {
      if (x - 1 >= 0) yield _cellKey(x - 1, y + j);
      if (x + w < kGridCols) yield _cellKey(x + w, y + j);
    }
  }

  static Set<String> connectedBuildingIds(List<PlacedBuilding> buildings) {
    final roadCells = <int>{};
    PlacedBuilding? mainHall;
    for (final b in buildings) {
      final def = placedDefOf(b);
      if (def == null || !b.isComplete) continue;
      if (def.isRoad) {
        // A road waiting in the Umbaumodus tray is not lying anywhere — its
        // old cell must not keep connecting buildings (the building loop
        // below already skips stored buildings the same way).
        if (b.isStored) continue;
        roadCells.add(_cellKey(b.gridX, b.gridY));
      } else if (def.isMainBuilding) {
        mainHall = b;
      }
    }
    if (mainHall == null) return {};
    final mainDef = placedDefOf(mainHall)!;

    // Flood-fill the road network starting from the Main Hall. A Castle
    // with GATES (user 2026-11-03: "mehrere Tore") starts it only at the road
    // cells in front of them; one without keeps the old rule, any road
    // touching its edge.
    final reachableRoads = <int>{};
    final frontier = <int>[];
    final gates = entrancesFor(mainDef.artId, mainDef.gridW, mainDef.gridH);
    final seeds = gates == null
        ? _borderCells(mainHall.gridX, mainHall.gridY, mainDef.gridW, mainDef.gridH)
        : [
            for (final e in gates)
              if (_cellOf(entranceRoadCell(e, mainHall.gridX, mainHall.gridY))
                  case final c?)
                c,
          ];
    for (final c in seeds) {
      if (roadCells.contains(c) && reachableRoads.add(c)) frontier.add(c);
    }
    for (int i = 0; i < frontier.length; i++) {
      final key = frontier[i];
      final x = key % kGridCols, y = key ~/ kGridCols;
      for (final n in [
        if (x + 1 < kGridCols) _cellKey(x + 1, y),
        if (x - 1 >= 0) _cellKey(x - 1, y),
        if (y + 1 < kGridRows) _cellKey(x, y + 1),
        if (y - 1 >= 0) _cellKey(x, y - 1),
      ]) {
        if (roadCells.contains(n) && reachableRoads.add(n)) frontier.add(n);
      }
    }

    final connected = <String>{mainHall.id};
    for (final b in buildings) {
      final def = placedDefOf(b);
      // A STORED building (Umbaumodus tray, user 2026-09-22) isn't standing
      // anywhere — skipping it here is the one change that pauses its
      // housing/production, the same way an unconnected building's already
      // do, with no separate effect-suppression logic needed.
      if (def == null ||
          !b.isComplete ||
          def.isRoad ||
          def.isMainBuilding ||
          b.isStored) {
        continue;
      }
      // A Build Plot is a free AREA, not a structure (it has no art) — it just
      // extends buildable territory and never needs a road connection.
      if (def.isBuildPlot) {
        connected.add(b.id);
        continue;
      }
      // ── THROUGH THE ENTRANCE (user 2026-11-03) ──
      // "bei jedem Gebäude einen klaren Eingang definieren und dort geht der
      // Weg bis zu der Strasse". A building whose model names an entrance
      // is connected only by a road on the cell in front of it; a road
      // along any other side is just a road going past. Buildings not yet
      // rebuilt with an entrance keep the old any-side rule.
      final entrances = entrancesFor(def.artId, def.gridW, def.gridH);
      final bool touches;
      if (entrances != null) {
        // Any one of them: a building with two doors needs one road.
        touches = entrances.any((e) {
          final c = _cellOf(entranceRoadCell(e, b.gridX, b.gridY));
          return c != null && reachableRoads.contains(c);
        });
      } else {
        touches = _borderCells(
          b.gridX,
          b.gridY,
          def.gridW,
          def.gridH,
        ).any(reachableRoads.contains);
      }
      if (touches) connected.add(b.id);
    }
    return connected;
  }

  static bool functional(PlacedBuilding b, Set<String> connected) =>
      b.isComplete && connected.contains(b.id);

  // Sum of buildSpeedBonus from functional buildings only (e.g. Builder's
  // Guild) — a settlement-wide % on top of the creature-driven construction
  // power. Excludes tech bonuses, which the caller adds via techBuildSpeed.
  static double buildingsBuildSpeedBonusTotal(List<PlacedBuilding> buildings) {
    final connected = connectedBuildingIds(buildings);
    double total = 0;
    for (final b in buildings.where((b) => functional(b, connected))) {
      final def = placedDefOf(b);
      if (def != null) {
        total += def.buildSpeedBonus * buildingYieldFactor(b.level);
      }
    }
    return total;
  }

  // Extra build queue slots granted by functional buildings (e.g. Builder
  // Camp) — added on top of kBaseQueueSlots/tech-granted slots. Two sources,
  // summed: the legacy flat [queueSlotsBonus] scalar (globally level-scaled),
  // and the per-level `queueSlots` effect (user 2026-07-25) authored with
  // explicit per-level steps in authoring. Pass the settlement's [eraOrder] so a
  // per-era queueSlots entry only counts once its era is reached.
  static int buildingsQueueSlotsBonusTotal(
    List<PlacedBuilding> buildings, {
    int eraOrder = 99,
  }) {
    final connected = connectedBuildingIds(buildings);
    int total = 0;
    for (final b in buildings.where((b) => functional(b, connected))) {
      final def = placedDefOf(b);
      if (def == null) continue;
      total += (def.queueSlotsBonus * buildingYieldFactor(b.level)).floor();
      total += def.queueSlotsAt(b.level, eraOrder: eraOrder);
    }
    return total;
  }

  // Extra SIMULTANEOUS construction sites granted by functional buildings, from
  // their per-level `buildSlots` effect (user 2026-07-25) — added on top of
  // kBaseBuildSlots + tech-granted slots. Same shape as the queue-slot total;
  // pass the settlement's [eraOrder] so a per-era entry only counts once reached.
  static int buildingsBuildSlotsBonusTotal(
    List<PlacedBuilding> buildings, {
    int eraOrder = 99,
  }) {
    final connected = connectedBuildingIds(buildings);
    int total = 0;
    for (final b in buildings.where((b) => functional(b, connected))) {
      final def = placedDefOf(b);
      if (def == null) continue;
      total += def.buildSlotsAt(b.level, eraOrder: eraOrder);
    }
    return total;
  }

  // ── Buildable territory ────────────────────────────────────
  /// The cells the settlement may build on: the starting plot plus every
  /// finished Building Plot — MINUS the water.
  ///
  /// ── Why the water is subtracted at the end (user 2026-08-09: "Der Fluss ist
  ///    nicht bebaubar") ──
  /// Doing it here rather than in each caller means there is one place that can
  /// forget. It also gives a Building Plot laid across the river the right
  /// behaviour for free: the plot still claims its square, the river still runs
  /// through it, and the two banks are what you get — which is what claiming
  /// land next to a river ought to buy you, and is nothing anyone had to write.
  ///
  /// The mask is generated: tool/blender/terrain.py draws the map and writes
  /// water_cells.dart from the same classify(), so this is the same coastline
  /// the player can see.
  static Set<int> buildableRegionCells(List<PlacedBuilding> buildings) {
    final cells = <int>{};
    void claim(int x, int y) {
      if (isWaterCell(x, y)) return;
      cells.add(_cellKey(x, y));
    }

    for (int x = kInitialPlotX; x < kInitialPlotX + kInitialPlotSize; x++) {
      for (int y = kInitialPlotY; y < kInitialPlotY + kInitialPlotSize; y++) {
        claim(x, y);
      }
    }
    for (final b in buildings) {
      if (!b.isComplete) continue;
      final def = placedDefOf(b);
      if (def == null || !def.isBuildPlot) continue;
      for (int dx = 0; dx < def.gridW; dx++) {
        for (int dy = 0; dy < def.gridH; dy++) {
          claim(b.gridX + dx, b.gridY + dy);
        }
      }
    }
    return cells;
  }

  /// Whether any cell of the footprint is water. A Building Plot must be asked
  /// this on its own: water is never "buildable", so a plot in the sea used to
  /// pass as "new ground next to yours" (user 2026-12-29).
  static bool touchesWater(int x, int y, int w, int h) {
    for (int dx = 0; dx < w; dx++) {
      for (int dy = 0; dy < h; dy++) {
        if (isWaterCell(x + dx, y + dy)) return true;
      }
    }
    return false;
  }

  /// [region] lets a caller pass an already-built region set. Without it this
  /// rebuilds the whole thing — and it's called from the placement ghost on
  /// every pointer move, so the drag path was rebuilding it per frame.
  static bool isAreaBuildable(
    int x,
    int y,
    int w,
    int h,
    List<PlacedBuilding> buildings, {
    Set<int>? region,
  }) {
    region ??= buildableRegionCells(buildings);
    for (int dx = 0; dx < w; dx++) {
      for (int dy = 0; dy < h; dy++) {
        if (!region.contains(_cellKey(x + dx, y + dy))) return false;
      }
    }
    return true;
  }

  static bool touchesBuildableRegion(
    int x,
    int y,
    int w,
    int h,
    List<PlacedBuilding> buildings, {
    Set<int>? region,
  }) {
    region ??= buildableRegionCells(buildings);
    for (int dx = 0; dx < w; dx++) {
      for (int dy = 0; dy < h; dy++) {
        if (region.contains(_cellKey(x + dx, y + dy))) return true;
      }
    }
    return _borderCells(x, y, w, h).any(region.contains);
  }

  // ── Main tick ─────────────────────────────────────────────
  static GameTickResult tick(
    EnergyModel energy,
    ResourceModel resources,
    List<PlacedBuilding> buildings,
    DateTime now, {
    required Map<String, double> workshopPower,
    // What the buildings make on their own — REAL hours, never energy-gated.
    Map<String, double> basePower = const {},
    int creatureCount = 0,
    double techWood = 0,
    double techStone = 0,
    double techGoods = 0,
    double techAll = 0,
    double techBuildSpeed = 0,
    // Multiplicative scale on top of the additive bonuses above — the
    // new-player jumpstart passes 1/kJumpstartTimeScale (= 5x). Separate
    // because the tech/building bonuses are a SUM and this is a factor;
    // folding it in there would make it scale with them.
    double buildSpeedScale = 1.0,
    // Sites that get NONE of this tick's construction progress, whatever
    // [buildSpeedScale] is — the guided tutorial's Healing Hut step (user
    // 2026-09-06: "Es soll gar kein Timer laufen") is the one caller today.
    // A set rather than touching [buildSpeedScale] itself: that scale also
    // prices every site's skip-with-gold cost, and a frozen rate would have
    // divided by zero there instead of just pausing progress.
    Set<String> frozenBuildingIds = const {},
  }) {
    final hoursDelta =
        now.difference(energy.lastUpdatedAt).inMicroseconds / 3.6e9;
    if (hoursDelta <= 0) {
      return GameTickResult(
        energy: energy,
        resources: resources,
        buildings: buildings,
      );
    }

    // Energy is a POOL again (user 2026-09-20): the window is priced at the
    // rate the pool ACTUALLY had while it ran down — [energyDrain] integrates
    // the falling multiplier, so a night away is not paid at the rate you left
    // with. [stepsToday] only rolls over with the local day; it is a readout.
    final todayKey = dateKeyFor(now.toLocal());
    final stepsToday = energy.stepsDayKey == todayKey ? energy.stepsToday : 0;
    final drained = energyDrain(energy.energyPct, hoursDelta);
    final double effectiveHours = drained.effectiveHours;

    final connected = connectedBuildingIds(buildings);

    // Percentage bonuses still come from functional build-speed buildings —
    // they layer on top of the creature-driven power.
    double woodBonusPct = 0, stoneBonusPct = 0;
    double buildingsBuildSpeedBonus = 0;
    for (final b in buildings.where((b) => functional(b, connected))) {
      final def = placedDefOf(b);
      if (def == null) continue;
      buildingsBuildSpeedBonus += def.buildSpeedBonus;
    }
    woodBonusPct += techWood + techAll;
    stoneBonusPct += techStone + techAll;

    // Units made this tick, before the tech bonus: the monsters' share over
    // the energy-gated hours, the buildings' own over the real ones.
    double made(String id) =>
        (workshopPower[id] ?? 0) * effectiveHours +
        (basePower[id] ?? 0) * hoursDelta;

    final newWood = resources.wood + made('wood') * (1 + woodBonusPct);
    final newStone = resources.stone + made('stone') * (1 + stoneBonusPct);
    final newGold = resources.gold + made('gold');

    // Construction: workshopPower['construction'] is a count of BUILD POINTS
    // (stationed builders + passive effects, 1:1), and points buy a percent off
    // the authored build time — buildSpeedFromPoints is 1/(1 − that cut), so
    // 3600 × it is the build-seconds one real hour is worth. EVERY active site
    // builds at the FULL rate (user 2026-07-24: no split across sites).
    //
    // Zero builders no longer means zero progress (user 2026-07-26): a site
    // with nobody on it advances at 3600 s/h, i.e. finishes in exactly the time
    // its def says. Builders only ever make that shorter.
    final buildPoints = workshopPower[WorkshopRole.kConstruction] ?? 0;
    final buildSecondsGained =
        3600 *
        buildSpeedFromPoints(buildPoints) *
        (1.0 + techBuildSpeed + buildingsBuildSpeedBonus) *
        buildSpeedScale *
        hoursDelta;

    // Construction runs in REAL time (user 2026-09-28: "10h sind nicht wirklich
    // 10h"): energy no longer stretches a build — it only scales what is
    // PRODUCED. A build therefore finishes at prevNow + (fraction of the gain it
    // needed) × the tick's real hours, which also timestamps the "finished" event
    // to when it really happened rather than to screen-open.
    final prevNow = energy.lastUpdatedAt;
    final completedAt = <String, DateTime>{};

    var anyBuildingChanged = false;
    final ticked = buildings.map((b) {
      if (b.isComplete ||
          b.isQueued ||
          b.constructionSecondsRequired <= 0 ||
          frozenBuildingIds.contains(b.id)) {
        return b;
      }
      final newBuilt = (b.constructionSecondsBuilt + buildSecondsGained).clamp(
        0.0,
        b.constructionSecondsRequired,
      );
      final done = newBuilt >= b.constructionSecondsRequired;
      if (done && buildSecondsGained > 0) {
        final remaining =
            b.constructionSecondsRequired - b.constructionSecondsBuilt;
        final frac = (remaining / buildSecondsGained).clamp(0.0, 1.0);
        completedAt[b.id] = prevNow.add(
          Duration(microseconds: (frac * hoursDelta * 3.6e9).round()),
        );
      }
      anyBuildingChanged = true;
      return b.copyWith(constructionSecondsBuilt: newBuilt, isComplete: done);
    }).toList();
    // The SAME list when no site progressed (the normal case). The controller
    // keys its derived caches — road network, buildable region — on the
    // identity of this list, and the map's terrain repaints when the region
    // changes; a fresh-but-equal list every tick threw all of that away every
    // 10 s for nothing.
    final newBuildings = anyBuildingChanged ? ticked : buildings;

    // Refineries buy their input out of THIS tick's yard (raw already banked
    // plus what was just gathered), so a sawmill can eat the wood the camps
    // produced alongside it.
    final goodsTick = _tickGoods(
      resources.goods,
      {for (final g in kGoodsDefs.keys) g: made(g)},
      creatureCount,
      effectiveHours,
      techGoods,
      rawStock: {'wood': newWood, 'stone': newStone, 'gold': newGold},
    );
    final newGoods = goodsTick.goods;

    return GameTickResult(
      energy: energy.copyWith(
        energyPct: drained.endPercent,
        stepsToday: stepsToday,
        stepsDayKey: todayKey,
        lastUpdatedAt: now,
      ),
      resources: resources.copyWith(
        wood: newWood - (goodsTick.rawSpent['wood'] ?? 0),
        stone: newStone - (goodsTick.rawSpent['stone'] ?? 0),
        gold: newGold - (goodsTick.rawSpent['gold'] ?? 0),
        goods: newGoods,
        lastUpdatedAt: now,
      ),
      buildings: newBuildings,
      effectiveHours: effectiveHours,
      realHours: hoursDelta,
      completedAt: completedAt,
    );
  }

  // ── Goods tick ────────────────────────────────────────────
  /// Produces this tick's goods and returns them together with the RAW
  /// resources the refineries burned (wood/stone/gold), which tick() then
  /// deducts.
  ///
  /// A refined good (GoodsDef.refinedFrom, user 2026-07-22) is throttled to
  /// what its inputs actually cover: a sawmill with no wood in the yard makes
  /// no planks, it doesn't mint them from nothing. Materials are processed in
  /// era order so a chain (planks → steel) can spend what the same tick just
  /// refined.
  /// [made] is each good's output THIS tick in units (both streams, before
  /// the tech bonus); [hours] only times what the creatures eat.
  static ({Map<String, double> goods, Map<String, double> rawSpent}) _tickGoods(
    Map<String, double> currentGoods,
    Map<String, double> made,
    int creatureCount,
    double hours,
    double techGoods, {
    Map<String, double> rawStock = const {},
  }) {
    final newGoods = Map<String, double>.from(currentGoods);
    final rawSpent = <String, double>{};
    double rawLeft(String id) => (rawStock[id] ?? 0) - (rawSpent[id] ?? 0);

    final ordered = kGoodsDefs.values.toList()
      ..sort((a, b) {
        final byRegion = a.regionOrder.compareTo(b.regionOrder);
        return byRegion != 0 ? byRegion : a.id.compareTo(b.id);
      });

    for (final gDef in ordered) {
      var produced = (made[gDef.id] ?? 0) * (1 + techGoods);
      if (produced > 0 && gDef.isElement) {
        // Cap by the scarcest input, then charge every input for what was
        // really made.
        for (final input in gDef.refinedFrom.entries) {
          final available = kGoodsDefs.containsKey(input.key)
              ? (newGoods[input.key] ?? 0)
              : rawLeft(input.key);
          produced = math.min(produced, available / input.value);
        }
        produced = math.max(0, produced);
        for (final input in gDef.refinedFrom.entries) {
          final cost = produced * input.value;
          if (kGoodsDefs.containsKey(input.key)) {
            newGoods[input.key] = ((newGoods[input.key] ?? 0) - cost).clamp(
              0.0,
              double.infinity,
            );
          } else {
            rawSpent[input.key] = (rawSpent[input.key] ?? 0) + cost;
          }
        }
      }
      final consumed = creatureCount * gDef.consumptionPerCapitaPerHour * hours;
      newGoods[gDef.id] = ((newGoods[gDef.id] ?? 0) + produced - consumed)
          .clamp(0.0, double.infinity);
    }
    return (goods: newGoods, rawSpent: rawSpent);
  }

  // ── Housing capacity ──────────────────────────────────────
  // How many creatures the settlement can shelter — the sum of every
  // functional housing building's capacity, scaled by the settlement-wide
  // populationBonus of every functional building.
  static int housingCapacity(
    List<PlacedBuilding> buildings, {
    int eraOrder = 1,
  }) {
    final connected = connectedBuildingIds(buildings);
    double cap = 0;
    double bonusTotal = 0;
    for (final b in buildings.where((b) => functional(b, connected))) {
      final def = placedDefOf(b);
      if (def == null) continue;
      // Level scales both a building's own housing and any % bonus it grants.
      final f = buildingYieldFactor(b.level);
      // A per-era `housing` effect OVERRIDES the flat population column — that
      // is how a persistent dwelling shelters more each era.
      // The housing effect carries its own level scaling now; the flat
      // population-column fallback is still scaled by the global curve here.
      final baseCap = def.hasEffect('housing', eraOrder)
          ? def.effectAt('housing', '', eraOrder, level: b.level)
          : def.housingCapacity.toDouble() * f;
      cap += baseCap;
      bonusTotal += def.populationBonus * f;
    }
    return (cap * (1 + bonusTotal)).round();
  }

  // Grouped-by-type breakdown of housing capacity, for the housing overview.
  static List<ProductionSource> housingSources(
    List<PlacedBuilding> buildings, {
    int eraOrder = 1,
  }) {
    final connected = connectedBuildingIds(buildings);
    final functionalBuildings = buildings.where(
      (b) => functional(b, connected),
    );
    double bonusTotal = 0;
    for (final b in functionalBuildings) {
      final def = placedDefOf(b);
      if (def != null) {
        bonusTotal += def.populationBonus * buildingYieldFactor(b.level);
      }
    }

    final totals = <String, double>{};
    final counts = <String, int>{};
    for (final b in functionalBuildings) {
      final def = placedDefOf(b);
      if (def == null) continue;
      final baseCap = def.hasEffect('housing', eraOrder)
          ? def.effectAt('housing', '', eraOrder, level: b.level)
          : def.housingCapacity.toDouble() * buildingYieldFactor(b.level);
      if (baseCap == 0) continue;
      final amount = baseCap * (1 + bonusTotal);
      totals[def.id] = (totals[def.id] ?? 0) + amount;
      counts[def.id] = (counts[def.id] ?? 0) + 1;
    }

    final sources = totals.entries.map((e) {
      final def = kBuildingDefs[e.key]!;
      return ProductionSource(
        imageUrl: def.imageUrl,
        defId: def.id,
        label: def.name,
        count: counts[e.key]!,
        amount: e.value,
      );
    }).toList()..sort((a, b) => b.amount.compareTo(a.amount));
    return sources;
  }

  // ── Steps → energy ────────────────────────────────────────
  /// Credits [steps] to the energy pool AND to TODAY's count — [now] decides which local day
  /// that is, resetting [EnergyModel.stepsToday] to just [steps] if the
  /// stored day has rolled over since the last credit (mirrors
  /// [GameTickResult]'s own rollover in [tick], which handles the case
  /// where a whole day passes with no steps credited at all).
  static EnergyModel addSteps(EnergyModel energy, int steps, DateTime now) {
    final todayKey = dateKeyFor(now.toLocal());
    final carried = energy.stepsDayKey == todayKey ? energy.stepsToday : 0;
    return energy.copyWith(
      // The pool fills by what the steps are worth at ITS level; whatever does
      // not fit under the ceiling is lost (user 2026-09-20: "die weiteren
      // Schritte verfallen"). The day's own count still includes them — it is
      // what you walked, not what it bought.
      energyPct: energyAfterSteps(energy.energyPct, steps),
      stepsToday: carried + steps,
      stepsDayKey: todayKey,
    );
  }

  // ── Hourly display rates ──────────────────────────────────
  // Turns the raw creature-driven workshop power into the per-hour rate shown
  // in the top bar, applying the same tech bonuses tick() does. Energy boosts
  // everything, never stops it — see EnergyModel.multiplier.
  static Map<String, double> hourlyRates(
    EnergyModel energy,
    Map<String, double> workshopPower, {
    Map<String, double> basePower = const {},
    double techWood = 0,
    double techStone = 0,
    double techGoods = 0,
    double techAll = 0,
  }) {
    final woodBonusPct = techWood + techAll;
    final stoneBonusPct = techStone + techAll;

    final active = energy.multiplier;
    // The monsters' share scales with energy, the buildings' own does not —
    // exactly the split tick() applies.
    double rate(String id) =>
        (workshopPower[id] ?? 0) * active + (basePower[id] ?? 0);
    final rates = <String, double>{
      'wood': rate('wood') * (1 + woodBonusPct),
      'stone': rate('stone') * (1 + stoneBonusPct),
      'gold': rate('gold'),
    };
    for (final gDef in kGoodsDefs.values) {
      rates[gDef.id] = rate(gDef.id) * (1 + techGoods);
    }
    // A refinery's INPUT is a real drain on the rate the player reads: a
    // sawmill running at 5 planks/h is quietly eating 10 wood/h, and a top bar
    // that showed the gross wood rate would promise a surplus that never
    // arrives. Assumes the inputs are covered (the yard's stock isn't known
    // here) — the same optimism the gross rate already had.
    for (final gDef in kGoodsDefs.values.where((g) => g.isElement)) {
      final made = rates[gDef.id] ?? 0;
      if (made <= 0) continue;
      gDef.refinedFrom.forEach((input, per) {
        rates[input] = (rates[input] ?? 0) - made * per;
      });
    }
    return rates;
  }
}
