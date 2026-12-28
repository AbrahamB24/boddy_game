// Starter goals (user 2026-12-06): "wenn ich ein neues Spiel starte, gehen mir
// unglaublich schnell die Ressourcen aus … Aufgaben, welche Ressourcen oder
// andere Belohnungen geben. Dadurch muss nicht alles geskripted sein."
//
// The guided tutorial spends the 750 wood / 300 stone it hands out (see
// SettlementService.starterResourceRow) and then leaves a new player with ~680 wood /
// ~260 stone (measured live 2026-12-16) and a production that is slow on purpose. These ONE-TIME goals are the
// refill: each is something the player does anyway while growing the settlement,
// each pays the wood/stone the NEXT step of that growth costs, and none of them is
// a script — they sit in the goals dialog next to the daily ones and can be done in
// any order, at any time.
//
// Pure model. Progress is READ from the state the game already keeps (buildings
// standing, battles won, monsters owned), so there are no new hooks to forget and
// an old account sees what it has already done. Only "claimed" is stored — in the
// daily-tasks blob, see DailyTasksState.goalsClaimed.

/// What the goals measure, gathered by SettlementController.starterProgress.
class StarterProgress {
  /// Complete, standing buildings by type id (roads, plots and the castle are
  /// not counted — they are not something the player "builds up").
  final Map<String, int> builtByType;

  /// Highest level reached by any of those buildings.
  final int maxBuildingLevel;
  final int battlesCleared;
  final int monsters;

  /// Levels of those buildings, one entry per building (for the level ladder).
  final List<int> buildingLevels;

  /// Highest level of each building TYPE ('small_wood_camp': 2 …), for the
  /// "upgrade the woodcutter" goals of the opening.
  final Map<String, int> maxLevelByType;

  /// Road tiles laid (finished, not waiting in the Umbaumodus tray).
  final int roads;

  /// Monsters posted to work in any building right now (the Hospital counts).
  final int workersPosted;

  /// Of those, the ones NOT in the Hospital — the tutorial already posts one
  /// there, so a goal about the first worker in a camp must not start done.
  final int campWorkers;

  const StarterProgress({
    this.builtByType = const {},
    this.maxBuildingLevel = 1,
    this.battlesCleared = 0,
    this.monsters = 0,
    this.buildingLevels = const [],
    this.maxLevelByType = const {},
    this.roads = 0,
    this.workersPosted = 0,
    this.campWorkers = 0,
  });

  /// Highest level of building type [typeId], 0 when none stands.
  int levelOf(String typeId) => maxLevelByType[typeId] ?? 0;

  int get buildingsBuilt => builtByType.values.fold(0, (a, b) => a + b);
  int built(String typeId) => builtByType[typeId] ?? 0;

  /// How many buildings stand at [level] or higher.
  int atLeastLevel(int level) => buildingLevels.where((l) => l >= level).length;
}

class StarterGoal {
  final String id;
  final String title;

  /// The goal's own measure: progress is clamped to [target] by [progressOf].
  final int target;
  final int Function(StarterProgress p) measure;

  /// Raw resources granted on claim (wood / stone / gold).
  final Map<String, double> reward;

  /// Bag items granted on claim (item id → count).
  final Map<String, int> items;

  const StarterGoal({
    required this.id,
    required this.title,
    required this.target,
    required this.measure,
    this.reward = const {},
    this.items = const {},
  });

  int progressOf(StarterProgress p) => measure(p).clamp(0, target);
  bool doneFor(StarterProgress p) => measure(p) >= target;
}

/// How many unclaimed goals the dialog shows at once. The rest stay hidden so
/// the list reads as "what to do next", not as a wall of homework.
const int kStarterGoalsShown = 4;

/// The chain, easiest first. Sized against what a new player spends next: one
/// level-1 building costs ~70-145 wood and ~50-95 stone, level 2 half as much
/// again, so each reward is roughly one to three of the buildings the goal asks
/// for — enough to keep going, never enough to skip the production loop.
final List<StarterGoal> kStarterGoals = [
  // ── THE OPENING (user 2026-12-24: "zum Start zu wenig Ressourcen … fast
  // alles, was ich mache, soll eine Aufgabe sein. Baue einen Holzfäller, baue
  // ihn auf Level 2 …"). Small, quick goals that follow what a new player does
  // next, paid in the STONE the next step costs: after the tutorial ~258 stone
  // buy two camps and nothing more. Docs/balancing.md, "Starter-Ziele, dichter
  // Anfang".
  StarterGoal(
    id: 'build_wood_camp',
    title: "Build a Woodcutter's Camp",
    target: 1,
    measure: (p) => p.built('small_wood_camp'),
    reward: {'wood': 60, 'stone': 80},
    items: {'catch_lure': 2},
  ),
  StarterGoal(
    id: 'build_stone_camp',
    title: "Build a Stonemason's Camp",
    target: 1,
    measure: (p) => p.built('small_quarry'),
    reward: {'wood': 60, 'stone': 80},
    items: {'pack_steps_500': 1},
  ),
  StarterGoal(
    id: 'build_fish_shop',
    title: 'Build a Fish Shop',
    target: 1,
    measure: (p) => p.built('fish_shop'),
    reward: {'wood': 60, 'stone': 80},
    items: {'pack_fish_10': 1},
  ),
  StarterGoal(
    id: 'roads_10',
    title: 'Lay 10 road tiles',
    target: 10,
    measure: (p) => p.roads,
    reward: {'wood': 30, 'stone': 40},
  ),
  StarterGoal(
    id: 'first_worker',
    title: 'Put a monster to work in a camp or shop',
    target: 1,
    measure: (p) => p.campWorkers,
    reward: {'wood': 40, 'stone': 50, 'gold': 5},
    items: {'catch_lure': 2},
  ),
  StarterGoal(
    id: 'wood_camp_l2',
    title: "Upgrade the Woodcutter's Camp to level 2",
    target: 2,
    measure: (p) => p.levelOf('small_wood_camp'),
    reward: {'wood': 120, 'stone': 120},
    items: {'pack_steps_500': 1},
  ),
  StarterGoal(
    id: 'stone_camp_l2',
    title: "Upgrade the Stonemason's Camp to level 2",
    target: 2,
    measure: (p) => p.levelOf('small_quarry'),
    reward: {'wood': 120, 'stone': 120},
    items: {'catch_lure': 2},
  ),
  StarterGoal(
    id: 'fish_shop_l2',
    title: 'Upgrade the Fish Shop to level 2',
    target: 2,
    measure: (p) => p.levelOf('fish_shop'),
    reward: {'wood': 100, 'stone': 100},
    items: {'pack_fish_10': 1},
  ),
  StarterGoal(
    id: 'hospital_l2',
    title: 'Upgrade the Hospital to level 2',
    target: 2,
    measure: (p) => p.levelOf('healing_hut'),
    reward: {'wood': 80, 'stone': 80},
    items: {'minor_potion': 2},
  ),
  // ── The first long steps ────────────────────────────────────────────────
  StarterGoal(
    id: 'build_builder_camp',
    title: 'Build the Builders Hall',
    target: 1,
    measure: (p) => p.built('builder_camp'),
    reward: {'wood': 250, 'stone': 150},
    items: {'pack_steps_500': 1},
  ),
  StarterGoal(
    id: 'win_3',
    title: 'Win 3 battles',
    target: 3,
    measure: (p) => p.battlesCleared,
    reward: {'wood': 200, 'stone': 120},
    items: {'potion': 1, 'catch_lure': 2},
  ),
  StarterGoal(
    id: 'build_scout_post',
    title: 'Build a Scout Post',
    target: 1,
    measure: (p) => p.built('scout_post'),
    reward: {'wood': 300, 'stone': 180},
    items: {'pack_steps_500': 2},
  ),
  StarterGoal(
    id: 'houses_2',
    title: 'Build 2 Small Houses',
    target: 2,
    measure: (p) => p.built('small_house'),
    reward: {'wood': 100, 'stone': 80},
    items: {'catch_lure': 2},
  ),
  StarterGoal(
    id: 'monsters_3',
    title: 'Own 3 monsters',
    target: 3,
    measure: (p) => p.monsters,
    reward: {'gold': 30},
    items: {'catch_lure': 2},
  ),
  StarterGoal(
    id: 'upgrade_2',
    title: 'Upgrade a building to level 2',
    target: 2,
    measure: (p) => p.maxBuildingLevel,
    reward: {'wood': 350, 'stone': 220},
  ),
  StarterGoal(
    id: 'workers_3',
    title: 'Post 3 monsters to work',
    target: 3,
    measure: (p) => p.workersPosted,
    reward: {'wood': 80, 'stone': 80},
    items: {'catch_lure': 2},
  ),
  StarterGoal(
    id: 'wood_camp_l3',
    title: "Upgrade the Woodcutter's Camp to level 3",
    target: 3,
    measure: (p) => p.levelOf('small_wood_camp'),
    reward: {'wood': 200, 'stone': 200},
    items: {'pack_steps_500': 1, 'pack_fish_10': 1},
  ),
  StarterGoal(
    id: 'stone_camp_l3',
    title: "Upgrade the Stonemason's Camp to level 3",
    target: 3,
    measure: (p) => p.levelOf('small_quarry'),
    reward: {'wood': 200, 'stone': 200},
  ),
  StarterGoal(
    id: 'buildings_5',
    title: 'Have 5 buildings standing',
    target: 5,
    measure: (p) => p.buildingsBuilt,
    reward: {'wood': 80, 'stone': 100},
  ),
  StarterGoal(
    id: 'buildings_8',
    title: 'Have 8 buildings standing',
    target: 8,
    measure: (p) => p.buildingsBuilt,
    reward: {'wood': 400, 'stone': 250},
  ),
  StarterGoal(
    id: 'win_8',
    title: 'Win 8 battles',
    target: 8,
    measure: (p) => p.battlesCleared,
    reward: {'wood': 400, 'stone': 250, 'gold': 25},
    items: {'potion': 2},
  ),
  StarterGoal(
    id: 'build_hatchery',
    title: 'Build a Hatchery',
    target: 1,
    measure: (p) => p.built('hatchery'),
    reward: {'wood': 350, 'stone': 220, 'gold': 30},
  ),
  StarterGoal(
    id: 'monsters_6',
    title: 'Own 6 monsters',
    target: 6,
    measure: (p) => p.monsters,
    reward: {'gold': 50},
    items: {'catch_lure': 2},
  ),
  StarterGoal(
    id: 'upgrade_3',
    title: 'Upgrade a building to level 3',
    target: 3,
    measure: (p) => p.maxBuildingLevel,
    reward: {'wood': 700, 'stone': 450},
  ),
  StarterGoal(
    id: 'win_15',
    title: 'Win 15 battles',
    target: 15,
    measure: (p) => p.battlesCleared,
    reward: {'wood': 600, 'stone': 400, 'gold': 60},
    items: {'revive_charm': 1},
  ),
  // ── The level ladder (2026-12-16, docs/balancing.md §13): era I goes to
  // building level 10, and "viele Gebäude auf Stufe 5" needs ~15 000 wood more
  // than the eleven goals above pay. These pay most of a broad level-5 town;
  // levels 6–10 stay the long tail the player earns with production.
  StarterGoal(
    id: 'upgrade_4',
    title: 'Upgrade a building to level 4',
    target: 4,
    measure: (p) => p.maxBuildingLevel,
    reward: {'wood': 900, 'stone': 600},
  ),
  StarterGoal(
    id: 'level3_x4',
    title: 'Have 4 buildings on level 3',
    target: 4,
    measure: (p) => p.atLeastLevel(3),
    reward: {'wood': 800, 'stone': 500},
  ),
  StarterGoal(
    id: 'upgrade_5',
    title: 'Upgrade a building to level 5',
    target: 5,
    measure: (p) => p.maxBuildingLevel,
    reward: {'wood': 1200, 'stone': 800, 'gold': 40},
  ),
  StarterGoal(
    id: 'level4_x6',
    title: 'Have 6 buildings on level 4',
    target: 6,
    measure: (p) => p.atLeastLevel(4),
    reward: {'wood': 1500, 'stone': 1000},
  ),
  StarterGoal(
    id: 'level5_x4',
    title: 'Have 4 buildings on level 5',
    target: 4,
    measure: (p) => p.atLeastLevel(5),
    reward: {'wood': 2000, 'stone': 1300, 'gold': 50},
  ),
  StarterGoal(
    id: 'upgrade_7',
    title: 'Upgrade a building to level 7',
    target: 7,
    measure: (p) => p.maxBuildingLevel,
    reward: {'wood': 2500, 'stone': 1600},
  ),
  StarterGoal(
    id: 'level5_x8',
    title: 'Have 8 buildings on level 5',
    target: 8,
    measure: (p) => p.atLeastLevel(5),
    reward: {'wood': 3000, 'stone': 2000, 'gold': 80},
  ),
];

/// The goals the dialog lists: every finished, unclaimed one first (user
/// 2026-12-26: "abgeschlossene immer zu oberst"), then the open ones in chain
/// order until [kStarterGoalsShown] rows are filled.
List<StarterGoal> visibleStarterGoals(
  Set<String> claimed, [
  StarterProgress progress = const StarterProgress(),
]) {
  final done = <StarterGoal>[];
  final open = <StarterGoal>[];
  for (final g in kStarterGoals) {
    if (claimed.contains(g.id)) continue;
    (g.doneFor(progress) ? done : open).add(g);
  }
  final free = kStarterGoalsShown - done.length;
  return [...done, if (free > 0) ...open.take(free)];
}

/// Goals that are done and waiting to be claimed — drives the badge on the
/// goals button. Counts every one, not only the visible four.
int claimableStarterGoals(StarterProgress p, Set<String> claimed) =>
    kStarterGoals.where((g) => !claimed.contains(g.id) && g.doneFor(p)).length;
