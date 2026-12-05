// Kampf-Design 2026-12-05 (combat-designer) — the ONE source of the new move
// table. `node design.js` writes:
//   ability_defs_after.json        (the probe's PROBE_ABIL)
//   ../../../../supabase/balance_kampf_2026-12-05.sql  (for the user to run)
//
// Columns follow ability_defs. Unlock: S1/S2/S3 = Stufe 1/2/3 = unlock_stage
// 0/1/2. Every move carries an EXPLICIT ap_cost (no auto-pricing).
//
// Roles (docs/balancing.md §4e): spam, opener, mid, nuke, aoe, multi, status,
// debuff, buff, team-buff, heal, regen, drain, cleanse, filler, signature.
const fs = require('fs');
const path = require('path');

const live = require('./live/ability_defs.json');
const byId = Object.fromEntries(live.map((r) => [r.id, r]));

const S1 = 0, S2 = 1, S3 = 2;

// m(id, name, element, kind, target, power, ap, unlock, extra, role, desc)
const moves = [];
function m(id, name, element, kind, target, power, ap, unlock, extra, role, desc) {
  moves.push({ id, name, element, kind, target, power, ap_cost: ap, unlock_stage: unlock, role, description: desc, ...extra });
}
const burn = (c, v = 0.05, t = 3) => ({ inflict_main: 'burn', inflict_main_chance: c, inflict_main_value: v, inflict_main_turns: t });
const poison = (c, v = 0.06, t = 4) => ({ inflict_main: 'poison', inflict_main_chance: c, inflict_main_value: v, inflict_main_turns: t });
const frost = (c, v = 0.4, t = 2) => ({ inflict_main: 'frost', inflict_main_chance: c, inflict_main_value: v, inflict_main_turns: t });
const freeze = (c, v = 0.7, t = 2) => ({ inflict_main: 'freeze', inflict_main_chance: c, inflict_main_value: v, inflict_main_turns: t });
const para = (c, v = 0.25, t = 3) => ({ inflict_main: 'paralysis', inflict_main_chance: c, inflict_main_value: v, inflict_main_turns: t });
const soaked = (c, v = 0.3, t = 3) => ({ inflict_main: 'soaked', inflict_main_chance: c, inflict_main_value: v, inflict_main_turns: t });
const petrify = (c, v = 0.65, t = 2) => ({ inflict_main: 'petrify', inflict_main_chance: c, inflict_main_value: v, inflict_main_turns: t });
const dazzled = (c, v = 0.45, t = 3) => ({ inflict_main: 'dazzled', inflict_main_chance: c, inflict_main_value: v, inflict_main_turns: t });
const fear = (c, v = 0.3, t = 3) => ({ inflict_main: 'fear', inflict_main_chance: c, inflict_main_value: v, inflict_main_turns: t });
const sleep = (c, v = 0.85, t = 2) => ({ inflict_main: 'sleep', inflict_main_chance: c, inflict_main_value: v, inflict_main_turns: t });
const confusion = (c, v = 0.4, t = 3) => ({ inflict_main: 'confusion', inflict_main_chance: c, inflict_main_value: v, inflict_main_turns: t });
const deb = (kind, c, v, t) => ({ inflict_debuff: kind, inflict_debuff_chance: c, inflict_debuff_value: v, inflict_debuff_turns: t });
const buff = (kind, v, t) => ({ self_buff: kind, self_buff_value: v, self_buff_turns: t });

// ── NEUTRAL — every monster may learn these ─────────────────────────────────
m('attack', 'Attack', 'neutral', 'damage', 'enemy', 40, 2, S1, {}, 'basis',
  'A basic, typeless hit every monster can throw — no species has to learn it.');
m('rempler', 'Tackle', 'neutral', 'damage', 'enemy', 30, 2, S1, { priority: 1 }, 'opener',
  'A quick shove: weaker than Attack, but the next turn comes sooner.');
m('biss', 'Bite', 'neutral', 'damage', 'enemy', 44, 3, S1, fear(0.35), 'status',
  'A savage bite that may frighten the target into losing turns.');
m('fokus_schlag', 'Focus Strike', 'neutral', 'damage', 'enemy', 50, 4, S1, deb('defenseDown', 1.0, 0.3, 2), 'debuff',
  'A precise blow at a weak spot — the target always takes more damage for a while.');
m('einschuechterung', 'Intimidate', 'neutral', 'damage', 'allEnemies', 0, 2, S1, deb('attackDown', 0.8, 0.25, 2), 'debuff',
  'No real hit — a roar that may weaken EVERY enemy\'s attack.');
m('stolperfalle', 'Trip', 'neutral', 'damage', 'enemy', 0, 1, S1, deb('speedDown', 0.9, 0.35, 2), 'filler',
  'No real hit — a snag that slows the target. Costs only 1 AP.');
m('kampfrausch', 'Battle Rage', 'neutral', 'buff', 'self', 0, 2, S1, buff('rage', 0.35, 3), 'buff',
  'Raises the user\'s own attack for three turns.');
m('panzerung', 'Armor Up', 'neutral', 'buff', 'self', 0, 2, S1, buff('armor', 0.6, 3), 'buff',
  'Raises the user\'s own defense for three turns.');
m('zeitdruck', 'Haste', 'neutral', 'buff', 'self', 0, 2, S1, buff('haste', 0.4, 3), 'buff',
  'Raises the user\'s own speed for three turns — more turns, more AP.');
m('spurt', 'Quick Sprint', 'neutral', 'buff', 'self', 0, 1, S1, buff('haste', 0.25, 2), 'filler',
  'A short burst of speed for a spare AP.');
m('deckung', 'Guard', 'neutral', 'buff', 'ally', 0, 1, S1, buff('armor', 0.8, 2), 'filler',
  'Shields ONE ally (or itself) for two turns — a spare AP well spent.');
m('regeneration', 'Regeneration', 'neutral', 'heal', 'self', 0, 3, S1, { heal_pct: 0.12, regen_value: 0.08, regen_turns: 4 }, 'regen',
  'Heals a little now and keeps healing for four turns.');
m('kraftakt', 'Power Surge', 'neutral', 'damage', 'enemy', 105, 5, S2,
  { self_penalty_stat: 'defense', self_penalty_mult: 0.7, self_penalty_turns: 2 }, 'nuke',
  'A huge typeless blow — leaves the user open (−30 % defense) for two turns.');
m('aderlass', 'Bloodletting', 'neutral', 'damage', 'enemy', 60, 4, S2, { lifesteal_pct: 0.6 }, 'drain',
  'Tears into the target and drinks 60 % of the damage back as HP.');
m('anheizen', 'War Cry', 'neutral', 'buff', 'allAllies', 0, 4, S2, buff('rage', 0.25, 2), 'team-buff',
  'Rallies the whole team: +25 % attack for every ally for two turns.');
m('schlaflied', 'Lullaby', 'neutral', 'damage', 'enemy', 0, 4, S2, sleep(0.5), 'status',
  'No real hit — a song that may put the target to sleep.');
m('verwirrung', 'Confuse Ray', 'neutral', 'damage', 'enemy', 0, 3, S2, confusion(0.7), 'status',
  'No real hit — a flicker that may confuse the target into hitting itself.');

// ── FIRE — offense: burn, rage, the biggest nuke ────────────────────────────
m('funke', 'Spark', 'fire', 'damage', 'enemy', 26, 2, S1, burn(0.25), 'spam',
  'A cheap fire hit that may set the target burning.');
m('glutherz', 'Kindle', 'fire', 'buff', 'self', 0, 1, S1,
  { ...buff('rage', 0.4, 2), self_penalty_stat: 'defense', self_penalty_mult: 0.8, self_penalty_turns: 2 }, 'buff',
  'Stokes the user\'s fire: +40 % attack, but −20 % defense, for two turns. 1 AP.');
m('flammenstoss', 'Flame Burst', 'fire', 'damage', 'enemy', 50, 4, S1, burn(0.5), 'mid',
  'A strong fire hit with a good chance to burn.');
m('flammenpeitsche', 'Flame Lash', 'fire', 'damage', 'enemy', 50, 4, S2, { extra_hit_chance: 0.6, extra_hit_same_target: false }, 'multi',
  'A whip of fire that may lash on to another enemy, and another.');
m('glutwelle', 'Ember Wave', 'fire', 'damage', 'allEnemies', 46, 6, S2, burn(0.3), 'aoe',
  'Scorches EVERY enemy, with a chance to burn each.');
m('inferno', 'Inferno', 'fire', 'damage', 'enemy', 130, 8, S3, { ...burn(0.5), recoil_value: 0.1 }, 'nuke',
  'The ultimate fire attack — burns often, and singes the user a little.');

// ── ICE — control: slow, freeze, the priority opener ───────────────────────
m('eisspitze', 'Ice Shard', 'ice', 'damage', 'enemy', 24, 2, S1, { priority: 1, ...frost(0.15) }, 'opener',
  'A quick shard of ice: the next turn comes sooner. May frost.');
m('frostschlag', 'Frost Strike', 'ice', 'damage', 'enemy', 36, 3, S1, frost(0.6), 'status',
  'An icy blow that will often frost the target (slower, may lose turns).');
m('frostnebel', 'Freezing Fog', 'ice', 'damage', 'allEnemies', 0, 3, S1, deb('speedDown', 0.7, 0.35, 2), 'debuff',
  'No real hit — a fog that may slow EVERY enemy.');
m('gletschersturm', 'Glacier Storm', 'ice', 'damage', 'allEnemies', 46, 6, S2, frost(0.3), 'aoe',
  'Batters EVERY enemy with ice, with a chance to frost each.');
m('raureif', 'Rime Shell', 'ice', 'buff', 'allAllies', 0, 4, S2, buff('armor', 0.5, 2), 'team-buff',
  'Coats the whole team in rime: +50 % defense for two turns.');
m('ewiger_frost', 'Eternal Frost', 'ice', 'damage', 'enemy', 115, 8, S3, freeze(0.4), 'nuke',
  'The ultimate ice attack — may freeze the target nearly solid.');

// ── PLANT — sustain: poison, drain, regeneration ────────────────────────────
m('rankenhieb', 'Vine Strike', 'plant', 'damage', 'enemy', 24, 2, S1, { lifesteal_pct: 0.4 }, 'spam',
  'A lashing vine that drinks 40 % of the damage back as HP.');
m('giftsporen', 'Poison Spores', 'plant', 'damage', 'enemy', 0, 3, S1, poison(0.8), 'status',
  'No real hit — spores that will usually poison the target (it grows each turn).');
m('wurzelgriff', 'Root Grip', 'plant', 'damage', 'enemy', 48, 4, S1, { lifesteal_pct: 0.4, ...deb('speedDown', 0.5, 0.3, 2) }, 'drain',
  'Roots grip and drain the target — heals the user, may slow the target.');
m('blattsturm', 'Leaf Storm', 'plant', 'damage', 'allEnemies', 44, 6, S2, poison(0.3), 'aoe',
  'A storm of razor leaves on EVERY enemy, with a chance to poison each.');
m('bluete', 'Bloom', 'plant', 'heal', 'allAllies', 0, 5, S2, { heal_pct: 0.12, regen_value: 0.06, regen_turns: 3 }, 'team-heal',
  'The whole team blossoms: heals a little now and more each turn.');
m('gaia_zorn', "Gaia's Wrath", 'plant', 'damage', 'enemy', 135, 8, S3,
  { self_penalty_stat: 'speed', self_penalty_mult: 0.7, self_penalty_turns: 1 }, 'nuke',
  'The ultimate plant attack — slows the user for a turn.');

// ── LIGHTNING — speed: paralysis, multi-hits, priority nuke ─────────────────
m('funkenschlag', 'Spark Strike', 'lightning', 'damage', 'enemy', 26, 2, S1, para(0.2), 'spam',
  'A crackling jab that may paralyse the target.');
m('aufladen', 'Overcharge', 'lightning', 'buff', 'self', 0, 2, S1, buff('haste', 0.6, 2), 'buff',
  'Supercharges the user: +60 % speed for two turns.');
m('donnerkeil', 'Thunderbolt', 'lightning', 'damage', 'enemy', 52, 4, S1, para(0.35), 'mid',
  'A strong bolt with a fair chance to paralyse.');
m('blitzserie', 'Lightning Barrage', 'lightning', 'damage', 'enemy', 30, 4, S2, { extra_hit_chance: 0.6, extra_hit_same_target: true }, 'multi',
  'Strikes, and may strike the same target again — and again.');
m('gewittersturm', 'Storm Surge', 'lightning', 'damage', 'allEnemies', 0, 4, S2, para(0.55), 'status',
  'No real hit — a static field that may paralyse EVERY enemy.');
m('blitzschlag_final', 'Judgement Bolt', 'lightning', 'damage', 'enemy', 115, 8, S3, { priority: 1 }, 'nuke',
  'The ultimate lightning attack — and the next turn comes sooner.');

// ── WATER — support: soak, heal, cleanse ────────────────────────────────────
m('spritzer', 'Splash', 'water', 'damage', 'enemy', 26, 2, S1, soaked(0.25), 'spam',
  'A cheap splash that may soak the target (it hits softer).');
m('aquastrahl', 'Aqua Beam', 'water', 'damage', 'enemy', 36, 3, S1, { priority: 1 }, 'opener',
  'A fast jet of water: the next turn comes sooner.');
m('quellwasser', 'Spring Water', 'water', 'heal', 'ally', 0, 3, S1, { heal_pct: 0.3, cleanse: true }, 'heal',
  'Heals ONE ally (or itself) 30 % and washes away every ailment.');
m('flutwelle', 'Tidal Wave', 'water', 'damage', 'allEnemies', 46, 6, S2, soaked(0.3), 'aoe',
  'Floods EVERY enemy, with a chance to soak each.');
m('gezeitenheil', 'Healing Tide', 'water', 'heal', 'allAllies', 0, 5, S2, { heal_pct: 0.2, cleanse: true }, 'team-heal',
  'Heals the whole team 20 % and washes away every ailment.');
m('tsunami', 'Tsunami', 'water', 'damage', 'enemy', 120, 8, S3, deb('defenseDown', 0.5, 0.4, 3), 'nuke',
  'The ultimate water attack — may leave the target exposed.');

// ── STONE — defense: armor, petrify, exposing the target ────────────────────
m('steinwurf', 'Rock Throw', 'stone', 'damage', 'enemy', 28, 2, S1, {}, 'spam',
  'A thrown rock — plain, cheap, reliable.');
m('erdstoss', 'Earth Shock', 'stone', 'damage', 'enemy', 36, 3, S1, deb('defenseDown', 0.8, 0.4, 2), 'debuff',
  'A tremor that cracks the target\'s guard — it will usually take more damage.');
m('felsschlag', 'Boulder Strike', 'stone', 'damage', 'enemy', 50, 4, S1, petrify(0.25), 'mid',
  'A crushing boulder that may petrify the target.');
m('felssturm', 'Rockslide', 'stone', 'damage', 'enemy', 50, 4, S2, { extra_hit_chance: 0.6, extra_hit_same_target: false }, 'multi',
  'A rockslide that may bury another enemy too, and another.');
m('steinwall', 'Stone Wall', 'stone', 'buff', 'allAllies', 0, 4, S2, buff('armor', 0.6, 2), 'team-buff',
  'Raises a wall for the whole team: +60 % defense for two turns.');
m('gebirgszorn', "Mountain's Wrath", 'stone', 'damage', 'enemy', 120, 8, S3, petrify(0.3), 'nuke',
  'The ultimate stone attack — may petrify the target.');

// ── LIGHT — precision and cleansing support ─────────────────────────────────
m('lichtblitz', 'Light Flash', 'light', 'damage', 'enemy', 26, 2, S1, deb('blind', 0.3, 0.35, 2), 'spam',
  'A blinding flash that may make the target miss.');
m('laeuterung', 'Purify', 'light', 'heal', 'ally', 0, 2, S1, { heal_pct: 0.15, cleanse: true }, 'cleanse',
  'Cleanses ONE ally (or itself) of every ailment and heals it a little.');
m('strahlenstoss', 'Ray Burst', 'light', 'damage', 'enemy', 50, 4, S1, dazzled(0.35), 'mid',
  'A searing ray that may dazzle the target (it misses far more often).');
m('prisma_strahl', 'Prism Beam', 'light', 'damage', 'enemy', 50, 4, S2, { extra_hit_chance: 0.6, extra_hit_same_target: false }, 'multi',
  'A beam that splits — it may strike another enemy too, and another.');
m('lichtaura', 'Radiant Aura', 'light', 'buff', 'allAllies', 0, 4, S2, buff('haste', 0.3, 2), 'team-buff',
  'Bathes the whole team in light: +30 % speed for two turns.');
m('sonnenzorn', "Sun's Wrath", 'light', 'damage', 'enemy', 125, 8, S3, dazzled(0.4), 'nuke',
  'The ultimate light attack — may dazzle the target.');

// ── SHADOW — debuffs: fear, weaken, blind, curse ────────────────────────────
m('schattenkralle', 'Shadow Claw', 'shadow', 'damage', 'enemy', 26, 2, S1, deb('attackDown', 0.3, 0.25, 2), 'spam',
  'A raking claw that may sap the target\'s attack.');
m('dunkelpuls', 'Dark Pulse', 'shadow', 'damage', 'enemy', 36, 3, S1, fear(0.5), 'status',
  'A pulse of dread that will often frighten the target.');
m('krallenserie', 'Claw Flurry', 'shadow', 'damage', 'enemy', 30, 4, S2, { extra_hit_chance: 0.6, extra_hit_same_target: true }, 'multi',
  'Rakes the target, and may rake it again — and again.');
m('finsternis', 'Darkness', 'shadow', 'damage', 'allEnemies', 0, 4, S2, deb('blind', 0.75, 0.35, 2), 'debuff',
  'No real hit — darkness that may blind EVERY enemy.');
m('fluch', 'Curse', 'shadow', 'damage', 'enemy', 0, 4, S2, deb('regression', 0.8, 0.25, 3), 'debuff',
  'No real hit — a curse that may weaken the target\'s attack, defense AND speed.');
m('nachtschwinge', 'Night Wing', 'shadow', 'damage', 'enemy', 115, 8, S3, { lifesteal_pct: 0.35 }, 'nuke',
  'The ultimate shadow attack — drinks 35 % of the damage back as HP.');

// ── LEGENDARY SIGNATURES (only their own species may learn them) ────────────
m('sonnenkrone', 'Solar Crown', 'light', 'buff', 'allAllies', 0, 4, S1,
  { ...buff('rage', 0.3, 2), cleanse: true, signature_species: 'solarion' }, 'signature',
  'Solarion crowns its team: every ally +30 % attack for two turns, all ailments cleared.');
m('lichtgericht', 'Judgement Light', 'light', 'damage', 'allEnemies', 40, 4, S1,
  { ...dazzled(0.4), signature_species: 'solarion' }, 'signature',
  'Solarion\'s judgement falls on EVERY enemy and may dazzle each.');
m('titanenwall', 'Titan Bulwark', 'stone', 'buff', 'allAllies', 0, 4, S1,
  { ...buff('armor', 0.6, 3), regen_value: 0.05, regen_turns: 3, signature_species: 'terraking' }, 'signature',
  'Terraking shelters its team: every ally +60 % defense and regenerates for three turns.');
m('urgewalt', 'Primal Quake', 'stone', 'damage', 'allEnemies', 40, 4, S1,
  { ...deb('regression', 0.5, 0.2, 2), signature_species: 'terraking' }, 'signature',
  'Terraking shakes the earth under EVERY enemy — may weaken all their stats.');

// ── Runde 2 (nach Messung after1) ───────────────────────────────────────────
// Befunde after1: (a) die 4-AP-"mid"-Moves waren pro AP SCHLECHTER als der
// typlose Attack (50P·STAB 1,5 / 4 AP = 18,75 < 40/2 = 20) → alle tot; die
// 8-AP-Nukes ebenso. (b) Priorität doppelt bezahlt (früherer Zug = auch früher
// AP) → Tackle 59 %, Ice Shard 81 % Zugsanteil (dominant). (c) Riders mit
// 25–35 % Chance und 2 Zügen bewegten kaum etwas (Δ < 3 Pp). (d) Team-Buffs
// und Team-Heals zu teuer (4–5 AP für 2 Züge Wirkung).
// Regel jetzt: STAB-Schaden pro AP ≥ 20 (Attack) für jeden getypten Schadens-
// move, Nukes ≈ 28/AP; Riders ≥ 50 % oder sicher; Buffs/Debuffs 3 Züge.
const R2 = {
  rempler: { power: 24 },
  biss: { power: 45, ...fear(0.5, 0.35, 3) },
  fokus_schlag: { power: 55, ...deb('defenseDown', 1.0, 0.45, 3) },
  einschuechterung: { ...deb('attackDown', 1.0, 0.3, 3) },
  panzerung: { ...buff('armor', 0.7, 3), regen_value: 0.05, regen_turns: 3,
    description: 'Braces the user: +70 % defense and regenerates for three turns.' },
  kraftakt: { power: 110 },
  anheizen: { ap_cost: 3, ...buff('rage', 0.3, 3),
    description: 'Rallies the whole team: +30 % attack for every ally for three turns.' },
  schlaflied: { ap_cost: 3, ...sleep(0.65) },
  funke: { power: 30, ...burn(0.3) },
  flammenstoss: { power: 60 },
  flammenpeitsche: { power: 55 },
  glutwelle: { power: 50, ap_cost: 5 },
  inferno: { power: 150 },
  eisspitze: { power: 20 },
  frostschlag: { power: 42 },
  frostnebel: { ap_cost: 2, ...deb('speedDown', 0.8, 0.4, 3) },
  gletschersturm: { power: 50, ap_cost: 5 },
  raureif: { ap_cost: 3, ...buff('armor', 0.6, 3),
    description: 'Coats the whole team in rime: +60 % defense for three turns.' },
  ewiger_frost: { power: 135, ...freeze(0.5) },
  rankenhieb: { power: 28, lifesteal_pct: 0.5,
    description: 'A lashing vine that drinks 50 % of the damage back as HP.' },
  giftsporen: { ap_cost: 2, ...poison(1.0, 0.07, 4),
    description: 'No real hit — spores that poison the target (it grows each turn).' },
  wurzelgriff: { power: 58 },
  blattsturm: { power: 50, ap_cost: 5, ...poison(0.35) },
  bluete: { ap_cost: 4, heal_pct: 0.15, regen_value: 0.07, regen_turns: 3 },
  gaia_zorn: { power: 155 },
  funkenschlag: { power: 30, ...para(0.25) },
  donnerkeil: { power: 60 },
  blitzserie: { power: 34 },
  gewittersturm: { ap_cost: 3, ...para(0.6) },
  blitzschlag_final: { power: 135 },
  spritzer: { power: 30, ...soaked(0.3) },
  quellwasser: { heal_pct: 0.35,
    description: 'Heals the ally worst off 35 % and washes away every ailment.' },
  flutwelle: { power: 50, ap_cost: 5 },
  gezeitenheil: { ap_cost: 4, heal_pct: 0.25,
    description: 'Heals the whole team 25 % and washes away every ailment.' },
  tsunami: { power: 140, ...deb('defenseDown', 0.7, 0.4, 3) },
  steinwurf: { power: 32 },
  erdstoss: { power: 40, ...deb('defenseDown', 1.0, 0.4, 3),
    description: 'A tremor that cracks the target\'s guard — it takes more damage for three turns.' },
  felsschlag: { power: 60, ...petrify(0.3) },
  felssturm: { power: 55 },
  steinwall: { ap_cost: 3, ...buff('armor', 0.7, 3),
    description: 'Raises a wall for the whole team: +70 % defense for three turns.' },
  gebirgszorn: { power: 140, ...petrify(0.35) },
  lichtblitz: { power: 30, ...deb('blind', 0.35, 0.35, 2) },
  laeuterung: { heal_pct: 0.2, regen_value: 0.05, regen_turns: 2,
    description: 'Cleanses the ally worst off of every ailment, heals it a little and keeps healing it.' },
  strahlenstoss: { power: 60 },
  prisma_strahl: { power: 55 },
  lichtaura: { ap_cost: 3, ...buff('haste', 0.35, 3),
    description: 'Bathes the whole team in light: +35 % speed for three turns.' },
  sonnenzorn: { power: 145 },
  schattenkralle: { ...deb('attackDown', 0.35, 0.25, 2) },
  dunkelpuls: { power: 40, ...fear(0.5, 0.35, 3) },
  krallenserie: { power: 32 },
  finsternis: { ap_cost: 3 },
  fluch: { ap_cost: 3, ...deb('regression', 1.0, 0.25, 3),
    description: 'No real hit — a curse that weakens the target\'s attack, defense AND speed.' },
  nachtschwinge: { power: 135 },
  sonnenkrone: { ap_cost: 3, ...buff('rage', 0.3, 3),
    description: 'Solarion crowns its team: every ally +30 % attack for three turns, all ailments cleared.' },
  lichtgericht: { power: 45 },
  titanenwall: { ap_cost: 3 },
  urgewalt: { power: 45, ...deb('regression', 0.6, 0.2, 2) },
};
// ── Runde 3 (nach after2 + Pfad-Probe + Echt-Spiel) ─────────────────────────
// Befunde after2: (a) Armor Up mit Regen (totalPower 114) und Focus Strike
// (109) standen in JEDEM jungen Wild-Moveset ("stärkste zuerst") und machten
// Pfad-Kämpfe 5/6/10/13 zu Dauerkämpfen (Sieg 100 → 73–88 %, Median-Aktionen
// ×2); live verlor ein Lv-2-Tidelord Kampf 1 gegen ein Lv-1-Umbros so.
// (b) Riders mit < 5 Pp: Expose, Armor, Haste, Frost, Paralyse, Soaked,
// Petrify, Blind — kleine Werte, kurze Dauer, dazu die eskalierende
// Heilchance (Dial statusCureChanceBase/Step 0,12/0,12 → 0,06/0,10, §4e).
// (c) Typen: Shadow 66 %, Lightning 40 %.
const R3 = {
  panzerung: { ...buff('armor', 0.5, 3), regen_value: 0, regen_turns: 0,
    description: 'Raises the user\'s own defense by half for three turns.' },
  wurzelgriff: { power: 52, lifesteal_pct: 0.4 },
  sonnenkrone: { ...buff('rage', 0.2, 3),
    description: 'Solarion crowns its team: every ally +20 % attack for three turns, all ailments cleared.' },
  lichtgericht: { power: 40 },
  regeneration: { ap_cost: 4, heal_pct: 0.1, regen_value: 0.07, regen_turns: 3,
    description: 'Heals a little now and keeps healing for three turns.' },
  fokus_schlag: { power: 50, ...deb('defenseDown', 1.0, 0.4, 2) },
  erdstoss: { ...deb('defenseDown', 1.0, 0.5, 3) },
  tsunami: { ...deb('defenseDown', 0.7, 0.5, 3) },
  raureif: { ...buff('armor', 0.8, 3),
    description: 'Coats the whole team in rime: +80 % defense for three turns.' },
  steinwall: { ...buff('armor', 0.8, 3),
    description: 'Raises a wall for the whole team: +80 % defense for three turns.' },
  titanenwall: { ...buff('armor', 0.8, 3),
    description: 'Terraking shelters its team: every ally +80 % defense and regenerates for three turns.' },
  zeitdruck: { ...buff('haste', 0.5, 3),
    description: 'Raises the user\'s own speed by half for three turns — more turns, more AP.' },
  aufladen: { ...buff('haste', 0.7, 2),
    description: 'Supercharges the user: +70 % speed for two turns.' },
  lichtaura: { ...buff('haste', 0.4, 3),
    description: 'Bathes the whole team in light: +40 % speed for three turns.' },
  eisspitze: { ...frost(0.2, 0.5, 2) },
  frostschlag: { ...frost(0.7, 0.5, 2) },
  gletschersturm: { ...frost(0.35, 0.5, 2) },
  funkenschlag: { power: 32, ...para(0.3, 0.35, 3) },
  donnerkeil: { power: 62, ...para(0.45, 0.35, 3) },
  blitzserie: { power: 36 },
  gewittersturm: { ...para(0.6, 0.35, 3) },
  spritzer: { ...soaked(0.35, 0.35, 3) },
  flutwelle: { ...soaked(0.4, 0.35, 3) },
  felsschlag: { ...petrify(0.35) },
  gebirgszorn: { ...petrify(0.4) },
  lichtblitz: { ...deb('blind', 0.5, 0.4, 2) },
  finsternis: { ...deb('blind', 0.8, 0.4, 3) },
  giftsporen: { ...poison(1.0, 0.08, 4) },
  funke: { power: 32, ...burn(0.35, 0.06, 3) },
  flammenstoss: { ...burn(0.6, 0.06, 3) },
  rankenhieb: { power: 30 },
  schattenkralle: { power: 24 },
  dunkelpuls: { power: 36, ...fear(0.4, 0.35, 3) },
};

// Ally-target moves go to the ally worst off (CombatEngine.neediestAlly).
R2.deckung = { description: 'Shields the ally worst off (or itself) for two turns — a spare AP well spent.' };
// ── Runde 4 (nach after3-Nutzung) ───────────────────────────────────────────
// Befunde after3: tot waren alle 8-AP-Ultimates (zwei Züge Ansparen für
// +25 % Schaden — in einem 1v1 auf Lv 50 vorbei, bevor sie feuern) und die
// Team-Moves Healing Tide / Rime Shell / Radiant Aura / Solar Crown (3–4 AP
// für ein Team, das in 3v3 meist schon zwei Treffer kassiert hat).
// Ice Shard 85–95 % Zugsanteil (Priorität + einzige 2-AP-Option des Typs).
// Ultimates jetzt 6 AP (Stufe 3 feuert sie alle 1,5 Züge), ≈ 29 STAB-P/AP.
const R4 = {
  inferno: { ap_cost: 6, power: 120 },
  ewiger_frost: { ap_cost: 6, power: 105 },
  gaia_zorn: { ap_cost: 6, power: 125 },
  blitzschlag_final: { ap_cost: 6, power: 105 },
  tsunami: { ap_cost: 6, power: 110 },
  gebirgszorn: { ap_cost: 6, power: 110 },
  sonnenzorn: { ap_cost: 6, power: 115 },
  nachtschwinge: { ap_cost: 6, power: 105 },
  gezeitenheil: { ap_cost: 3, heal_pct: 0.2,
    description: 'Heals the whole team 20 % and washes away every ailment.' },
  raureif: { ap_cost: 2, ...buff('armor', 0.6, 3),
    description: 'Coats the whole team in rime: +60 % defense for three turns.' },
  lichtaura: { ap_cost: 2, ...buff('haste', 0.35, 3),
    description: 'Bathes the whole team in light: +35 % speed for three turns.' },
  sonnenkrone: { ap_cost: 2 },
  eisspitze: { power: 18 },
};

// Applied in order: Runde 2, then 3, then 4 on top.
for (const mv of moves) {
  if (R2[mv.id]) Object.assign(mv, R2[mv.id]);
  if (R3[mv.id]) Object.assign(mv, R3[mv.id]);
  if (R4[mv.id]) Object.assign(mv, R4[mv.id]);
}

// ── Assemble full rows ──────────────────────────────────────────────────────
const blank = {
  description: '', priority: 0, heal_pct: 0, lifesteal_pct: 0,
  inflict_main: null, inflict_main_chance: 0, inflict_main_turns: 0, inflict_main_value: 0,
  inflict_debuff: null, inflict_debuff_chance: 0, inflict_debuff_turns: 0, inflict_debuff_value: 0,
  self_buff: null, self_buff_turns: 0, self_buff_value: 0,
  self_penalty_stat: null, self_penalty_mult: 1, self_penalty_turns: 1,
  regen_value: 0, regen_turns: 0, recoil_value: 0,
  extra_hit_chance: 0, extra_hit_same_target: false,
  cleanse: false, signature_species: null,
};
const rows = moves.map(({ role, ...mv }) => ({ ...blank, ...mv }));
const roles = Object.fromEntries(moves.map((mv) => [mv.id, mv.role]));

// Player-facing texts live in descriptions.js (2026-12-05). The game shows the
// first sentence only, cut at 64 characters, so that sentence must fit.
const DESC = require('./descriptions.js');
for (const r of rows) {
  if (!DESC[r.id]) throw new Error('no description for ' + r.id);
  r.description = DESC[r.id];
  const first = r.description.split(/[.!?](?:\s|$)/)[0] + '.';
  if (first.length > 64) throw new Error(r.id + ' first sentence is ' + first.length + ' chars: ' + first);
}
for (const id of Object.keys(DESC)) if (!rows.some((r) => r.id === id)) throw new Error('unknown id in descriptions.js: ' + id);

// Sanity: every move affordable at its unlock stage (4/6/8), unique ids.
const pool = [4, 6, 8];
const seen = new Set();
for (const r of rows) {
  if (seen.has(r.id)) throw new Error('dup ' + r.id);
  seen.add(r.id);
  if (r.ap_cost > pool[r.unlock_stage]) throw new Error(`${r.id} costs ${r.ap_cost} > pool ${pool[r.unlock_stage]}`);
}
const dropped = live.filter((r) => !seen.has(r.id)).map((r) => r.id);
if (dropped.length) throw new Error('live moves missing from design: ' + dropped.join(','));

fs.writeFileSync(path.join(__dirname, 'ability_defs_after.json'), JSON.stringify(rows, null, 1));
fs.writeFileSync(path.join(__dirname, 'roles.json'), JSON.stringify(roles, null, 1));

// ── SQL ─────────────────────────────────────────────────────────────────────
const cols = ['id', 'name', 'description', 'element', 'kind', 'target', 'power', 'ap_cost', 'priority', 'unlock_stage',
  'heal_pct', 'lifesteal_pct', 'inflict_main', 'inflict_main_chance', 'inflict_main_turns', 'inflict_main_value',
  'inflict_debuff', 'inflict_debuff_chance', 'inflict_debuff_turns', 'inflict_debuff_value',
  'self_buff', 'self_buff_turns', 'self_buff_value', 'self_penalty_stat', 'self_penalty_mult', 'self_penalty_turns',
  'regen_value', 'regen_turns', 'recoil_value', 'extra_hit_chance', 'extra_hit_same_target', 'cleanse', 'signature_species'];
const q = (v) => v === null || v === undefined ? 'null' : typeof v === 'string' ? `'${v.replace(/'/g, "''")}'` : typeof v === 'boolean' ? (v ? 'true' : 'false') : String(v);
const fmtOld = (o) => o ? `${o.power}P ${o.ap_cost}AP S${(o.unlock_stage || 0) + 1}${o.inflict_main ? ' ' + o.inflict_main + ' ' + o.inflict_main_chance : ''}${o.inflict_debuff ? ' ' + o.inflict_debuff + ' ' + o.inflict_debuff_chance : ''}${o.self_buff ? ' ' + o.self_buff : ''}${o.lifesteal_pct ? ' ls' + o.lifesteal_pct : ''}${o.extra_hit_chance ? ' extra' + o.extra_hit_chance : ''}` : 'NEU';

const blocks = { neutral: [], fire: [], ice: [], plant: [], lightning: [], water: [], stone: [], light: [], shadow: [] };
for (const r of rows) {
  const key = r.signature_species ? 'signature' : r.element;
  (blocks[key] ||= []).push(r);
}
let sql = `-- ═══════════════════════════════════════════════════════════════════════════
-- Kampf-Design 2026-12-05 (combat-designer) — alle Fähigkeiten neu ausbalanciert
--
-- VOM USER AUSZUFÜHREN (Supabase SQL-Editor). Idempotent, eine Transaktion.
-- Herleitung + Messungen: docs/balancing.md §4e, docs/qa/combat/2026-12-05/.
-- Generiert aus docs/qa/combat/2026-12-05/design.js (dort ändern, neu erzeugen).
--
-- Was diese Datei tut:
--  1. ability_defs: zwei neue Spalten (cleanse, signature_species) — der Code
--     liest beide tolerant (fehlen sie, ist es "kein Cleanse / keine Signatur").
--  2. ability_defs: ALLE ${rows.length} Fähigkeiten auf den neuen Stand (${rows.length - live.length} neu).
--     Jede trägt einen expliziten AP-Preis und ihre Entwicklungsstufe
--     (unlock_stage 0/1/2 = Stufe 1/2/3). Bisher stand live JEDE Fähigkeit auf
--     Stufe 1 → ein Spieler bekam die 8-AP-Ultimates für 4 AP (Stufen-Kappe)
--     und gewann damit 80–100 % der Duelle gegen Attack (Messung "before").
--  3. creatures: ausgerüstete Fähigkeiten, die die Stufe des Monsters noch
--     nicht erreicht hat, werden ABgelegt (bleiben gelernt) — sonst stünde ein
--     unbezahlbarer Knopf im Kampf.
-- ═══════════════════════════════════════════════════════════════════════════

begin;

alter table public.ability_defs add column if not exists cleanse boolean not null default false;
alter table public.ability_defs add column if not exists signature_species text;

`;
const order = ['neutral', 'fire', 'ice', 'plant', 'lightning', 'water', 'stone', 'light', 'shadow', 'signature'];
for (const k of order) {
  const list = blocks[k] || [];
  if (!list.length) continue;
  sql += `-- ── ${k.toUpperCase()} ${'─'.repeat(60 - k.length)}\n`;
  for (const r of list) {
    sql += `-- ${r.id} (${roles[r.id]}): vorher ${fmtOld(byId[r.id])} → jetzt ${r.power}P ${r.ap_cost}AP Stufe ${r.unlock_stage + 1}\n`;
  }
  sql += `insert into public.ability_defs (${cols.join(', ')}) values\n`;
  sql += list.map((r) => '  (' + cols.map((c) => q(r[c])).join(', ') + ')').join(',\n');
  sql += `\non conflict (id) do update set\n` + cols.filter((c) => c !== 'id').map((c) => `  ${c} = excluded.${c}`).join(',\n') + ';\n\n';
}
sql += `-- ── Ausgerüstete Fähigkeiten über der eigenen Stufe ablegen ───────────────
-- (creatures.equipped_ability_ids ist jsonb, creatures.stage integer — live
-- geprüft 2026-12-05.)
update public.creatures c
set equipped_ability_ids = coalesce((
  select jsonb_agg(e.id order by e.ord)
  from jsonb_array_elements_text(c.equipped_ability_ids) with ordinality as e(id, ord)
  left join public.ability_defs a on a.id = e.id
  where a.id is null or a.unlock_stage <= c.stage
), '[]'::jsonb)
where exists (
  select 1 from jsonb_array_elements_text(c.equipped_ability_ids) as e(id)
  join public.ability_defs a on a.id = e.id
  where a.unlock_stage > c.stage
);

commit;

-- Kontrolle: Stufe, Preis, Rolle auf einen Blick.
select unlock_stage + 1 as stufe, element, id, name, power, ap_cost, priority,
       coalesce(inflict_main, inflict_debuff, self_buff, '') as effekt, cleanse, signature_species
from public.ability_defs order by element, unlock_stage, ap_cost, id;
`;
fs.writeFileSync(path.join(__dirname, '../../../../supabase/balance_kampf_2026-12-05.sql'), sql);
console.log('moves', rows.length, 'new', rows.length - live.length);
