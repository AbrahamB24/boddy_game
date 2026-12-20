import '../../creatures/models/creature_enums.dart' show CreatureStat;
import '../../creatures/models/status_effects.dart' show MainStatusKind;
import 'goods_definitions.dart';

// ── Craftable / tradeable items ─────────────────────────────
// Things your monsters MAKE (Workshop) or you BUY (Trade Center) rather than
// gather: potions, revives, battle buffs, catch lures, expedition kits.
//
// ── Recipes name CONCRETE luxury ingredients (user 2026-07-25) ──
// A recipe's [ingredients] is a map of specific goods → amount (e.g. {wine: 2,
// herbs: 1}). This gives the 16 luxury goods a real purpose — each is the
// ingredient for particular items — instead of collapsing into one fungible
// "supply" currency. [supplyCost] survives only as the legacy/abstract fallback
// for recipes that don't name ingredients (billed against the era's goods).

/// What an item DOES. [magnitude] is the kind-specific number (see each case).
enum ItemKind {
  /// Restore [magnitude] HP to one creature (out of battle or, if battleUsable,
  /// mid-fight).
  heal,

  /// Revive a K.O.'d creature to [magnitude] fraction of its max HP (0.5 = 50%).
  revive,

  /// Battle buff: +[magnitude] fraction to [buffStat] for
  /// [kSelfBuffDuration] of the user's own turns.
  ///
  /// NOT "for the rest of the fight", which is what this said until 2026-07-30 —
  /// buffs have always ticked down like any other, and the engine has one
  /// duration for them (status_effects.dart). The magnitude is honoured since
  /// the same day; before that it was ignored entirely.
  buff,

  /// A capture tool thrown in the Balkenjagd fang screen (see
  /// capture_bar_screen.dart). [magnitude] is the STARTING fraction of the
  /// catch chance before the minigame adds anything — eight tiers now
  /// (user 2026-10-02), one per region/era, in clean 5% steps from 0.05 up
  /// to 0.40 — deliberately kept under 50% even for the best tier (user
  /// 2026-10-01: "auch die besten Bälle geben keine 50% Chance"), since the
  /// minigame's own skill contribution (capped at [kBarSkillMax] percentage
  /// points, the SAME ceiling for every tier) is meant to carry the
  /// majority of the final chance. One is consumed per throw regardless of
  /// outcome (classic catch-item economy) — see CaptureBarScreen.
  catchBoost,

  /// +[magnitude] fraction to an expedition's haul.
  expeditionYield,

  /// Cuts a breeding/hatching timer by [magnitude] fraction.
  breedSpeed,

  /// A sealed PACKAGE of one resource (user 2026-07-30: "ich brauche noch
  /// Ressourcenpakete für die Belohnung … Die Pakete kommen ins Inventar und
  /// können dann eingelöst werden").
  ///
  /// [ItemDef.resourceId] says which resource and [ItemDef.magnitude] how much.
  /// Redeeming it may push the store OVER its ceiling — that is the point of a
  /// package: a campaign reward keeps its full value however small your stores
  /// are, instead of evaporating against a cap you have not built past yet. The
  /// price is that nothing of that resource is produced while it sits above the
  /// line (SettlementController.redeemPack, ResourceModel.withProductionCapped).
  resourcePack,

  /// A remedy for a MAIN status (user 2026-09-15: "für alle Debuffs soll es
  /// ein Gegenmittel geben"). [ItemDef.cureMainStatus] says WHICH status —
  /// null means "any of them" (the universal Full Heal/Full Restore line).
  /// [ItemDef.magnitude] is the CHANCE it actually works (0..1): the "weaker
  /// form" the user asked for is a cheap, unreliable remedy; the "stronger
  /// form" is the same cure at `magnitude = 1.0` (always works), for more
  /// ingredients. Battle-only — a main status is Combatant-only runtime
  /// state, never persisted on the collection creature (see CreaturesController
  /// .useItemOn's own default case).
  cureStatus,

  /// A remedy for every SECONDARY debuff at once (blind/slow/weakened/
  /// exposed/regressed) — one item rather than five, since those are milder
  /// and shorter-lived than a main status. Same weak/strong shape as
  /// [cureStatus]: [ItemDef.magnitude] is the chance it works, and a
  /// successful use clears ALL of them together (they already stack
  /// independently, so there is nothing to target). Battle-only, same
  /// reason as [cureStatus].
  cureDebuffs;

  static ItemKind parse(String? s) => ItemKind.values.firstWhere(
    (k) => k.name == s,
    orElse: () => ItemKind.heal,
  );
}

class ItemDef {
  final String id;
  final String name;
  final String emoji;
  final String description;

  final ItemKind kind;

  /// Kind-specific number: HP (heal), revive fraction, buff fraction, catch
  /// window fraction, expedition-yield fraction, breed-time cut fraction.
  final double magnitude;

  /// The stat a [ItemKind.buff] raises. Ignored for other kinds.
  final CreatureStat? buffStat;

  /// The resource a [ItemKind.resourcePack] contains — a ResourceModel key
  /// ('wood', 'stone', 'gold' or any good id). Ignored for other kinds.
  final String? resourceId;

  /// `kind == cureStatus` only: which main status this cures. Null = any of
  /// them (the universal Full Heal/Full Restore line) — see [ItemKind
  /// .cureStatus]'s own doc.
  final MainStatusKind? cureMainStatus;

  /// Whether this item can be used DURING a battle (Phase 2 combat hook). Heals,
  /// revives and buffs are the natural battle items; lures/kits are not.
  final bool battleUsable;

  /// Concrete goods this recipe consumes: {goodId: amount}. Empty → billed via
  /// the abstract [supplyCost] fallback instead.
  final Map<String, double> ingredients;

  /// Legacy abstract cost, billed against the era's goods richest-first when
  /// [ingredients] is empty. Kept for backward compatibility.
  final double supplyCost;

  /// Crafting-seconds one craft takes before the Workshop's crafting power
  /// divides it (same shape as BuildingDef.constructionSeconds).
  final double craftSeconds;

  /// Trade Center prices in GOLD (Phase 3). buyPrice 0 = not sold; sellPrice
  /// 0 = can't be sold back.
  final int buyPrice;
  final int sellPrice;

  const ItemDef({
    required this.id,
    required this.name,
    required this.emoji,
    required this.description,
    this.kind = ItemKind.heal,
    this.magnitude = 0,
    this.buffStat,
    this.resourceId,
    this.cureMainStatus,
    this.battleUsable = false,
    this.ingredients = const {},
    this.supplyCost = 0,
    required this.craftSeconds,
    this.buyPrice = 0,
    this.sellPrice = 0,
  });

  bool get isHeal => kind == ItemKind.heal;

  /// HP a heal item restores — the compat shim for the existing heal path
  /// (crafting.dart's healFromItem / canUseOn, creatures_controller.useItemOn).
  double get healHp => kind == ItemKind.heal ? magnitude : 0;

  factory ItemDef.fromDefRow(Map<String, dynamic> row) => ItemDef(
    id: row['id'] as String,
    name: row['name'] as String? ?? '',
    emoji: row['emoji'] as String? ?? '🧪',
    description: row['description'] as String? ?? '',
    // Legacy rows only had heal_hp — read it as a heal item so old content maps
    // cleanly onto the new kind/magnitude model.
    kind: row['kind'] != null
        ? ItemKind.parse(row['kind'] as String?)
        : ItemKind.heal,
    magnitude:
        (row['magnitude'] as num?)?.toDouble() ??
        (row['heal_hp'] as num?)?.toDouble() ??
        0,
    resourceId: row['resource_id'] as String?,
    buffStat: row['buff_stat'] == null
        ? null
        : CreatureStat.fromName(row['buff_stat'] as String?),
    // Absent on a pre-2026-09-15 row → not a targeted cure (either not a
    // cure item at all, or the universal "any status" variant).
    cureMainStatus: row['cure_main_status'] == null
        ? null
        : MainStatusKind.values.firstWhere(
            (k) => k.name == row['cure_main_status'],
            orElse: () => MainStatusKind.burn,
          ),
    battleUsable: row['battle_usable'] as bool? ?? false,
    ingredients: {
      for (final e in ((row['ingredients'] as Map?) ?? const {}).entries)
        e.key as String: (e.value as num).toDouble(),
    },
    supplyCost: (row['supply_cost'] as num?)?.toDouble() ?? 0,
    craftSeconds: (row['craft_seconds'] as num?)?.toDouble() ?? 0,
    buyPrice: (row['buy_price'] as num?)?.toInt() ?? 0,
    sellPrice: (row['sell_price'] as num?)?.toInt() ?? 0,
  );

  Map<String, dynamic> toDefRow() => {
    'id': id,
    'name': name,
    'emoji': emoji,
    'description': description,
    'kind': kind.name,
    'magnitude': magnitude,
    'buff_stat': buffStat?.name,
    'resource_id': resourceId,
    'cure_main_status': cureMainStatus?.name,
    'battle_usable': battleUsable,
    'ingredients': ingredients,
    'supply_cost': supplyCost,
    'craft_seconds': craftSeconds,
    'buy_price': buyPrice,
    'sell_price': sellPrice,
  };
}

// Bundled fallback content — the base the DB overrides per id (like
// kFallbackBuildingDefs). Recipes name era-appropriate luxury ingredients:
// era-1 items use fish/meat (the only era-1 luxuries), later ones the later
// goods. craftSeconds are aimed at the Workshop's ~1200 power/h (one crafting-30
// monster) so an item is a steady trickle, not a spam.
/// The pseudo-resource a steps package holds: not a store, but steps credited
/// through SettlementController.addSteps (Energy + running hunts).
const String kStepsResourceId = 'steps';

/// The tutorial's 500-steps gift (granted when the guided hunt's catch ends
/// the "The Hunt" chapter, SettlementController.advanceIntro).
const String kTutorialStepsItemId = 'pack_steps_500';

/// The hand-written items. Kept apart from [kFallbackItemDefs] only because the
/// packages below are COMPUTED and a const map cannot hold them.
const _kHandWrittenItems = <String, ItemDef>{
  // Tutorial gift (user 2026-12-16): 500 steps at once, credited through the
  // SAME path the pedometer uses (SettlementController.addSteps) — the Energy
  // pool fills and every running hunt moves on, as if walked. A package by
  // shape (Open in the bag), so it needs no new item kind; redeemPack routes
  // [kStepsResourceId] to addSteps instead of the stores.
  kTutorialStepsItemId: ItemDef(
    id: kTutorialStepsItemId,
    name: 'Trail Boots',
    emoji: '👣',
    description:
        'Adds 500 steps at once: your Energy fills up and every running hunt '
        'moves on, as if you had walked them. Best opened while hunts are out.',
    kind: ItemKind.resourcePack,
    magnitude: 500,
    resourceId: kStepsResourceId,
    craftSeconds: 0,
  ),
  'minor_potion': ItemDef(
    id: 'minor_potion',
    name: 'Minor Potion',
    emoji: '🧪',
    description: 'Restores 40 HP to one monster, instantly.',
    kind: ItemKind.heal,
    magnitude: 40,
    battleUsable: true,
    ingredients: {'fish': 2},
    craftSeconds: 1200,
    buyPrice: 20,
    sellPrice: 6,
  ),
  'potion': ItemDef(
    id: 'potion',
    name: 'Potion',
    emoji: '⚗️',
    description: 'Restores 100 HP to one monster, instantly.',
    kind: ItemKind.heal,
    magnitude: 100,
    battleUsable: true,
    // Deliberately worse per ingredient than the Minor Potion (100 HP for 6
    // goods = 16.7 HP/good vs the small one's 40/2 = 20): you pay a premium for
    // CONCENTRATION — one item, one action. Otherwise the small one is retired.
    ingredients: {'fish': 4, 'meat': 2},
    craftSeconds: 2400,
    buyPrice: 45,
    sellPrice: 14,
  ),
  'revive_charm': ItemDef(
    id: 'revive_charm',
    name: 'Revive Charm',
    emoji: '💗',
    description:
        'Revives one K.O.'
        'd monster to 50% of its max HP.',
    kind: ItemKind.revive,
    magnitude: 0.5,
    battleUsable: true,
    ingredients: {'meat': 4},
    craftSeconds: 3000,
    buyPrice: 70,
    sellPrice: 20,
  ),
  // ── Capture tools (Balkenjagd, user 2026-10-01, expanded to 8 tiers and
  // reframed as BAIT 2026-10-02) — thrown one at a time in CaptureBarScreen.
  // Each sets the minigame's STARTING catch chance, in clean 5% steps
  // (5%..40% — see ItemKind.catchBoost's own doc for why none reach 50%
  // alone): one new tier per region/era, each named after AND keyed to
  // THAT era's own fresh luxury good (fish·meat·wine·spices·salt·coffee·
  // tea·perfume — see goods_definitions.dart's region ladder) scented onto
  // it, plus a pinch of the era before's — the same "mostly fresh, a
  // little of the last one" shape every other recipe in this file already
  // uses. catch_lure/cage_iron/cage_master predate the 8-tier ladder and
  // keep their id for backward compatibility with existing bags/rewards —
  // their numbers just happen to already land exactly on tiers 1, 5 and 8.
  'catch_lure': ItemDef(
    id: 'catch_lure',
    name: 'Fish Bait',
    emoji: '🐟',
    description: 'Fish-scented lure (Region I). Starting catch chance: 5%.',
    kind: ItemKind.catchBoost,
    magnitude: 0.05,
    // 2 fish / 900 s -> 1 fish / 450 s (balance-systems 2026-12-09,
    // docs/balancing.md §4f): every throw costs one bait, a Fish-Bait round
    // lands ~45 %, so the 5-8 catches/day anchor needs ~11-18 baits a day.
    // At 2 fish and 1.5 h of a crafting-15 bench each that was 22-36 fish
    // (a whole L1 Fish Shop day, nothing left for healing) and 16-27 bench
    // hours — more than a day. Now 11-18 fish and 8-14 bench hours. Not a
    // gold loop: crafted items sell for 0 (itemSellValue).
    ingredients: {'fish': 1},
    craftSeconds: 450,
    buyPrice: 20,
    sellPrice: 6,
  ),
  'bait_meat': ItemDef(
    id: 'bait_meat',
    name: 'Meat Bait',
    emoji: '🥩',
    description: 'Smoked-meat lure (Region II). Starting catch chance: 10%.',
    kind: ItemKind.catchBoost,
    magnitude: 0.10,
    ingredients: {'meat': 2, 'fish': 1},
    craftSeconds: 1400,
    buyPrice: 33,
    sellPrice: 10,
  ),
  'bait_wine': ItemDef(
    id: 'bait_wine',
    name: 'Wine Bait',
    emoji: '🍷',
    description: 'Wine-soaked lure (Region III). Starting catch chance: 15%.',
    kind: ItemKind.catchBoost,
    magnitude: 0.15,
    ingredients: {'wine': 2, 'meat': 1},
    craftSeconds: 2200,
    buyPrice: 54,
    sellPrice: 17,
  ),
  'bait_spices': ItemDef(
    id: 'bait_spices',
    name: 'Spice Bait',
    emoji: '🌶️',
    description: 'Spice-laced lure (Region IV). Starting catch chance: 20%.',
    kind: ItemKind.catchBoost,
    magnitude: 0.20,
    ingredients: {'spices': 2, 'wine': 1},
    craftSeconds: 3400,
    buyPrice: 87,
    sellPrice: 27,
  ),
  'cage_iron': ItemDef(
    id: 'cage_iron',
    name: 'Salt Bait',
    emoji: '🧂',
    description: 'Salt-cured lure (Region V). Starting catch chance: 25%.',
    kind: ItemKind.catchBoost,
    magnitude: 0.25,
    ingredients: {'salt': 2, 'spices': 1},
    craftSeconds: 5400,
    buyPrice: 140,
    sellPrice: 45,
  ),
  'bait_coffee': ItemDef(
    id: 'bait_coffee',
    name: 'Coffee Bait',
    emoji: '☕',
    description: 'Coffee-roasted lure (Region VI). Starting catch chance: 30%.',
    kind: ItemKind.catchBoost,
    magnitude: 0.30,
    ingredients: {'coffee': 2, 'salt': 1},
    craftSeconds: 7500,
    buyPrice: 200,
    sellPrice: 65,
  ),
  'bait_tea': ItemDef(
    id: 'bait_tea',
    name: 'Tea Bait',
    emoji: '🍵',
    description: 'Tea-steeped lure (Region VII). Starting catch chance: 35%.',
    kind: ItemKind.catchBoost,
    magnitude: 0.35,
    ingredients: {'tea': 2, 'coffee': 1},
    craftSeconds: 10400,
    buyPrice: 290,
    sellPrice: 95,
  ),
  'cage_master': ItemDef(
    id: 'cage_master',
    name: 'Perfume Bait',
    emoji: '🌸',
    description:
        'Perfume-scented lure (Region VIII). Starting catch chance: 40% — '
        'the maximum; the rest to 100% has to come from a near-perfect run.',
    kind: ItemKind.catchBoost,
    magnitude: 0.40,
    ingredients: {'perfume': 2, 'tea': 1},
    craftSeconds: 14400,
    buyPrice: 420,
    sellPrice: 150,
  ),
};

// ── Status remedies (user 2026-09-15) ───────────────────────
// "Für alle Debuffs soll es ein Gegenmittel geben. Jeweils in stärkerer und
// schwächerer Form... sehr gut auf das Balancing schauen (Wirkung) und Kosten
// bei der Herstellung, da alle Items herstellbar sein sollten."
//
// The "weaker/stronger form" for a cure isn't a bigger number the way a
// potion's HP is — a status is either cured or it isn't. So the axis that
// actually varies is RELIABILITY: the weak remedy is a coin-flip-ish chance,
// cheap; the strong one always works, for more ingredients. That mirrors
// the potion tier's own trade (worse per-ingredient value buys certainty/
// concentration) instead of inventing a second, unrelated knob.
//
// SEVERITY sets the price, not just the flavour: curing something that
// steals most of a turn (sleep/freeze/petrify) is worth more than curing a
// stat sap (frost/soaked/dazzled) — three ingredient/time/gold tiers below,
// keyed off how punishing status_effects.dart actually makes each one.
enum _CureSeverity { mild, moderate, severe }

const Map<MainStatusKind, _CureSeverity> _kCureSeverity = {
  // Stat-sap only, no lost turns — frost's own skip is a minor side effect.
  MainStatusKind.frost: _CureSeverity.mild,
  MainStatusKind.soaked: _CureSeverity.mild,
  MainStatusKind.dazzled: _CureSeverity.mild,
  MainStatusKind.paralysis: _CureSeverity.mild,
  // A real cost every round it's active (DoT, or a real chance to lose the
  // turn/hit yourself), but not the fight-deciding kind.
  MainStatusKind.burn: _CureSeverity.moderate,
  MainStatusKind.poison: _CureSeverity.moderate,
  MainStatusKind.fear: _CureSeverity.moderate,
  MainStatusKind.confusion: _CureSeverity.moderate,
  // Near-total turn loss — the ones a Pokémon player would panic-cure.
  MainStatusKind.sleep: _CureSeverity.severe,
  MainStatusKind.freeze: _CureSeverity.severe,
  MainStatusKind.petrify: _CureSeverity.severe,
};

class _CureTier {
  final Map<String, double> weakIngredients;
  final double weakCraftSeconds;
  final int weakBuy, weakSell;
  final Map<String, double> strongIngredients;
  final double strongCraftSeconds;
  final int strongBuy, strongSell;
  const _CureTier({
    required this.weakIngredients,
    required this.weakCraftSeconds,
    required this.weakBuy,
    required this.weakSell,
    required this.strongIngredients,
    required this.strongCraftSeconds,
    required this.strongBuy,
    required this.strongSell,
  });
}

const Map<_CureSeverity, _CureTier> _kCureTiers = {
  _CureSeverity.mild: _CureTier(
    weakIngredients: {'fish': 1},
    weakCraftSeconds: 900,
    weakBuy: 14,
    weakSell: 4,
    strongIngredients: {'fish': 2, 'meat': 1},
    strongCraftSeconds: 1600,
    strongBuy: 32,
    strongSell: 10,
  ),
  _CureSeverity.moderate: _CureTier(
    weakIngredients: {'fish': 2},
    weakCraftSeconds: 1200,
    weakBuy: 20,
    weakSell: 6,
    strongIngredients: {'fish': 3, 'meat': 2},
    strongCraftSeconds: 2200,
    strongBuy: 46,
    strongSell: 14,
  ),
  _CureSeverity.severe: _CureTier(
    weakIngredients: {'fish': 2, 'meat': 1},
    weakCraftSeconds: 1500,
    weakBuy: 28,
    weakSell: 9,
    strongIngredients: {'fish': 4, 'meat': 3},
    strongCraftSeconds: 2800,
    strongBuy: 65,
    strongSell: 20,
  ),
};

/// Chance the WEAK remedy of each tier actually works — the strong one is
/// always [kCureChanceStrong] (guaranteed) regardless of severity; only the
/// weak one's odds get worse for a nastier status, on top of it already
/// costing more (see [_kCureTiers]).
const Map<_CureSeverity, double> _kCureChanceWeak = {
  _CureSeverity.mild: 0.70,
  _CureSeverity.moderate: 0.55,
  _CureSeverity.severe: 0.40,
};
const double kCureChanceStrong = 1.0;

const Map<MainStatusKind, String> _kCureEmoji = {
  MainStatusKind.burn: '🩹',
  MainStatusKind.frost: '☀️',
  MainStatusKind.freeze: '🔥',
  MainStatusKind.poison: '💉',
  MainStatusKind.fear: '😨',
  MainStatusKind.sleep: '⏰',
  MainStatusKind.petrify: '🔨',
  MainStatusKind.paralysis: '🔋',
  MainStatusKind.soaked: '💧',
  MainStatusKind.dazzled: '✨',
  MainStatusKind.confusion: '🎯',
};

/// The weak+strong remedy pair for ONE main status.
List<ItemDef> _statusCurePair(MainStatusKind kind) {
  final severity = _kCureSeverity[kind]!;
  final tier = _kCureTiers[severity]!;
  final emoji = _kCureEmoji[kind]!;
  final label = kind.label;
  final id = kind.name;
  return [
    ItemDef(
      id: 'cure_${id}_weak',
      name: '$label Remedy',
      emoji: emoji,
      description:
          '${(_kCureChanceWeak[severity]! * 100).round()}% chance to cure '
          '$label.',
      kind: ItemKind.cureStatus,
      cureMainStatus: kind,
      magnitude: _kCureChanceWeak[severity]!,
      battleUsable: true,
      ingredients: tier.weakIngredients,
      craftSeconds: tier.weakCraftSeconds,
      buyPrice: tier.weakBuy,
      sellPrice: tier.weakSell,
    ),
    ItemDef(
      id: 'cure_${id}_strong',
      name: '$label Elixir',
      emoji: emoji,
      description: 'Always cures $label.',
      kind: ItemKind.cureStatus,
      cureMainStatus: kind,
      magnitude: kCureChanceStrong,
      battleUsable: true,
      ingredients: tier.strongIngredients,
      craftSeconds: tier.strongCraftSeconds,
      buyPrice: tier.strongBuy,
      sellPrice: tier.strongSell,
    ),
  ];
}

/// Every remedy the game knows: one weak+strong pair per main status, the
/// universal Full Heal/Full Restore pair (cures ANY main status —
/// [ItemDef.cureMainStatus] null), and a weak+strong Cleanse pair for the
/// secondary debuffs (blind/slow/weakened/exposed/regressed) together.
Map<String, ItemDef> buildCureItemDefs() {
  final out = <String, ItemDef>{};
  for (final kind in MainStatusKind.values) {
    for (final def in _statusCurePair(kind)) {
      out[def.id] = def;
    }
  }
  // Universal — priced above every single-status pair (it is strictly more
  // useful than any of them, working no matter what's actually wrong), at
  // the severe tier's own ingredients plus a bit more.
  out['cure_any_weak'] = const ItemDef(
    id: 'cure_any_weak',
    name: 'Full Heal',
    emoji: '✨',
    description: '50% chance to cure whatever main status is active.',
    kind: ItemKind.cureStatus,
    magnitude: 0.50,
    battleUsable: true,
    ingredients: {'fish': 3, 'meat': 2},
    craftSeconds: 2000,
    buyPrice: 55,
    sellPrice: 17,
  );
  out['cure_any_strong'] = const ItemDef(
    id: 'cure_any_strong',
    name: 'Full Restore',
    emoji: '🌟',
    description: 'Always cures whatever main status is active.',
    kind: ItemKind.cureStatus,
    magnitude: kCureChanceStrong,
    battleUsable: true,
    ingredients: {'fish': 5, 'meat': 4},
    craftSeconds: 3400,
    buyPrice: 90,
    sellPrice: 28,
  );
  // The debuff Cleanse — cheapest tier of all: five effects, but each one
  // milder and shorter than any main status (kSecondaryDebuffDuration vs.
  // mainStatusDuration), and they never cost a whole turn the way the worst
  // main statuses do.
  out['cleanse_weak'] = const ItemDef(
    id: 'cleanse_weak',
    name: 'Cleansing Herb',
    emoji: '🌱',
    description:
        '60% chance to clear every stacked debuff (blind/slow/weakened/'
        'exposed/regressed) at once.',
    kind: ItemKind.cureDebuffs,
    magnitude: 0.60,
    battleUsable: true,
    ingredients: {'fish': 1},
    craftSeconds: 800,
    buyPrice: 12,
    sellPrice: 4,
  );
  out['cleanse_strong'] = const ItemDef(
    id: 'cleanse_strong',
    name: 'Cleansing Charm',
    emoji: '✨',
    description:
        'Always clears every stacked debuff (blind/slow/weakened/exposed/'
        'regressed) at once.',
    kind: ItemKind.cureDebuffs,
    magnitude: kCureChanceStrong,
    battleUsable: true,
    ingredients: {'fish': 2, 'meat': 1},
    craftSeconds: 1400,
    buyPrice: 26,
    sellPrice: 8,
  );
  return out;
}

// ── Ressourcenpakete (user 2026-07-30) ──────────────────────
// "Mache mir sinnvolle Paketgrössen. Diese können als Rewards bei der Kampagne
// vorkommen. Ich möchte dort immer Pakete geben und nicht direkt Ressourcen."
//
// WHY A PACKAGE AND NOT A HANDFUL OF WOOD. A campaign reward is granted the
// moment a battle is won, whatever your stores look like — so a node worth 800
// wood was worth 300 to a player whose Storehouse tops out at 500, and the
// difference vanished with no message. In a package the value is intact until
// you choose to open it, and opening it is allowed to overfill the store.
//
// THE SIZES are the author's (user 2026-07-30) — see [kPackSizes]. Three
// ladders, because the three kinds of resource are spent at wildly different
// rates: a settlement pays for buildings in thousands of wood by the late eras,
// while a luxury is spent in ones and twos on healing and breeding.
//
// The biggest build package is deliberately far past any early Storehouse (500
// at level 1). That is not an oversight — it is what the overflow rule is FOR.
//
// One package per rung per resource, GENERATED: a later era's goods get theirs
// by existing, and every one is editable in the content tables like any other
// item.

/// What KIND of thing a package holds — which decides its sizes.
///
/// Not a new classification: it reads the one the goods table already has
/// (GoodsKind), plus the two resources the settlement keeps in its own fields.
enum PackClass { build, gold, luxury }

/// The size ladder per class (user 2026-07-30, exact figures).
///
/// Build resources span four orders of magnitude because that is what a
/// settlement's wood bill does between era I and era VIII; luxuries stay small
/// because they are spent in ones and twos on healing and breeding; gold sits
/// between them.
const Map<PackClass, List<int>> kPackSizes = {
  PackClass.build: [10, 100, 500, 1000, 5000, 10000],
  PackClass.gold: [10, 50, 100, 500, 1000],
  PackClass.luxury: [10, 50, 100],
};

/// Which ladder [resourceId] uses.
PackClass packClassOf(String resourceId) {
  if (resourceId == 'gold') return PackClass.gold;
  // Wood and stone are the settlement's OWN fields, not goods — and they are
  // exactly what buildings are paid in, so they head the build ladder.
  if (resourceId == 'wood' || resourceId == 'stone') return PackClass.build;
  final good = kGoodsDefs[resourceId];
  if (good == null) return PackClass.luxury;
  // A raw an era unlocks and the element assembled from it are both building
  // materials; `supply` is the luxury half (fish, meat, honey …).
  return good.isSupply ? PackClass.luxury : PackClass.build;
}

/// The amounts [resourceId] is packaged in, smallest first.
List<int> packSizesFor(String resourceId) =>
    kPackSizes[packClassOf(resourceId)]!;

/// The id a package carries — `pack_wood_500`, `pack_meat_50`.
///
/// The AMOUNT is the identity (it used to be a size name): the ladders differ in
/// length per class, so "the medium one" is not a thing that exists across them,
/// and the number is what an author is choosing anyway.
String packId(String resourceId, int amount) => 'pack_${resourceId}_$amount';

/// Reads a package id back into its two parts, or null when [id] is not one.
///
/// Parsed from the END: the last segment is the amount, everything between
/// `pack_` and it is the resource — so a good whose own id contains an
/// underscore stays readable. Used by the authoring node form to tell a package
/// row from an ordinary item WITHOUT looking the def up: a lookup that misses
/// (a roster that lost them, a authoring deletion) rendered the row as a mystery
/// item instead of a broken package, which is how this went unnoticed once
/// already (user 2026-07-30).
({String resourceId, int amount})? parsePackId(String id) {
  if (!id.startsWith('pack_')) return null;
  final cut = id.lastIndexOf('_');
  if (cut < 'pack_'.length) return null;
  final amount = int.tryParse(id.substring(cut + 1));
  final resourceId = id.substring('pack_'.length, cut);
  if (amount == null || amount <= 0 || resourceId.isEmpty) return null;
  return (resourceId: resourceId, amount: amount);
}

/// Whether [id] names a resource package.
bool isPackId(String id) => parsePackId(id) != null;

/// The glyph a package of [amount] wears — by the FIGURE, not by its rank in its
/// own ladder, so 100 of anything looks like 100 of anything else.
String packEmoji(int amount) => amount >= 10000
    ? '🚂'
    : amount >= 5000
    ? '🚛'
    : amount >= 1000
    ? '🚚'
    : amount >= 500
    ? '🛒'
    : amount >= 100
    ? '📦'
    : '🎒';

/// One package as an item def.
ItemDef packDef(
  String resourceId,
  String resourceName,
  String emoji,
  int amount,
) => ItemDef(
  id: packId(resourceId, amount),
  name: '$resourceName $amount',
  // The RESOURCE's own icon, not a crate (user 2026-11-30); the amount is in
  // the name. [packEmoji] stays for anything that wants the size glyph.
  emoji: emoji,
  description:
      'Opens into $amount $emoji $resourceName. May take your stores over '
      'their ceiling — nothing of it is produced until they are back under.',
  kind: ItemKind.resourcePack,
  magnitude: amount.toDouble(),
  resourceId: resourceId,
  // Not craftable and not for sale: a package is something the path HANDS
  // you. Letting the Workshop print them, or the market buy them, would make
  // the overflow rule a way around storage rather than a reward for a battle.
  craftSeconds: 0,
  buyPrice: 0,
  sellPrice: 0,
);

/// Every package the game knows, keyed by id — each resource on its own ladder.
Map<String, ItemDef> buildPackDefs() {
  final out = <String, ItemDef>{};
  void add(String id, String name, String emoji) {
    for (final amount in packSizesFor(id)) {
      final def = packDef(id, name, emoji, amount);
      out[def.id] = def;
    }
  }

  add('wood', 'Wood', '🪵');
  add('stone', 'Stone', '🪨');
  add('gold', 'Gold', '🪙');
  for (final g in kGoodsDefs.values) {
    add(g.id, g.name, g.emoji);
  }
  return out;
}

/// THE bundled roster: the hand-written items plus one package per rung of each
/// resource's ladder.
///
/// The packages belong HERE, not merely in [kItemDefs] (fixed 2026-07-30, user:
/// "wenn ich auf +package drücke, kommen die Items und nicht die Ressourcen").
/// GameDefsController._merge rebuilds the live map on every load as
/// `clear() + fallback + database rows` — so anything that is only in the live
/// map exists until the game first talks to Supabase and then silently does not.
final Map<String, ItemDef> kFallbackItemDefs = {
  ..._kHandWrittenItems,
  ...buildPackDefs(),
  ...buildCureItemDefs(),
};

/// Live, mutable roster (keyed by id) — same in-place pattern as kBuildingDefs,
/// so a authoring/DB source can override it (Phase 1b) without re-pointing callers.
final Map<String, ItemDef> kItemDefs = Map.of(kFallbackItemDefs);
