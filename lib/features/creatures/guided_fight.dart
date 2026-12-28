// The tutorial's first fight: a script (user 2026-12-12).
//
// "Jeder Schritt vordefiniert: A macht x, dann B macht y, mit den immer
// gleichen Werten. Der Spieler hat keine Wahlmöglichkeit beim ersten Kampf."
//
// So every move of both sides is written down in [kGuidedScript]. The player
// is shown exactly one control at a time and can press nothing else; the foe
// plays its beat by itself. The numbers are not forced: both sides wear the
// same fixed kit (see [applyGuidedKit]) and the combat engine does the
// arithmetic with chance switched off, so what is on screen is what the rules
// say, and it is the same on every run. test/guided_fight_sim_test.dart plays
// the whole script through the real engine and checks it.
import 'models/ability_def.dart';
import 'models/combatant.dart';
import 'models/creature_enums.dart';
import 'models/status_effects.dart';
import 'services/combat_engine.dart';

// ── The scripted kit (user 2026-12-12) ──
// "Der Kampf soll komplett geskripted sein: immer gleiche Fähigkeit, immer
// gleich HP, AP, Schaden, Heilung … Dafür sollen die Fähigkeiten in diesem
// Kampf von den regulären abweichen." So this fight does NOT use the monsters'
// own moves or stats: every starter gets the same three moves and the same
// numbers, the foe too, and the engine runs without chance (no misses, no
// crits). The engine still does all the arithmetic, so what is on screen is
// always what the rules say — it is just the same every time, and the outcome
// is fixed (see test/guided_fight_test.dart, which plays it through).
const AbilityDef kGuidedAttack = AbilityDef(
  id: 'attack',
  name: 'Attack',
  description: 'A plain strike with no element.',
  element: CreatureElement.neutral,
  kind: AbilityKind.damage,
  target: AbilityTarget.enemy,
  power: 40,
  apCost: 2,
);

AbilityDef guidedSurge(CreatureElement element, {int power = 70}) => AbilityDef(
  id: 'surge',
  name: 'Surge',
  description: 'A strong strike in its own element.',
  element: element,
  kind: AbilityKind.damage,
  target: AbilityTarget.enemy,
  power: power,
  apCost: 3,
);

const AbilityDef kGuidedGuard = AbilityDef(
  id: 'guard',
  name: 'Guard',
  description: 'Raises defence for a few turns, so hits hurt less.',
  element: CreatureElement.neutral,
  kind: AbilityKind.buff,
  target: AbilityTarget.self,
  selfBuff: SelfBuffKind.armor,
  selfBuffTurns: 3,
  apCost: 2,
);

/// The fixed numbers. Same level, same stage, so nothing depends on which
/// starter was picked.
const Map<CreatureStat, int> kGuidedPlayerStats = {
  CreatureStat.hp: 40,
  CreatureStat.attack: 30,
  CreatureStat.defense: 20,
  CreatureStat.speed: 11,
  CreatureStat.catchRate: 5,
};
const Map<CreatureStat, int> kGuidedFoeStats = {
  CreatureStat.hp: 44,
  CreatureStat.attack: 30,
  CreatureStat.defense: 20,
  CreatureStat.speed: 10,
  CreatureStat.catchRate: 5,
};

/// Dresses [c] in the scripted kit, in place.
/// [against] is the element on the other side. The type chart is not the same
/// size for every starter (plant is hit harder than fire), so each Surge is
/// scaled by the inverse of its own multiplier: the damage on screen is the
/// same number for every starter, while the matchup text stays true.
void applyGuidedKit(
  Combatant c, {
  required bool player,
  required CreatureElement against,
}) {
  final stats = player ? kGuidedPlayerStats : kGuidedFoeStats;
  c.stats
    ..clear()
    ..addAll(stats);
  c.hp = stats[CreatureStat.hp]!;
  c.abilities
    ..clear()
    ..addAll([
      kGuidedAttack,
      guidedSurge(
        c.element,
        power: _surgePower(
          player ? 70 : 22,
          // The triangle matchup: the foe's Surge is super effective, yours
          // is resisted.
          player ? 0.5 : 1.5,
          c.element.multiplierVs(against),
        ),
      ),
      if (player) kGuidedGuard,
    ]);
  c.cannotBeKoed = player;
}

/// What a beat of the script does.
enum GuidedKind { ability, item, endTurn }

class GuidedBeat {
  const GuidedBeat(this.mine, this.kind, [this.abilityId]);
  final bool mine;
  final GuidedKind kind;
  final String? abilityId;
}

/// The whole fight, move by move. Player beats alternate with the foe's; the
/// potion and the saved turn are both the player's, one after the other.
///
///   1  you   Attack   plain strike
///   2  foe   Surge    super effective on you
///   3  you   Guard    a defence buff
///   4  foe   Attack   softened by the buff
///   5  you   potion   HP back up (an item costs AP too)
///   6  you   end turn save the AP that is left
///   7  foe   Attack
///   8  you   Surge    your element, resisted
///   9  foe   Attack
///  10  you   Attack
///  11  foe   Attack
///  12  you   Attack   the finishing blow
const List<GuidedBeat> kGuidedScript = [
  GuidedBeat(true, GuidedKind.ability, 'attack'),
  GuidedBeat(false, GuidedKind.ability, 'surge'),
  GuidedBeat(true, GuidedKind.ability, 'guard'),
  GuidedBeat(false, GuidedKind.ability, 'attack'),
  GuidedBeat(true, GuidedKind.item),
  GuidedBeat(true, GuidedKind.endTurn),
  GuidedBeat(false, GuidedKind.ability, 'attack'),
  GuidedBeat(true, GuidedKind.ability, 'surge'),
  GuidedBeat(false, GuidedKind.ability, 'attack'),
  GuidedBeat(true, GuidedKind.ability, 'attack'),
  GuidedBeat(false, GuidedKind.ability, 'attack'),
  GuidedBeat(true, GuidedKind.ability, 'attack'),
];

/// A control to light, and what to say beside it.
class GuidedStep {
  const GuidedStep(this.anchor, this.hint, {this.abilityId});

  /// An [IntroSpotlightAnchors] name.
  final String anchor;
  final String hint;

  /// The ability tile that carries the 'battle-coach-tile' anchor, if any.
  final String? abilityId;
}

/// A short explanation of something the engine just did.
class GuidedExplainer {
  const GuidedExplainer(this.key, this.text, {this.ring = true});
  final String key;
  final String text;

  /// Whether the HP ring should glow with it. A miss changes no number, so
  /// there is nothing to point at.
  final bool ring;
}

class GuidedFightCoach {
  int cursor = 0;
  int _attacks = 0;
  final Set<String> _explained = {};

  GuidedBeat? get beat =>
      cursor < kGuidedScript.length ? kGuidedScript[cursor] : null;

  void _advance() {
    if (cursor < kGuidedScript.length) cursor++;
  }

  /// The player did something: the script moves on only if it was exactly the
  /// beat that was asked for.
  void playerUsed(AbilityDef a) {
    final b = beat;
    if (b != null &&
        b.mine &&
        b.kind == GuidedKind.ability &&
        b.abilityId == a.id) {
      if (a.id == 'attack') _attacks++;
      _advance();
    }
  }

  void playerUsedItem() {
    final b = beat;
    if (b != null && b.mine && b.kind == GuidedKind.item) _advance();
  }

  void playerEndedTurn() {
    final b = beat;
    if (b != null && b.mine && b.kind == GuidedKind.endTurn) _advance();
  }

  /// Keeps the script and the engine in step: a foe beat that is still next
  /// while it is the player's turn (or the other way round) is skipped.
  void resync({required bool playersTurn}) {
    while (beat != null && beat!.mine != playersTurn) {
      _advance();
    }
  }

  /// The control to light for the player's current beat, with live numbers.
  GuidedStep? step({
    required Combatant actor,
    required Combatant? foe,
    required bool itemsTabOpen,
  }) {
    final b = beat;
    if (b == null || !b.mine) return null;
    final ap = actor.ap;
    switch (b.kind) {
      case GuidedKind.item:
        return GuidedStep(
          itemsTabOpen ? 'battle-item-use' : 'battle-items-btn',
          itemsTabOpen
              ? 'Pick the potion. It heals instantly.'
              : '${actor.name} is down to ${actor.hp} of ${actor.maxHp} HP, '
                    'and HP never refills by itself in a fight. A potion costs '
                    '$kItemApCost AP, so you can still act this turn.',
        );
      case GuidedKind.endTurn:
        final regen = apRegenForStage(actor.stage);
        final cap = maxActionPointsForStage(actor.stage);
        return GuidedStep(
          'battle-endturn-btn',
          '$ap AP left, too few for any move. End the turn to keep them: '
              'unspent AP carry over and you gain $regen more (up to $cap), '
              'enough for a bigger move next turn.',
        );
      case GuidedKind.ability:
        AbilityDef? a;
        for (final x in actor.abilities) {
          if (x.id == b.abilityId) a = x;
        }
        if (a == null) return null;
        final cost = CombatEngine.abilityApCost(a);
        // Never light a move the player cannot pay for: the overlay dims every
        // other control, so an unaffordable beat was a soft lock. Ask for End
        // Turn instead; the beat stays and comes back with the regained AP.
        if (ap < cost) {
          return GuidedStep(
            'battle-endturn-btn',
            '$ap AP left, too few for ${a.name} ($cost AP). End the turn: '
                'unspent AP carry over and you gain '
                '${apRegenForStage(actor.stage)} more.',
          );
        }
        final name = foe?.name ?? 'The foe';
        final text = switch (a.id) {
          'attack' when _attacks == 0 =>
            'Attack is the plain strike: $cost AP, no element. You have $ap.',
          'attack' when foe != null && foe.hp * 3 <= foe.maxHp =>
            '$name is almost out of HP. Finish it.',
          'attack' =>
            'Back to the plain strike: $cost AP, so one fits into every turn.',
          'surge' =>
            '${a.name} is ${a.element.label}-type and costs $cost AP. A move '
                'of your own type hits harder${_matchup(a, foe)}',
          _ =>
            '${a.name} ($cost AP) deals no damage. '
                '${shortAbilityDescription(a.description, max: 80)}',
        };
        return GuidedStep(
          a.id == 'attack' ? 'battle-attack-btn' : 'battle-coach-tile',
          text,
          abilityId: a.id,
        );
    }
  }

  static String _matchup(AbilityDef a, Combatant? foe) {
    if (foe == null) return '.';
    final m = a.element.multiplierVs(foe.element);
    if (m > 1.0) return ' — and ${foe.name} is weak to it.';
    if (m < 1.0) return ' — but ${foe.name} resists it.';
    return '.';
  }

  /// Plays the foe's beat. Returns false when the script has none for it.
  bool foeActs(CombatEngine engine) {
    final b = beat;
    final foe = engine.currentActor;
    final target = engine.activePlayer;
    if (b == null || b.mine || foe.isPlayerSide || target == null) return false;
    if (b.kind == GuidedKind.endTurn) {
      engine.endTurn();
    } else {
      final a = foe.abilities.firstWhere((x) => x.id == b.abilityId);
      engine.useAbility(foe, a, target);
    }
    _advance();
    return true;
  }

  /// What the engine just did that the player has not been told about yet.
  /// One explainer per call, rarest first; each kind only ever once.
  GuidedExplainer? explain(List<CombatEvent> events, Set<Combatant> mine) {
    GuidedExplainer? take(String key, String text, {bool ring = true}) {
      if (!_explained.add(key)) return null;
      return GuidedExplainer(key, text, ring: ring);
    }

    for (final e in events) {
      if (e.crit && !e.heal) {
        final r = take(
          'crit',
          'Critical hit! Any strike has a small chance to land extra hard — '
              'for you and for the foe alike.',
        );
        if (r != null) return r;
      }
    }
    for (final e in events) {
      if (e.heal || e.miss || e.amount <= 0 || e.typeMult == 1.0) continue;
      final attacker = e.actor;
      if (attacker == null) continue;
      final by = e.element.label;
      final on = e.target.element.label;
      final x = _times(e.typeMult);
      final mineHits = mine.contains(attacker);
      if (e.typeMult > 1.0) {
        final r = take(
          'super',
          mineHits
              ? '$by against $on: $x damage. ${e.target.name} is weak to '
                    '$by — pick moves that exploit that. The type chart '
                    '(top right) lists every matchup.'
              : '${attacker.name} hit with $by, which beats $on: $x damage. '
                    'Choose who fights with the type chart in mind (top '
                    'right).',
          ring: !mineHits,
        );
        if (r != null) return r;
      } else {
        final r = take(
          'resisted',
          mineHits
              ? '$by against $on: only $x damage. ${e.target.name} resists '
                    '$by — another element would do more.'
              : '$by against $on: ${e.target.name} resists it, so '
                    '${attacker.name} only deals $x damage.',
          ring: !mineHits,
        );
        if (r != null) return r;
      }
    }
    for (final e in events) {
      if (e.miss && e.actor != null) {
        final r = take(
          'miss',
          '${e.actor!.name} missed. Every strike can miss, however strong it '
              'is — it is only ever a small chance.',
          ring: false,
        );
        if (r != null) return r;
      }
    }
    for (final e in events) {
      if (e.debuff && e.debuffKind != null) {
        final k = e.debuffKind!;
        final r = take(
          'debuff',
          '${k.emoji} ${k.label}: ${e.target.name} is under a debuff for a '
              'few turns, then it wears off by itself.',
        );
        if (r != null) return r;
      }
    }
    for (final e in events) {
      if (e.buff && !e.heal && e.actor != null) {
        final r = take(
          'buff',
          'Guard is up: the foe\'s next hits land softer. It wears off by '
              'itself after a few turns.',
        );
        if (r != null) return r;
      }
    }
    return null;
  }

  /// 1.5 → "×1.5", 2.0 → "×2".
  static String _times(double m) {
    final s = m.toStringAsFixed(2).replaceFirst(RegExp(r'\.?0+$'), '');
    return '×$s';
  }
}

/// The foe's turn: its scripted beat, or — if the script has run out or got
/// out of step — the strongest move its AP reach.
void guidedFoeTurn(CombatEngine engine, GuidedFightCoach coach) {
  if (coach.foeActs(engine)) return;
  final foe = engine.currentActor;
  final target = engine.activePlayer;
  if (foe.isPlayerSide || target == null) return;
  AbilityDef? pick;
  for (final a in foe.abilities.reversed) {
    if (foe.ap >= CombatEngine.abilityApCost(a)) {
      pick = a;
      break;
    }
  }
  if (pick == null) {
    engine.endTurn();
  } else {
    engine.useAbility(foe, pick, target);
  }
}

int _surgePower(int base, double reference, double actual) =>
    actual <= 0 ? base : (base * reference / actual).round();
