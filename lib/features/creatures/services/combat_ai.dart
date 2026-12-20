import 'dart:math' as math;

import '../../../core/tuning/game_tuning.dart';
import '../models/ability_def.dart';
import '../models/combatant.dart';
import '../models/creature_enums.dart';
import '../models/status_effects.dart';
import 'combat_engine.dart';

// ── The TACTICAL AI (combat-designer run 2026-12-05) ─────────────────────────
//
// The shared AI in [CombatEngine.performAutoAction] is deliberately simple: heal
// below 45 %, cast the FIRST setup move whose effect is missing, else hit with
// the biggest number. It is what the wilds use, and it is what a planless
// trainer does. It cannot tell a good buff from a bad one, it scores an AoE like
// a single hit, and it never thinks about a team buff or a cleanse.
//
// This one plays the game the way the design means it to be played: it prices
// EVERY option it has in one unit — HP of damage dealt, or damage that will not
// be taken — and buys the most of it per AP. A debuff is worth the turns it
// steals times what those turns would have done, capped by how long the target
// will still live; a buff is worth the extra damage over its duration; a heal is
// worth the HP that would otherwise be lost. AP carry over, so it also BANKS:
// when the best move per AP is one turn away, it waits instead of wasting the
// pool on something cheap — unless the AP would overflow the cap anyway.
//
// It is the "optimal trainer" of the balance probe (docs/qa/combat/2026-12-05)
// and the player's auto-battle. Estimates only — being wrong costs a turn.
class TacticalAi {
  TacticalAi(this.engine);

  final CombatEngine engine;

  /// One option on the table.
  static const double _bankDiscount = 0.85;

  /// Plays ONE action (or ends the turn) for the acting combatant.
  void act() {
    final e = engine;
    if (e.outcome != null || e.needsPlayerSwitch || e.needsEnemySwitch) return;
    final actor = e.currentActor;
    final foes = e.opponentsOf(actor);
    if (foes.isEmpty) return;
    final ctx = _Ctx(e, actor);

    final options = <_Option>[];
    var hasAttack = false;
    for (final a in actor.abilities) {
      if (a.id == 'attack') hasAttack = true;
      options.addAll(_optionsFor(ctx, a));
    }
    if (!hasAttack) {
      options.addAll(_optionsFor(ctx, _attackDef));
    }
    final cap = maxActionPointsForStage(actor.stage);
    final regen = apRegenForStage(actor.stage);
    final ap = actor.ap;

    _Option? bestNow;
    _Option? bestAll;
    for (final o in options) {
      if (o.value <= 0 || o.cost > cap) continue;
      if (bestAll == null || o.rate > bestAll.rate) bestAll = o;
      if (o.cost <= ap && (bestNow == null || o.rate > bestNow.rate)) {
        bestNow = o;
      }
    }
    if (bestAll == null) {
      e.forceEndTurn();
      return;
    }
    if (bestNow != null && identical(bestNow, bestAll)) {
      _play(bestNow);
      return;
    }
    // The best move per AP is not affordable yet. Spend only what does not
    // delay it: anything that still leaves enough for it next turn, or AP that
    // would overflow the cap anyway.
    final nextAp = math.min(cap, ap + regen);
    final overflow = math.max(0, ap + regen - cap);
    if (bestNow != null) {
      final leaves = math.min(cap, ap - bestNow.cost + regen);
      final free = leaves >= bestAll.cost || bestNow.cost <= overflow;
      if (free) {
        _play(bestNow);
        return;
      }
    }
    final reachable = nextAp >= bestAll.cost;
    if (reachable &&
        (bestNow == null || bestAll.rate * _bankDiscount > bestNow.rate)) {
      e.forceEndTurn();
      return;
    }
    if (bestNow != null) {
      _play(bestNow);
    } else {
      e.forceEndTurn();
    }
  }

  void _play(_Option o) {
    if (o.ability.id == 'attack' &&
        !engine.currentActor.abilities.any((a) => a.id == 'attack')) {
      engine.basicAttack(engine.currentActor, o.target);
    } else {
      engine.useAbility(engine.currentActor, o.ability, o.target);
    }
  }

  static final AbilityDef _attackDef = AbilityDef(
    id: 'attack',
    name: 'Attack',
    element: CreatureElement.neutral,
    kind: AbilityKind.damage,
    target: AbilityTarget.enemy,
    power: kBasicAttackPower,
    apCost: kBasicAttackApCost,
  );

  // ── Option generation ──────────────────────────────────────

  List<_Option> _optionsFor(_Ctx c, AbilityDef a) {
    final cost = CombatEngine.abilityApCost(a);
    final out = <_Option>[];
    switch (a.target) {
      case AbilityTarget.enemy:
        for (final t in c.foes) {
          out.add(
            _Option(a, t, cost, _valueOnEnemies(c, a, [t], single: true)),
          );
        }
      case AbilityTarget.allEnemies:
        out.add(_Option(a, c.foes.first, cost, _valueOnEnemies(c, a, c.foes)));
      case AbilityTarget.self:
        out.add(_Option(a, c.actor, cost, _valueOnAllies(c, a, [c.actor])));
      case AbilityTarget.ally:
        for (final t in c.allies) {
          out.add(_Option(a, t, cost, _valueOnAllies(c, a, [t])));
        }
      case AbilityTarget.allAllies:
        out.add(_Option(a, c.actor, cost, _valueOnAllies(c, a, c.allies)));
    }
    return out;
  }

  double _valueOnEnemies(
    _Ctx c,
    AbilityDef a,
    List<Combatant> targets, {
    bool single = false,
  }) {
    if (a.kind != AbilityKind.damage) return 0;
    final actor = c.actor;
    var v = 0.0;
    var dealtTotal = 0.0;
    for (final t in targets) {
      final hit = a.power <= 0
          ? 0.0
          : c.expectedHit(actor, t, a.power, a.element);
      var dealt = math.min(hit, t.hp.toDouble());
      // Extra hits — same target again, or a fresh one (cleave).
      if (single && a.extraHitChance > 0 && a.power > 0) {
        final p = a.extraHitChance;
        if (a.extraHitSameTarget) {
          dealt = math.min(hit * (1 + p + p * p), t.hp.toDouble());
        } else {
          final others = c.foes.where((o) => !identical(o, t)).toList();
          for (var i = 0; i < others.length && i < 2; i++) {
            final chance = i == 0 ? p : p * p;
            dealt +=
                chance *
                math.min(
                  c.expectedHit(actor, others[i], a.power, a.element),
                  others[i].hp.toDouble(),
                );
          }
        }
      }
      v += dealt;
      dealtTotal += dealt;
      // A kill removes every turn it would still take.
      if (a.power > 0 && hit >= t.hp * 0.95) v += c.dpt(t) * 1.2;
      final land = a.power <= 0 ? c.acc(actor) : 1.0;
      if (t.hp > hit) {
        v += land * _riderValue(c, a, t);
      }
    }
    if (a.lifestealPct > 0) {
      v += math.min(
        dealtTotal * a.lifestealPct,
        (actor.maxHp - actor.hp) * 1.0,
      );
    }
    if (a.recoilValue > 0) {
      final back = dealtTotal * a.recoilValue;
      v -= back >= actor.hp ? back + c.dpt(actor) * 3 : back;
    }
    if (a.selfPenaltyStat != null) {
      final loss = 1 - a.selfPenaltyMult;
      final turns = math.max(1, a.selfPenaltyTurns);
      v -= a.selfPenaltyStat == SelfPenaltyStat.defense
          ? _armorGain(-loss) * c.incomingPerTurn(actor) * turns
          : loss * c.dpt(actor) * turns;
    }
    if (a.priority > 0) v += 0.3 * a.priority * c.dpt(actor);
    return v;
  }

  /// Status + debuff a landed hit may leave behind.
  double _riderValue(_Ctx c, AbilityDef a, Combatant t) {
    var v = 0.0;
    final life = c.turnsLeft(t);
    if (a.inflictMain != null && t.mainStatus == null) {
      final kind = a.inflictMain!;
      final effect = AbilityEffect(
        kind: AbilityEffectKind.ofMainStatus(kind)!,
        turns: a.inflictMainTurns,
        value: a.inflictMainValue,
      );
      final turns = math.min(effect.resolvedTurns.toDouble(), life) * 0.8;
      final val = effect.resolvedValue;
      final dpt = c.dpt(t);
      double sv;
      switch (kind) {
        case MainStatusKind.burn:
          sv = val * t.maxHp * turns + (1 - _atkMult(0.20)) * dpt * turns;
        case MainStatusKind.poison:
          var tot = 0.0;
          for (var k = 0; k < turns.round(); k++) {
            tot += (val + 0.02 * k) * t.maxHp;
          }
          sv = tot;
        case MainStatusKind.frost:
          sv = (val + 0.10) * dpt * turns;
        case MainStatusKind.soaked:
          sv = (1 - _atkMult(val)) * dpt * turns;
        case MainStatusKind.dazzled:
          sv = val * dpt * turns;
        case MainStatusKind.confusion:
          sv =
              val *
              turns *
              (dpt +
                  c.expectedHit(
                    t,
                    t,
                    kBasicAttackPower,
                    CreatureElement.neutral,
                  ));
        case MainStatusKind.fear:
        case MainStatusKind.sleep:
        case MainStatusKind.freeze:
        case MainStatusKind.petrify:
        case MainStatusKind.paralysis:
          sv = val * dpt * turns;
      }
      // Exposure: the team's moves may hit harder while it lasts.
      sv += c.exposureGain(t, kind) * turns;
      v += a.inflictMainChance.clamp(0.0, 1.0) * sv;
    }
    if (a.inflictDebuff != null) {
      final kind = a.inflictDebuff!;
      final effect = AbilityEffect(
        kind: AbilityEffectKind.ofDebuff(kind),
        turns: a.inflictDebuffTurns,
        value: a.inflictDebuffValue,
      );
      final have = t.secondaryDebuffs[kind];
      var turns = math.min(effect.resolvedTurns.toDouble(), life);
      if (have != null) {
        if (have.value >= effect.resolvedValue - 1e-9) {
          turns = math.max(0, turns - have.turnsRemaining);
        }
      }
      final val = effect.resolvedValue;
      final dpt = c.dpt(t);
      final sv = switch (kind) {
        SecondaryDebuffKind.attackDown => (1 - _atkMult(val)) * dpt,
        SecondaryDebuffKind.blind => val * dpt,
        SecondaryDebuffKind.speedDown => val * dpt,
        SecondaryDebuffKind.defenseDown => _exposeGain(val) * c.teamOnto(t),
        SecondaryDebuffKind.regression =>
          (1 - _atkMult(val)) * dpt +
              val * dpt +
              _exposeGain(val) * c.teamOnto(t),
      };
      v += a.inflictDebuffChance.clamp(0.0, 1.0) * sv * turns;
    }
    return v;
  }

  double _valueOnAllies(_Ctx c, AbilityDef a, List<Combatant> targets) {
    var v = 0.0;
    for (final r in targets) {
      // A buff is worth nothing once the fight is over — cap by whichever ends
      // first: the recipient, or the opposing side.
      final life = math.min(c.turnsLeft(r), c.fightLeft(r));
      if (a.kind == AbilityKind.heal && a.healPct > 0) {
        final missing = (r.maxHp - r.hp).toDouble();
        final heal = math.min(r.maxHp * a.healPct, missing);
        // HP matter most when they decide whether it lives through the next
        // round; a top-up at 90 % is worth little.
        final danger = c.incomingPerTurn(r) * 1.5 >= r.hp ? 1.4 : 1.0;
        final full = r.hp / r.maxHp > 0.75 ? 0.5 : 1.0;
        v += heal * danger * full;
      }
      if (a.regenValue > 0) {
        final turns = math.min(
          (a.regenTurns > 0
                  ? a.regenTurns
                  : AbilityEffectKind.regen.defaultTurns)
              .toDouble(),
          life,
        );
        final room = (r.maxHp - r.hp) + c.incomingPerTurn(r) * turns * 0.6;
        final already = r.regenTurnsRemaining > 0 ? 0.4 : 1.0;
        v += math.min(r.maxHp * a.regenValue * turns, room) * 0.8 * already;
      }
      if (a.cleanse) v += c.ailmentValue(r);
      if (a.selfBuff != null) {
        final kind = a.selfBuff!;
        final effect = AbilityEffect(
          kind: AbilityEffectKind.ofSelfBuff(kind),
          turns: a.selfBuffTurns,
          value: a.selfBuffValue,
        );
        var turns = math.min(effect.resolvedTurns.toDouble(), life);
        final have = r.selfBuffs[kind];
        if (have != null && have.value >= effect.resolvedValue - 1e-9) {
          turns = math.max(0, turns - have.turnsRemaining);
        }
        final val = effect.resolvedValue;
        v += switch (kind) {
          SelfBuffKind.rage => (_atkMult(-val) - 1) * c.dpt(r) * turns,
          SelfBuffKind.armor => _armorGain(val) * c.incomingPerTurn(r) * turns,
          SelfBuffKind.haste => val / (1 + val) * c.dpt(r) * turns,
        };
      }
    }
    return v;
  }

  /// Damage scales with ATK·ATK/(ATK+DEF); at ATK ≈ DEF a cut of [loss] leaves
  /// this multiplier. Negative [loss] = a gain (rage).
  static double _atkMult(double loss) {
    final x = 1 - loss;
    return x * x * 2 / (x + 1);
  }

  /// Damage TAKEN falls by this share when defense rises by [gain] (ATK ≈ DEF).
  static double _armorGain(double gain) => 1 - 2 / (2 + gain);

  /// Damage DEALT rises by this share when the target loses [loss] defense.
  static double _exposeGain(double loss) => 2 / (2 - loss) - 1;
}

class _Option {
  _Option(this.ability, this.target, this.cost, this.value);
  final AbilityDef ability;
  final Combatant target;
  final int cost;
  final double value;
  double get rate => value / math.max(1, cost);
}

/// Per-decision estimates, cached.
class _Ctx {
  _Ctx(this.engine, this.actor)
    : foes = engine.opponentsOf(actor),
      allies = engine.alliesOf(actor);

  final CombatEngine engine;
  final Combatant actor;
  final List<Combatant> foes;
  final List<Combatant> allies;
  final Map<Combatant, double> _dpt = {};

  double acc(Combatant a) =>
      (engine.deterministicCombat ? 1.0 : CombatEngine.kBaseAccuracy) *
      a.effectiveAccuracy;

  /// Expected damage of ONE hit of [power]/[element] from [a] onto [t].
  double expectedHit(
    Combatant a,
    Combatant t,
    int power,
    CreatureElement element,
  ) {
    final basis =
        (power / kBasicAttackPower) *
            CombatEngine.mitigatedAttack(a, t) *
            CombatEngine.damageScale +
        2;
    final stab = element == a.element ? 1.5 : 1.0;
    final crit =
        (GameTuning.i.raw(Dials.critBase) +
                a.effectiveSpeed / GameTuning.i.raw(Dials.critSpeedDivisor))
            .clamp(0.0, GameTuning.i.raw(Dials.critMax));
    final critMult = 1 + crit * (GameTuning.i.raw(Dials.critMultiplier) - 1);
    return basis *
        stab *
        t.incomingTypeMult(element) *
        0.925 *
        critMult *
        acc(a);
  }

  /// Opponents of [c] (from [c]'s point of view).
  List<Combatant> _oppOf(Combatant c) =>
      c.isPlayerSide == actor.isPlayerSide ? foes : allies;

  /// Damage [c] deals per OWN turn: its regen spent at its best damage rate,
  /// averaged over whoever it faces.
  double dpt(Combatant c) => _dpt.putIfAbsent(c, () {
    final opp = _oppOf(c);
    if (opp.isEmpty) return 0;
    final regen = apRegenForStage(c.stage).toDouble();
    final cap = maxActionPointsForStage(c.stage);
    var total = 0.0;
    for (final t in opp) {
      var best =
          expectedHit(c, t, kBasicAttackPower, CreatureElement.neutral) /
          kBasicAttackApCost;
      for (final a in c.abilities) {
        if (a.kind != AbilityKind.damage || a.power <= 0) continue;
        final cost = CombatEngine.abilityApCost(a);
        if (cost > cap) continue;
        var hit = expectedHit(c, t, a.power, a.element);
        if (a.target == AbilityTarget.allEnemies) hit *= opp.length;
        if (a.extraHitChance > 0) {
          hit *= 1 + a.extraHitChance + a.extraHitChance * a.extraHitChance;
        }
        best = math.max(best, hit / cost);
      }
      total += best * regen;
    }
    return total / opp.length;
  });

  double _speedRatio(Combatant a, Combatant b) =>
      a.effectiveSpeed / math.max(1.0, b.effectiveSpeed);

  /// Damage [r] takes per ITS OWN turn from its opponents, spread over its
  /// side's field.
  double incomingPerTurn(Combatant r) {
    final opp = _oppOf(r);
    final side = r.isPlayerSide == actor.isPlayerSide ? allies : foes;
    var sum = 0.0;
    for (final o in opp) {
      sum += dpt(o) * _speedRatio(o, r);
    }
    return sum / math.max(1, side.length);
  }

  /// Damage [t]'s opponents (the actor's side, if [t] is a foe) pour into it
  /// per [t]-turn when they focus it.
  double teamOnto(Combatant t) {
    final opp = _oppOf(t);
    var sum = 0.0;
    for (final o in opp) {
      sum += dpt(o) * _speedRatio(o, t);
    }
    // Rarely is everyone on it — assume most of the side.
    return sum * 0.7;
  }

  /// [t]'s own turns before it falls, roughly — caps what a timed effect on it
  /// can still be worth. Between 1 and 5.
  double turnsLeft(Combatant t) {
    final into = math.max(1.0, teamOnto(t) / 0.7 * 0.8);
    return (t.hp / into).clamp(1.0, 5.0);
  }

  /// [r]'s own turns until [r]'s side has knocked out every opponent, roughly.
  double fightLeft(Combatant r) {
    final opp = _oppOf(r);
    final side = r.isPlayerSide == actor.isPlayerSide ? allies : foes;
    var hp = 0.0;
    for (final o in opp) {
      hp += o.hp;
    }
    var rate = 0.0;
    for (final s in side) {
      rate += dpt(s) * _speedRatio(s, r);
    }
    return (hp / math.max(1.0, rate)).clamp(0.5, 5.0);
  }

  /// What the actor's team gains per [t]-turn from [kind]'s type exposure.
  double exposureGain(Combatant t, MainStatusKind kind) {
    final exposed = mainStatusExposure(kind);
    if (exposed == null) return 0;
    final opp = _oppOf(t);
    var gain = 0.0;
    for (final o in opp) {
      var bestOld = 0.0;
      var bestNew = 0.0;
      for (final a in o.abilities) {
        if (a.kind != AbilityKind.damage || a.power <= 0) continue;
        final old = t.incomingTypeMult(a.element);
        final now = math.max(old, a.element.multiplierVs(exposed));
        bestOld = math.max(bestOld, old);
        bestNew = math.max(bestNew, now);
      }
      if (bestOld > 0 && bestNew > bestOld) {
        gain += (bestNew / bestOld - 1) * dpt(o) * _speedRatio(o, t) * 0.5;
      }
    }
    return gain;
  }

  /// What clearing [r]'s ailments is worth (a cleanse).
  double ailmentValue(Combatant r) {
    var v = 0.0;
    final d = dpt(r);
    final s = r.mainStatus;
    if (s != null) {
      final t = math.min(r.mainStatusTurnsRemaining.toDouble(), 3.0);
      v += switch (s) {
        MainStatusKind.burn => r.mainStatusValue * r.maxHp * t + 0.2 * d * t,
        MainStatusKind.poison => (r.mainStatusValue + 0.04) * r.maxHp * t,
        MainStatusKind.frost => (r.mainStatusValue + 0.1) * d * t,
        MainStatusKind.soaked => 0.5 * r.mainStatusValue * d * t,
        _ => r.mainStatusValue * d * t,
      };
    }
    for (final e in r.secondaryDebuffs.entries) {
      final t = e.value.turnsRemaining.toDouble();
      v += switch (e.key) {
        SecondaryDebuffKind.defenseDown =>
          TacticalAi._exposeGain(e.value.value) * incomingPerTurn(r) * t,
        _ => e.value.value * d * t,
      };
    }
    return v;
  }
}
