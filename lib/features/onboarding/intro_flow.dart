// The guided tutorial for brand-new players (rebuilt 2026-08-20, user design).
//
// WHY THIS EXISTS: a fresh account starts with zero creatures, and creatures
// ARE the workforce — workshopPower() sums the stats of creatures assigned to
// workshops, so with none the wood rate and the build rate are both exactly 0.
// Every screen reads as broken and nothing tells the player why.
//
// ── The script ────────────────────────────────────────────────
// This is a fully guided script: at every step exactly ONE control is lit
// (see intro_spotlight.dart), everything else is dimmed and dead, and the
// game bends its rules so no step can dead-end:
//
//   1. pickStarter      — choose the starter monster
//   2. firstNode        — win the first overworld node; cannot be lost
//                         (enemies fight at kJumpstartEnemyStatMult)
//   3. buildHealingHut  — build the Healing Hut
//   4. assignHealer     — station a monster at the Healing Hut
//   5. healStarter      — heal the starter: costs goods, but is INSTANT
//                         while the tutorial runs
//   6. firstCapture     — hunt: the wild cannot be K.O.'d and a missed QTE
//                         tap just restarts the ring — the catch always lands
//   7. secondNode       — win the second overworld node; cannot be lost,
//                         same mechanism as firstNode
//   8. buildScoutPost   — build the Scout Post (node 2 just unlocked it)
//   9. buildScoutRoad   — link it to the Castle. Done: without this pair there
//                         is no expedition slot after the tutorial
//                         (user 2026-12-29).
//
// Ends here on purpose (user 2026-08-20): later concepts (resource buildings,
// research, etc.) get their own steps once designed, rather than dragging
// forward the old script's stale ones (they referenced systems — a tech-trial
// map, a Castle worker slot — that no longer exist).
//
// ── The jumpstart and why it can't touch the base values ──────
// docs/balancing.md anchors Era I at 5–7 days and 5–8 catches/day. Those are
// RATES. The tutorial shifts the curve by a constant (its whole runtime is
// minutes) and the anchors don't notice. Permanently lowering e.g.
// kCaptureBaseSeconds would TILT the curve and break both anchors. So
// everything here is a *temporary multiplier applied on top of* the balanced
// values, never a replacement for them — which is also why these constants
// live here and not in gather_math/capture_math.

/// Master switch (user request 2026-07-17). ON since 2026-09-21: the chain,
/// its jumpstart and its milestone hooks have been complete for a while, and
/// the last two things holding the switch down are now done too — the guide
/// card and the spotlight wear the cream kit like the rest of the app, and a
/// brand-new account actually gets a starting step written
/// (SettlementService._createProfileRow; without it the tutorial was
/// unreachable no matter what this said).
///
/// While false, SettlementController.load() reads the persisted step as
/// [IntroStep.done] IN MEMORY ONLY — nothing is written back, so this can go
/// back to false at any time and every account resumes exactly where its
/// `profiles.intro_step` says. Turning it on cannot drag a veteran in: a
/// NULL column reads as done (see SettlementService.loadIntroStep), and
/// load()'s own self-heal ends the chain for anyone who has already beaten a
/// region boss. the authoring "restart intro" remains the manual override.
const bool kIntroEnabled = true;

/// Steps of the tutorial, in order. Persisted as [stored] on
/// `profiles.intro_step` — NOT as the enum index, so a step added later never
/// renumbers what accounts already hold ([done] stays 9). Anything unknown
/// reads as [done] so an older or newer client can never trap a player in a
/// step it doesn't know.
enum IntroStep {
  welcome(0),
  pickStarter(1),
  firstNode(2),
  buildHealingHut(3),
  buildRoad(4),
  assignHealer(5),
  healStarter(6),
  firstCapture(7),
  secondNode(8),
  buildScoutPost(10),
  buildScoutRoad(11),
  done(9);

  const IntroStep(this.stored);

  /// The number written to the database. Never change one; a new step takes
  /// the next free number.
  final int stored;

  static IntroStep fromStored(int value) => IntroStep.values.firstWhere(
    (s) => s.stored == value,
    orElse: () => IntroStep.done,
  );

  /// True while the tutorial is still running — this is also exactly the
  /// window in which the jumpstart (acceleration + bent rules) applies.
  bool get isActive => this != IntroStep.done;

  /// The step reached after finishing this one.
  IntroStep get next =>
      this == IntroStep.done ? done : IntroStep.values[index + 1];
}

/// The tutorial told as six CHAPTERS (redesign 2026-12-11). Nine loose steps
/// read as a to-do list; five chapters, each with a goal and a finish line,
/// read as a story the player can see the end of. The persisted unit stays the
/// step (no migration) — a chapter is purely a grouping of steps.
enum IntroChapter {
  yourMonster('Your Monster', 'Choose who fights at your side.'),
  firstBattle('First Battle', 'Win your first fight on the map.'),
  hospital('The Hospital', 'Build it, link it, staff it, use it.'),
  theHunt('The Hunt', 'Catch a second monster.'),
  pushOn('Push On', 'Take the next battle with your new team.'),
  scoutPost('Scout Post', 'Open the way to expeditions.');

  final String title;
  final String goal;
  const IntroChapter(this.title, this.goal);

  /// 1-based number shown to the player ("Chapter 2 of 5").
  int get number => index + 1;

  static int get count => IntroChapter.values.length;

  /// The chapter [step] belongs to; null for [IntroStep.done].
  static IntroChapter? of(IntroStep step) => switch (step) {
    IntroStep.welcome || IntroStep.pickStarter => yourMonster,
    IntroStep.firstNode => firstBattle,
    IntroStep.buildHealingHut ||
    IntroStep.buildRoad ||
    IntroStep.assignHealer ||
    IntroStep.healStarter => hospital,
    IntroStep.firstCapture => theHunt,
    IntroStep.secondNode => pushOn,
    IntroStep.buildScoutPost || IntroStep.buildScoutRoad => scoutPost,
    IntroStep.done => null,
  };

  /// The steps that make up this chapter, in order.
  List<IntroStep> get steps => [
    for (final s in IntroStep.values)
      if (IntroChapter.of(s) == this) s,
  ];

  /// Skipping the guided start is only offered from chapter 2 on: the first
  /// chapter hands out the starter and is too short to be worth skipping, and
  /// without a monster nothing else in the game works.
  bool get allowsSkip => index >= 1;
}

/// How far through its chapter [step] is, 0..1 (the step itself counts as
/// not yet done). 0 for [IntroStep.done].
double introChapterProgress(IntroStep step) {
  final chapter = IntroChapter.of(step);
  if (chapter == null) return 0;
  final steps = chapter.steps;
  return steps.indexOf(step) / steps.length;
}

/// Where a step's call-to-action sends the player. The card itself owns no
/// navigation — the settlement screen maps these onto its existing routes
/// (and, for [healingHut]/[mainHall], opens the building's dialog directly:
/// the tutorial routes the player rather than hoping they find the building).
enum IntroDestination { collection, map, trips, build, healingHut }

/// One step's player-facing content.
class IntroCard {
  final String title;
  final String body;

  /// Null for steps the player completes right where they already are.
  final String? ctaLabel;
  final IntroDestination? destination;

  /// Opening story pages shown BEFORE [body], one per tap ("Next"). Only the
  /// welcome card uses them: a short story beat, then straight into play.
  final List<String> story;

  const IntroCard({
    required this.title,
    required this.body,
    this.ctaLabel,
    this.destination,
    this.story = const [],
  });
}

/// Player-facing copy for [step] (null once the chain is [IntroStep.done]).
/// Written to teach the *why* along with the *what* — a new player has no way
/// to know that monsters are the workforce or that HP never regenerates.
IntroCard? introCardFor(IntroStep step) => switch (step) {
  IntroStep.welcome => const IntroCard(
    title: 'Welcome to Kingdom of the Wild',
    story: [
      "Hello, traveller! I'm Wick. This village has no walls, no workers "
          'and no protector yet.',
      'Monsters are the answer: they build, gather and fight for you. '
          "Let's find yours.",
    ],
    body:
        'Six short chapters: pick a monster, win a fight, build a '
        'hospital, catch a second monster, push on and send out scouts.',
    ctaLabel: 'Let\'s go',
    destination: IntroDestination.collection,
  ),
  IntroStep.pickStarter => const IntroCard(
    title: 'Choose your first monster',
    body:
        'Each starter has its own element, and elements decide who wins a '
        'fight. Look them over and take the one that suits you.',
    // No CTA of its own any more (user 2026-09-30: "Direkt den Button
    // anzeigen und den Text mit 'tap monsters to choose'") — the quick
    // menu's own Monsters tile is the lit target from the moment this step
    // begins, same hand-off firstNode gives the Map tile, rather than
    // needing an extra tap on this card first (see
    // SettlementScreen._soloQuickPadAnchor).
    destination: IntroDestination.collection,
  ),
  IntroStep.firstNode => const IntroCard(
    title: 'Your first battle',
    // Truncated after the first sentence (user 2026-09-02: "Ab 'a path of
    // .....' alles löschen") — the map itself (and its own one-time intro
    // overlay, see OverworldScreen._mapIntroOverlay) explains the path of
    // battles; this card only needs to say monsters fight too.
    body:
        'Battles earn XP and rewards, and they cost HP. This first one '
        'comes with hints along the way.',
    // No CTA of its own (user 2026-09-02: "kein Button open the map,
    // sondern ich will, dass der User nun den Mapbutton sieht und diesen
    // drücken muss") — the quick menu's own Map tile is the lit target
    // instead (see SettlementScreen._soloQuickPadAnchor).
    destination: IntroDestination.map,
  ),
  IntroStep.buildHealingHut => const IntroCard(
    // Renamed from "Patch it up" (user 2026-09-30) — names the exact
    // building the step is actually about, the same way every other step's
    // title does.
    // A distinct title from healStarter's (both used to read "Heal your
    // monster", so two different steps looked like the same one repeating —
    // pro pass 2026-11-25).
    title: 'Build a Hospital',
    // Trimmed to the one fact this step needs (user 2026-09-30: "hier nur
    // kurz erklären, dass du verletzte Monster im Healing Hut behandeln
    // kannst und du dieses nun bauen sollst") — the Gold-speeds-construction
    // line this used to carry is gone; the site's own "Finish now" button
    // (building_detail_dialog's gold-rush action) still works, just
    // undocumented here now, by the same request.
    body:
        'HP never comes back by itself, not after a fight and not '
        'overnight. The Hospital is where monsters are healed.',
    // No CTA of its own (user 2026-09-06, same reasoning as firstNode) —
    // the bottom build carousel itself is the lit target now (2026-09-18:
    // it replaced the quick menu's old Build tile), and it appears the
    // moment SettlementScreen._buildUnlocked flips true, already showing
    // its OWN row spotlight for this exact building.
    destination: IntroDestination.build,
  ),
  IntroStep.buildRoad => const IntroCard(
    title: 'Connect it with a road',
    // Shortened to just the rule itself (user 2026-09-30: "Nur schreiben,
    // dass Gebäude über Strassen mit dem Castle verbunden sein müssen,
    // damit diese funktionieren") — where exactly to place the road is no
    // longer this card's job now that the spot itself is fixed for the
    // player (see SettlementScreen's own placement lock for this step).
    body:
        'A building only works when a road links it to your Castle. Lay '
        'one from the Hospital to the Castle.',
    // No CTA of its own (user 2026-09-06, same reasoning as buildHealingHut)
    // — the build carousel's own category-row spotlight is the lit target
    // now (2026-09-18), pointing at the Roads category specifically.
    destination: IntroDestination.build,
  ),
  IntroStep.assignHealer => const IntroCard(
    title: 'Station a monster there',
    // Leads with the general rule, not just this one hut (user 2026-09-30:
    // "schreiben, dass Gebäude meistens nur dann arbeiten, wenn Monster
    // darin arbeiten und sonst nicht funktionieren").
    body:
        'A building without a worker stands idle. Open the Hospital and '
        'post a monster to its medicine role.',
    // No CTA of its own (user 2026-09-06, same reasoning as buildHealingHut):
    // the Healing Hut ON THE MAP is the lit target instead — see
    // SettlementScreen._soloQuickPadAnchor.
    destination: IntroDestination.healingHut,
  ),
  IntroStep.healStarter => const IntroCard(
    title: 'Heal your monster',
    // Now names the resource cost as its own fact, not just folded into
    // "treatment costs goods" (user 2026-09-30: "erklären, dass Healing
    // immer Ressourcen verbraucht"). "Heal", not "Treat" (user 2026-09-30,
    // same request as the button it describes). No longer promises an
    // INSTANT finish (user 2026-10-01: "soll es zunächst geheilt werden wie
    // normal, d.h es braucht zeit. Aber ich muss es wieder mit gold
    // beschleunigen") — treatment now takes its real time even here, same as
    // the Healing Hut's own construction did, with the same gold pill to
    // skip the wait.
    // Trimmed from a three-line wall (pro pass 2026-11-25): the screen the CTA
    // opens explains the cost on the tile itself, and a K.O. surcharge is
    // not something to teach before anybody has been K.O.'d.
    body:
        'Healing uses resources and takes time. Gold skips the wait, '
        'exactly as it did while building.',
    ctaLabel: 'Heal it now',
    destination: IntroDestination.healingHut,
  ),
  IntroStep.firstCapture => const IntroCard(
    title: 'Catch a second monster',
    // User's own line (2026-09-30): "Now its time to grow your Population.
    // Go out and catch your second Monster." Truncated there (user
    // 2026-10-01: "nur bis 'go out and catch your second monster'. Den
    // Rest löschen") — the mechanical how-a-hunt-works explanation that
    // used to follow is gone.
    body:
        'One monster cannot do everything. Open Trips and send out a hunt '
        'to catch a wild one.',
    // No CTA of its own any more (user 2026-09-30: "Hier bereits den Trips
    // Button sichtbar machen und nur dieser darf anwählbar sein") — the
    // bottom quick pad's own Expedition button is the lit target instead,
    // same hand-off firstNode gives the Map tile (see
    // SettlementScreen._soloQuickPadAnchor).
    destination: IntroDestination.trips,
  ),
  IntroStep.secondNode => const IntroCard(
    title: 'Push on',
    body:
        'With two monsters, one rests while the other fights, and you '
        'choose who goes in. Battle 2 is the last one with hints.',
    ctaLabel: 'Open the map',
    destination: IntroDestination.map,
  ),
  IntroStep.buildScoutPost => const IntroCard(
    title: 'Build a Scout Post',
    body:
        'Expeditions need a Scout Post. Your monsters set out from there to '
        'hunt and to gather.',
    destination: IntroDestination.build,
  ),
  IntroStep.buildScoutRoad => const IntroCard(
    title: 'Connect the Scout Post',
    body:
        'Lay a road from the Scout Post to the Castle. Without it no '
        'expedition can leave.',
    destination: IntroDestination.build,
  ),
  IntroStep.done => null,
};

/// What each build step waits for — used by the settlement's completion hooks
/// (advance on FINISHED, not on placed) and by the build menu to know which row
/// to spotlight.
const Map<IntroStep, String> kIntroBuildSteps = {
  IntroStep.buildHealingHut: 'healing_hut',
  IntroStep.buildRoad: 'road',
  IntroStep.buildScoutPost: 'scout_post',
  IntroStep.buildScoutRoad: 'road',
};

/// The building type a build step wants, or null when [step] isn't one.
String? introBuildTarget(IntroStep step) => kIntroBuildSteps[step];

/// What finishing chapter 4 ("The Hunt", the first catch) puts in the bag
/// (user 2026-12-16): Trail Boots = 500 steps, opened from the bag through
/// the pedometer's own path. Meant for the first REAL hunts after the
/// tutorial (Scout Post, battle 2), so it is a flying start, not a jumpstart
/// multiplier — a one-off ~1–2 finds, inside the width of the §1 anchors.
/// Plus 5 Fish Baits (user 2026-12-26: "zum Start zu wenig Köder"): the
/// tutorial throw used a practice bait, so a new bag held none for the first
/// real hunts.
const Map<String, int> kIntroHuntRewardItems = {
  'pack_steps_500': 1,
  'catch_lure': 5,
};

// ── Jumpstart ────────────────────────────────────────────────
// Active for exactly as long as the tutorial is (IntroStep.isActive), so a
// player who quits after ten minutes keeps the whole boost — the window is
// progress-based, never wall-clock.

/// Multiplier on every waiting time while the tutorial runs: expedition
/// trips, crafting and construction. 0.02 collapses waits to seconds — the
/// tutorial is meant to be finished in one sitting (user requirement
/// 2026-07-17: "alles beschleunigt, damit ich es sofort beenden kann").
/// Healing is handled separately (instant-but-costed, see
/// CreaturesController.healAll).
const double kJumpstartTimeScale = 0.02;

/// Wild/gate enemies fight at this fraction of their stats during the
/// tutorial. 0.2 makes the first two overworld nodes and the catch fight
/// effectively unloseable — the script's promise is "this cannot fail", so
/// the numbers have to actually deliver that, not merely "kinder".
const double kJumpstartEnemyStatMult = 0.2;

/// Battle 2 is the last hinted fight and was a walkover at 0.2 (user
/// 2026-12-12: 354 vs 55 power). It now fields a real opponent, still softened
/// so the tutorial can't be lost by a sensible team.
const double kJumpstartSecondNodeStatMult = 0.6;

// The tutorial's free construction power (kIntroBaseBuildPower) is GONE
// (user 2026-07-26). It existed for one reason: zero builders used to mean
// nothing ever built, so the Healing Hut step dead-ended with the starter
// K.O. and nobody assigned. Build points now buy a PERCENT off the authored
// time instead of being the whole budget, so an unstaffed site builds in
// exactly its authored time — and kJumpstartTimeScale still collapses that
// to seconds. Nothing left to prop up.

// kIntroMaxTripSeconds was DELETED 2026-10-02 — hunts no longer run on a
// clock at all (see Expedition.isStepGated), so there is no duration left
// to clamp. The tutorial's first hunt is shrunk in STEPS instead, by the
// same kJumpstartTimeScale below (see capture_math.dart's
// effectiveHuntSteps) — small enough that the gold-skip beat right after it
// (ExpeditionsScreen's 'hunt-skip-gold' spotlight) stays cheap.

/// Fish handed to a brand-new player. Buildings make it deliberately slowly
/// (workshop mult 0.12) because it is the region-dungeon entry cost — this is
/// a starter float, not an income, and it is dwarfed by the ~850 wood/day
/// target so it cannot dent the Era-I pace. It also covers the tutorial's
/// Healing Hut bill (a K.O.'d starter costs ~6–12 goods).
///
/// FISH ONLY (user 2026-09-20: "der Spieler startet mit Fisch und nicht mit
/// Fleisch, da Fleisch später erst kommt") — meat is region 2's luxury.
const double kJumpstartGiftFish = 20.0;

/// Gold handed to a brand-new player, so the Healing Hut step's own
/// "Gold speeds up construction — finish it now" button (1 gold) is
/// actually usable the moment it's shown (user 2026-10-01, screenshot of
/// that button next to "you have 0": "es braucht 1 gold, ich habe aber
/// keins. Bitte mit 20 Gold starten") — 20 leaves room beyond that one tap.
const double kJumpstartGiftGold = 20.0;

// The jumpstart's free "second monster" (kJumpstartFreeTechId = 'team_size_2')
// was REMOVED (user 2026-07-24): party size is now set by position on the
// linear path — the first five battles are always 1v1 and the second slot
// arrives at battle 6, so there is no early team-slot gift to hand out.

/// Applies [kJumpstartTimeScale] to a duration in seconds while [active].
double jumpstartTimeScale(bool active) => active ? kJumpstartTimeScale : 1.0;
