-- ═══════════════════════════════════════════════════════════════════════════
-- Kampf-Design 2026-12-05 (combat-designer) — alle Fähigkeiten neu ausbalanciert
--
-- VOM USER AUSZUFÜHREN (Supabase SQL-Editor). Idempotent, eine Transaktion.
-- Herleitung + Messungen: docs/balancing.md §4e, docs/qa/combat/2026-12-05/.
-- Generiert aus docs/qa/combat/2026-12-05/design.js (dort ändern, neu erzeugen).
--
-- Was diese Datei tut:
--  1. ability_defs: zwei neue Spalten (cleanse, signature_species) — der Code
--     liest beide tolerant (fehlen sie, ist es "kein Cleanse / keine Signatur").
--  2. ability_defs: ALLE 69 Fähigkeiten auf den neuen Stand (18 neu).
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

-- ── NEUTRAL ─────────────────────────────────────────────────────
-- attack (basis): vorher 40P 2AP S1 → jetzt 40P 2AP Stufe 1
-- rempler (opener): vorher 40P 3AP S1 → jetzt 24P 2AP Stufe 1
-- biss (status): vorher 76P 6AP S1 → jetzt 45P 3AP Stufe 1
-- fokus_schlag (debuff): vorher 77P 6AP S1 → jetzt 50P 4AP Stufe 1
-- einschuechterung (debuff): vorher 0P 0AP S1 attackDown 0.6 → jetzt 0P 2AP Stufe 1
-- stolperfalle (filler): vorher 0P 0AP S1 speedDown 0.6 → jetzt 0P 1AP Stufe 1
-- kampfrausch (buff): vorher 10P 2AP S1 rage → jetzt 0P 2AP Stufe 1
-- panzerung (buff): vorher 37P 2AP S1 armor → jetzt 0P 2AP Stufe 1
-- zeitdruck (buff): vorher 10P 2AP S1 haste → jetzt 0P 2AP Stufe 1
-- spurt (filler): vorher 10P 0AP S1 haste → jetzt 0P 1AP Stufe 1
-- deckung (filler): vorher 10P 0AP S1 armor → jetzt 0P 1AP Stufe 1
-- regeneration (regen): vorher 0P 5AP S1 → jetzt 0P 4AP Stufe 1
-- kraftakt (nuke): vorher 89P 7AP S1 → jetzt 110P 5AP Stufe 2
-- aderlass (drain): vorher 80P 8AP S1 ls0.3 → jetzt 60P 4AP Stufe 2
-- anheizen (team-buff): vorher 10P 0AP S1 rage → jetzt 0P 3AP Stufe 2
-- schlaflied (status): vorher NEU → jetzt 0P 3AP Stufe 2
-- verwirrung (status): vorher NEU → jetzt 0P 3AP Stufe 2
insert into public.ability_defs (id, name, description, element, kind, target, power, ap_cost, priority, unlock_stage, heal_pct, lifesteal_pct, inflict_main, inflict_main_chance, inflict_main_turns, inflict_main_value, inflict_debuff, inflict_debuff_chance, inflict_debuff_turns, inflict_debuff_value, self_buff, self_buff_turns, self_buff_value, self_penalty_stat, self_penalty_mult, self_penalty_turns, regen_value, regen_turns, recoil_value, extra_hit_chance, extra_hit_same_target, cleanse, signature_species) values
  ('attack', 'Attack', 'A basic, typeless hit every monster can throw — no species has to learn it.', 'neutral', 'damage', 'enemy', 40, 2, 0, 0, 0, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('rempler', 'Tackle', 'A quick shove: weaker than Attack, but the next turn comes sooner.', 'neutral', 'damage', 'enemy', 24, 2, 1, 0, 0, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('biss', 'Bite', 'A savage bite that may frighten the target into losing turns.', 'neutral', 'damage', 'enemy', 45, 3, 0, 0, 0, 0, 'fear', 0.5, 3, 0.35, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('fokus_schlag', 'Focus Strike', 'A precise blow at a weak spot — the target always takes more damage for a while.', 'neutral', 'damage', 'enemy', 50, 4, 0, 0, 0, 0, null, 0, 0, 0, 'defenseDown', 1, 2, 0.4, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('einschuechterung', 'Intimidate', 'No real hit — a roar that may weaken EVERY enemy''s attack.', 'neutral', 'damage', 'allEnemies', 0, 2, 0, 0, 0, 0, null, 0, 0, 0, 'attackDown', 1, 3, 0.3, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('stolperfalle', 'Trip', 'No real hit — a snag that slows the target. Costs only 1 AP.', 'neutral', 'damage', 'enemy', 0, 1, 0, 0, 0, 0, null, 0, 0, 0, 'speedDown', 0.9, 2, 0.35, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('kampfrausch', 'Battle Rage', 'Raises the user''s own attack for three turns.', 'neutral', 'buff', 'self', 0, 2, 0, 0, 0, 0, null, 0, 0, 0, null, 0, 0, 0, 'rage', 3, 0.35, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('panzerung', 'Armor Up', 'Raises the user''s own defense by half for three turns.', 'neutral', 'buff', 'self', 0, 2, 0, 0, 0, 0, null, 0, 0, 0, null, 0, 0, 0, 'armor', 3, 0.5, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('zeitdruck', 'Haste', 'Raises the user''s own speed by half for three turns — more turns, more AP.', 'neutral', 'buff', 'self', 0, 2, 0, 0, 0, 0, null, 0, 0, 0, null, 0, 0, 0, 'haste', 3, 0.5, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('spurt', 'Quick Sprint', 'A short burst of speed for a spare AP.', 'neutral', 'buff', 'self', 0, 1, 0, 0, 0, 0, null, 0, 0, 0, null, 0, 0, 0, 'haste', 2, 0.25, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('deckung', 'Guard', 'Shields the ally worst off (or itself) for two turns — a spare AP well spent.', 'neutral', 'buff', 'ally', 0, 1, 0, 0, 0, 0, null, 0, 0, 0, null, 0, 0, 0, 'armor', 2, 0.8, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('regeneration', 'Regeneration', 'Heals a little now and keeps healing for three turns.', 'neutral', 'heal', 'self', 0, 4, 0, 0, 0.1, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0.07, 3, 0, 0, false, false, null),
  ('kraftakt', 'Power Surge', 'A huge typeless blow — leaves the user open (−30 % defense) for two turns.', 'neutral', 'damage', 'enemy', 110, 5, 0, 1, 0, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, 'defense', 0.7, 2, 0, 0, 0, 0, false, false, null),
  ('aderlass', 'Bloodletting', 'Tears into the target and drinks 60 % of the damage back as HP.', 'neutral', 'damage', 'enemy', 60, 4, 0, 1, 0, 0.6, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('anheizen', 'War Cry', 'Rallies the whole team: +30 % attack for every ally for three turns.', 'neutral', 'buff', 'allAllies', 0, 3, 0, 1, 0, 0, null, 0, 0, 0, null, 0, 0, 0, 'rage', 3, 0.3, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('schlaflied', 'Lullaby', 'No real hit — a song that may put the target to sleep.', 'neutral', 'damage', 'enemy', 0, 3, 0, 1, 0, 0, 'sleep', 0.65, 2, 0.85, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('verwirrung', 'Confuse Ray', 'No real hit — a flicker that may confuse the target into hitting itself.', 'neutral', 'damage', 'enemy', 0, 3, 0, 1, 0, 0, 'confusion', 0.7, 3, 0.4, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null)
on conflict (id) do update set
  name = excluded.name,
  description = excluded.description,
  element = excluded.element,
  kind = excluded.kind,
  target = excluded.target,
  power = excluded.power,
  ap_cost = excluded.ap_cost,
  priority = excluded.priority,
  unlock_stage = excluded.unlock_stage,
  heal_pct = excluded.heal_pct,
  lifesteal_pct = excluded.lifesteal_pct,
  inflict_main = excluded.inflict_main,
  inflict_main_chance = excluded.inflict_main_chance,
  inflict_main_turns = excluded.inflict_main_turns,
  inflict_main_value = excluded.inflict_main_value,
  inflict_debuff = excluded.inflict_debuff,
  inflict_debuff_chance = excluded.inflict_debuff_chance,
  inflict_debuff_turns = excluded.inflict_debuff_turns,
  inflict_debuff_value = excluded.inflict_debuff_value,
  self_buff = excluded.self_buff,
  self_buff_turns = excluded.self_buff_turns,
  self_buff_value = excluded.self_buff_value,
  self_penalty_stat = excluded.self_penalty_stat,
  self_penalty_mult = excluded.self_penalty_mult,
  self_penalty_turns = excluded.self_penalty_turns,
  regen_value = excluded.regen_value,
  regen_turns = excluded.regen_turns,
  recoil_value = excluded.recoil_value,
  extra_hit_chance = excluded.extra_hit_chance,
  extra_hit_same_target = excluded.extra_hit_same_target,
  cleanse = excluded.cleanse,
  signature_species = excluded.signature_species;

-- ── FIRE ────────────────────────────────────────────────────────
-- funke (spam): vorher 22P 2AP S1 burn 0.1 → jetzt 32P 2AP Stufe 1
-- glutherz (buff): vorher NEU → jetzt 0P 1AP Stufe 1
-- flammenstoss (mid): vorher 51P 4AP S1 burn 0.15 → jetzt 60P 4AP Stufe 1
-- flammenpeitsche (multi): vorher 55P 0AP S2 extra0.5 → jetzt 55P 4AP Stufe 2
-- glutwelle (aoe): vorher 95P 8AP S1 burn 0.2 attackDown 0.3 → jetzt 50P 5AP Stufe 2
-- inferno (nuke): vorher 95P 8AP S1 burn 0.3 → jetzt 120P 6AP Stufe 3
insert into public.ability_defs (id, name, description, element, kind, target, power, ap_cost, priority, unlock_stage, heal_pct, lifesteal_pct, inflict_main, inflict_main_chance, inflict_main_turns, inflict_main_value, inflict_debuff, inflict_debuff_chance, inflict_debuff_turns, inflict_debuff_value, self_buff, self_buff_turns, self_buff_value, self_penalty_stat, self_penalty_mult, self_penalty_turns, regen_value, regen_turns, recoil_value, extra_hit_chance, extra_hit_same_target, cleanse, signature_species) values
  ('funke', 'Spark', 'A cheap fire hit that may set the target burning.', 'fire', 'damage', 'enemy', 32, 2, 0, 0, 0, 0, 'burn', 0.35, 3, 0.06, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('glutherz', 'Kindle', 'Stokes the user''s fire: +40 % attack, but −20 % defense, for two turns. 1 AP.', 'fire', 'buff', 'self', 0, 1, 0, 0, 0, 0, null, 0, 0, 0, null, 0, 0, 0, 'rage', 2, 0.4, 'defense', 0.8, 2, 0, 0, 0, 0, false, false, null),
  ('flammenstoss', 'Flame Burst', 'A strong fire hit with a good chance to burn.', 'fire', 'damage', 'enemy', 60, 4, 0, 0, 0, 0, 'burn', 0.6, 3, 0.06, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('flammenpeitsche', 'Flame Lash', 'A whip of fire that may lash on to another enemy, and another.', 'fire', 'damage', 'enemy', 55, 4, 0, 1, 0, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0.6, false, false, null),
  ('glutwelle', 'Ember Wave', 'Scorches EVERY enemy, with a chance to burn each.', 'fire', 'damage', 'allEnemies', 50, 5, 0, 1, 0, 0, 'burn', 0.3, 3, 0.05, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('inferno', 'Inferno', 'The ultimate fire attack — burns often, and singes the user a little.', 'fire', 'damage', 'enemy', 120, 6, 0, 2, 0, 0, 'burn', 0.5, 3, 0.05, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0.1, 0, false, false, null)
on conflict (id) do update set
  name = excluded.name,
  description = excluded.description,
  element = excluded.element,
  kind = excluded.kind,
  target = excluded.target,
  power = excluded.power,
  ap_cost = excluded.ap_cost,
  priority = excluded.priority,
  unlock_stage = excluded.unlock_stage,
  heal_pct = excluded.heal_pct,
  lifesteal_pct = excluded.lifesteal_pct,
  inflict_main = excluded.inflict_main,
  inflict_main_chance = excluded.inflict_main_chance,
  inflict_main_turns = excluded.inflict_main_turns,
  inflict_main_value = excluded.inflict_main_value,
  inflict_debuff = excluded.inflict_debuff,
  inflict_debuff_chance = excluded.inflict_debuff_chance,
  inflict_debuff_turns = excluded.inflict_debuff_turns,
  inflict_debuff_value = excluded.inflict_debuff_value,
  self_buff = excluded.self_buff,
  self_buff_turns = excluded.self_buff_turns,
  self_buff_value = excluded.self_buff_value,
  self_penalty_stat = excluded.self_penalty_stat,
  self_penalty_mult = excluded.self_penalty_mult,
  self_penalty_turns = excluded.self_penalty_turns,
  regen_value = excluded.regen_value,
  regen_turns = excluded.regen_turns,
  recoil_value = excluded.recoil_value,
  extra_hit_chance = excluded.extra_hit_chance,
  extra_hit_same_target = excluded.extra_hit_same_target,
  cleanse = excluded.cleanse,
  signature_species = excluded.signature_species;

-- ── ICE ─────────────────────────────────────────────────────────
-- eisspitze (opener): vorher 24P 2AP S1 frost 0.1 → jetzt 18P 2AP Stufe 1
-- frostschlag (status): vorher 52P 4AP S1 frost 0.15 → jetzt 42P 3AP Stufe 1
-- frostnebel (debuff): vorher NEU → jetzt 0P 2AP Stufe 1
-- gletschersturm (aoe): vorher 95P 8AP S1 frost 0.2 speedDown 0.3 → jetzt 50P 5AP Stufe 2
-- raureif (team-buff): vorher NEU → jetzt 0P 2AP Stufe 2
-- ewiger_frost (nuke): vorher 98P 8AP S1 frost 0.3 → jetzt 105P 6AP Stufe 3
insert into public.ability_defs (id, name, description, element, kind, target, power, ap_cost, priority, unlock_stage, heal_pct, lifesteal_pct, inflict_main, inflict_main_chance, inflict_main_turns, inflict_main_value, inflict_debuff, inflict_debuff_chance, inflict_debuff_turns, inflict_debuff_value, self_buff, self_buff_turns, self_buff_value, self_penalty_stat, self_penalty_mult, self_penalty_turns, regen_value, regen_turns, recoil_value, extra_hit_chance, extra_hit_same_target, cleanse, signature_species) values
  ('eisspitze', 'Ice Shard', 'A quick shard of ice: the next turn comes sooner. May frost.', 'ice', 'damage', 'enemy', 18, 2, 1, 0, 0, 0, 'frost', 0.2, 2, 0.5, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('frostschlag', 'Frost Strike', 'An icy blow that will often frost the target (slower, may lose turns).', 'ice', 'damage', 'enemy', 42, 3, 0, 0, 0, 0, 'frost', 0.7, 2, 0.5, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('frostnebel', 'Freezing Fog', 'No real hit — a fog that may slow EVERY enemy.', 'ice', 'damage', 'allEnemies', 0, 2, 0, 0, 0, 0, null, 0, 0, 0, 'speedDown', 0.8, 3, 0.4, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('gletschersturm', 'Glacier Storm', 'Batters EVERY enemy with ice, with a chance to frost each.', 'ice', 'damage', 'allEnemies', 50, 5, 0, 1, 0, 0, 'frost', 0.35, 2, 0.5, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('raureif', 'Rime Shell', 'Coats the whole team in rime: +60 % defense for three turns.', 'ice', 'buff', 'allAllies', 0, 2, 0, 1, 0, 0, null, 0, 0, 0, null, 0, 0, 0, 'armor', 3, 0.6, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('ewiger_frost', 'Eternal Frost', 'The ultimate ice attack — may freeze the target nearly solid.', 'ice', 'damage', 'enemy', 105, 6, 0, 2, 0, 0, 'freeze', 0.5, 2, 0.7, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null)
on conflict (id) do update set
  name = excluded.name,
  description = excluded.description,
  element = excluded.element,
  kind = excluded.kind,
  target = excluded.target,
  power = excluded.power,
  ap_cost = excluded.ap_cost,
  priority = excluded.priority,
  unlock_stage = excluded.unlock_stage,
  heal_pct = excluded.heal_pct,
  lifesteal_pct = excluded.lifesteal_pct,
  inflict_main = excluded.inflict_main,
  inflict_main_chance = excluded.inflict_main_chance,
  inflict_main_turns = excluded.inflict_main_turns,
  inflict_main_value = excluded.inflict_main_value,
  inflict_debuff = excluded.inflict_debuff,
  inflict_debuff_chance = excluded.inflict_debuff_chance,
  inflict_debuff_turns = excluded.inflict_debuff_turns,
  inflict_debuff_value = excluded.inflict_debuff_value,
  self_buff = excluded.self_buff,
  self_buff_turns = excluded.self_buff_turns,
  self_buff_value = excluded.self_buff_value,
  self_penalty_stat = excluded.self_penalty_stat,
  self_penalty_mult = excluded.self_penalty_mult,
  self_penalty_turns = excluded.self_penalty_turns,
  regen_value = excluded.regen_value,
  regen_turns = excluded.regen_turns,
  recoil_value = excluded.recoil_value,
  extra_hit_chance = excluded.extra_hit_chance,
  extra_hit_same_target = excluded.extra_hit_same_target,
  cleanse = excluded.cleanse,
  signature_species = excluded.signature_species;

-- ── PLANT ───────────────────────────────────────────────────────
-- rankenhieb (spam): vorher 100P 8AP S1 → jetzt 30P 2AP Stufe 1
-- giftsporen (status): vorher NEU → jetzt 0P 2AP Stufe 1
-- wurzelgriff (drain): vorher 85P 8AP S1 ls0.25 → jetzt 52P 4AP Stufe 1
-- blattsturm (aoe): vorher 100P 8AP S1 speedDown 0.3 → jetzt 50P 5AP Stufe 2
-- bluete (team-heal): vorher NEU → jetzt 0P 4AP Stufe 2
-- gaia_zorn (nuke): vorher 115P 8AP S1 → jetzt 125P 6AP Stufe 3
insert into public.ability_defs (id, name, description, element, kind, target, power, ap_cost, priority, unlock_stage, heal_pct, lifesteal_pct, inflict_main, inflict_main_chance, inflict_main_turns, inflict_main_value, inflict_debuff, inflict_debuff_chance, inflict_debuff_turns, inflict_debuff_value, self_buff, self_buff_turns, self_buff_value, self_penalty_stat, self_penalty_mult, self_penalty_turns, regen_value, regen_turns, recoil_value, extra_hit_chance, extra_hit_same_target, cleanse, signature_species) values
  ('rankenhieb', 'Vine Strike', 'A lashing vine that drinks 50 % of the damage back as HP.', 'plant', 'damage', 'enemy', 30, 2, 0, 0, 0, 0.5, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('giftsporen', 'Poison Spores', 'No real hit — spores that poison the target (it grows each turn).', 'plant', 'damage', 'enemy', 0, 2, 0, 0, 0, 0, 'poison', 1, 4, 0.08, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('wurzelgriff', 'Root Grip', 'Roots grip and drain the target — heals the user, may slow the target.', 'plant', 'damage', 'enemy', 52, 4, 0, 0, 0, 0.4, null, 0, 0, 0, 'speedDown', 0.5, 2, 0.3, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('blattsturm', 'Leaf Storm', 'A storm of razor leaves on EVERY enemy, with a chance to poison each.', 'plant', 'damage', 'allEnemies', 50, 5, 0, 1, 0, 0, 'poison', 0.35, 4, 0.06, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('bluete', 'Bloom', 'The whole team blossoms: heals a little now and more each turn.', 'plant', 'heal', 'allAllies', 0, 4, 0, 1, 0.15, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0.07, 3, 0, 0, false, false, null),
  ('gaia_zorn', 'Gaia''s Wrath', 'The ultimate plant attack — slows the user for a turn.', 'plant', 'damage', 'enemy', 125, 6, 0, 2, 0, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, 'speed', 0.7, 1, 0, 0, 0, 0, false, false, null)
on conflict (id) do update set
  name = excluded.name,
  description = excluded.description,
  element = excluded.element,
  kind = excluded.kind,
  target = excluded.target,
  power = excluded.power,
  ap_cost = excluded.ap_cost,
  priority = excluded.priority,
  unlock_stage = excluded.unlock_stage,
  heal_pct = excluded.heal_pct,
  lifesteal_pct = excluded.lifesteal_pct,
  inflict_main = excluded.inflict_main,
  inflict_main_chance = excluded.inflict_main_chance,
  inflict_main_turns = excluded.inflict_main_turns,
  inflict_main_value = excluded.inflict_main_value,
  inflict_debuff = excluded.inflict_debuff,
  inflict_debuff_chance = excluded.inflict_debuff_chance,
  inflict_debuff_turns = excluded.inflict_debuff_turns,
  inflict_debuff_value = excluded.inflict_debuff_value,
  self_buff = excluded.self_buff,
  self_buff_turns = excluded.self_buff_turns,
  self_buff_value = excluded.self_buff_value,
  self_penalty_stat = excluded.self_penalty_stat,
  self_penalty_mult = excluded.self_penalty_mult,
  self_penalty_turns = excluded.self_penalty_turns,
  regen_value = excluded.regen_value,
  regen_turns = excluded.regen_turns,
  recoil_value = excluded.recoil_value,
  extra_hit_chance = excluded.extra_hit_chance,
  extra_hit_same_target = excluded.extra_hit_same_target,
  cleanse = excluded.cleanse,
  signature_species = excluded.signature_species;

-- ── LIGHTNING ───────────────────────────────────────────────────
-- funkenschlag (spam): vorher 24P 2AP S1 → jetzt 32P 2AP Stufe 1
-- aufladen (buff): vorher NEU → jetzt 0P 2AP Stufe 1
-- donnerkeil (mid): vorher 55P 4AP S1 → jetzt 62P 4AP Stufe 1
-- blitzserie (multi): vorher 35P 0AP S2 extra0.55 → jetzt 36P 4AP Stufe 2
-- gewittersturm (status): vorher 95P 8AP S1 attackDown 0.3 → jetzt 0P 3AP Stufe 2
-- blitzschlag_final (nuke): vorher 100P 8AP S1 → jetzt 105P 6AP Stufe 3
insert into public.ability_defs (id, name, description, element, kind, target, power, ap_cost, priority, unlock_stage, heal_pct, lifesteal_pct, inflict_main, inflict_main_chance, inflict_main_turns, inflict_main_value, inflict_debuff, inflict_debuff_chance, inflict_debuff_turns, inflict_debuff_value, self_buff, self_buff_turns, self_buff_value, self_penalty_stat, self_penalty_mult, self_penalty_turns, regen_value, regen_turns, recoil_value, extra_hit_chance, extra_hit_same_target, cleanse, signature_species) values
  ('funkenschlag', 'Spark Strike', 'A crackling jab that may paralyse the target.', 'lightning', 'damage', 'enemy', 32, 2, 0, 0, 0, 0, 'paralysis', 0.3, 3, 0.35, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('aufladen', 'Overcharge', 'Supercharges the user: +70 % speed for two turns.', 'lightning', 'buff', 'self', 0, 2, 0, 0, 0, 0, null, 0, 0, 0, null, 0, 0, 0, 'haste', 2, 0.7, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('donnerkeil', 'Thunderbolt', 'A strong bolt with a fair chance to paralyse.', 'lightning', 'damage', 'enemy', 62, 4, 0, 0, 0, 0, 'paralysis', 0.45, 3, 0.35, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('blitzserie', 'Lightning Barrage', 'Strikes, and may strike the same target again — and again.', 'lightning', 'damage', 'enemy', 36, 4, 0, 1, 0, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0.6, true, false, null),
  ('gewittersturm', 'Storm Surge', 'No real hit — a static field that may paralyse EVERY enemy.', 'lightning', 'damage', 'allEnemies', 0, 3, 0, 1, 0, 0, 'paralysis', 0.6, 3, 0.35, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('blitzschlag_final', 'Judgement Bolt', 'The ultimate lightning attack — and the next turn comes sooner.', 'lightning', 'damage', 'enemy', 105, 6, 1, 2, 0, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null)
on conflict (id) do update set
  name = excluded.name,
  description = excluded.description,
  element = excluded.element,
  kind = excluded.kind,
  target = excluded.target,
  power = excluded.power,
  ap_cost = excluded.ap_cost,
  priority = excluded.priority,
  unlock_stage = excluded.unlock_stage,
  heal_pct = excluded.heal_pct,
  lifesteal_pct = excluded.lifesteal_pct,
  inflict_main = excluded.inflict_main,
  inflict_main_chance = excluded.inflict_main_chance,
  inflict_main_turns = excluded.inflict_main_turns,
  inflict_main_value = excluded.inflict_main_value,
  inflict_debuff = excluded.inflict_debuff,
  inflict_debuff_chance = excluded.inflict_debuff_chance,
  inflict_debuff_turns = excluded.inflict_debuff_turns,
  inflict_debuff_value = excluded.inflict_debuff_value,
  self_buff = excluded.self_buff,
  self_buff_turns = excluded.self_buff_turns,
  self_buff_value = excluded.self_buff_value,
  self_penalty_stat = excluded.self_penalty_stat,
  self_penalty_mult = excluded.self_penalty_mult,
  self_penalty_turns = excluded.self_penalty_turns,
  regen_value = excluded.regen_value,
  regen_turns = excluded.regen_turns,
  recoil_value = excluded.recoil_value,
  extra_hit_chance = excluded.extra_hit_chance,
  extra_hit_same_target = excluded.extra_hit_same_target,
  cleanse = excluded.cleanse,
  signature_species = excluded.signature_species;

-- ── WATER ───────────────────────────────────────────────────────
-- spritzer (spam): vorher 100P 8AP S1 → jetzt 30P 2AP Stufe 1
-- aquastrahl (opener): vorher 85P 8AP S1 → jetzt 36P 3AP Stufe 1
-- quellwasser (heal): vorher NEU → jetzt 0P 3AP Stufe 1
-- flutwelle (aoe): vorher 77P 6AP S1 → jetzt 50P 5AP Stufe 2
-- gezeitenheil (team-heal): vorher NEU → jetzt 0P 3AP Stufe 2
-- tsunami (nuke): vorher 80P 8AP S1 defenseDown 0.3 → jetzt 110P 6AP Stufe 3
insert into public.ability_defs (id, name, description, element, kind, target, power, ap_cost, priority, unlock_stage, heal_pct, lifesteal_pct, inflict_main, inflict_main_chance, inflict_main_turns, inflict_main_value, inflict_debuff, inflict_debuff_chance, inflict_debuff_turns, inflict_debuff_value, self_buff, self_buff_turns, self_buff_value, self_penalty_stat, self_penalty_mult, self_penalty_turns, regen_value, regen_turns, recoil_value, extra_hit_chance, extra_hit_same_target, cleanse, signature_species) values
  ('spritzer', 'Splash', 'A cheap splash that may soak the target (it hits softer).', 'water', 'damage', 'enemy', 30, 2, 0, 0, 0, 0, 'soaked', 0.35, 3, 0.35, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('aquastrahl', 'Aqua Beam', 'A fast jet of water: the next turn comes sooner.', 'water', 'damage', 'enemy', 36, 3, 1, 0, 0, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('quellwasser', 'Spring Water', 'Heals the ally worst off 35 % and washes away every ailment.', 'water', 'heal', 'ally', 0, 3, 0, 0, 0.35, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, true, null),
  ('flutwelle', 'Tidal Wave', 'Floods EVERY enemy, with a chance to soak each.', 'water', 'damage', 'allEnemies', 50, 5, 0, 1, 0, 0, 'soaked', 0.4, 3, 0.35, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('gezeitenheil', 'Healing Tide', 'Heals the whole team 20 % and washes away every ailment.', 'water', 'heal', 'allAllies', 0, 3, 0, 1, 0.2, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, true, null),
  ('tsunami', 'Tsunami', 'The ultimate water attack — may leave the target exposed.', 'water', 'damage', 'enemy', 110, 6, 0, 2, 0, 0, null, 0, 0, 0, 'defenseDown', 0.7, 3, 0.5, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null)
on conflict (id) do update set
  name = excluded.name,
  description = excluded.description,
  element = excluded.element,
  kind = excluded.kind,
  target = excluded.target,
  power = excluded.power,
  ap_cost = excluded.ap_cost,
  priority = excluded.priority,
  unlock_stage = excluded.unlock_stage,
  heal_pct = excluded.heal_pct,
  lifesteal_pct = excluded.lifesteal_pct,
  inflict_main = excluded.inflict_main,
  inflict_main_chance = excluded.inflict_main_chance,
  inflict_main_turns = excluded.inflict_main_turns,
  inflict_main_value = excluded.inflict_main_value,
  inflict_debuff = excluded.inflict_debuff,
  inflict_debuff_chance = excluded.inflict_debuff_chance,
  inflict_debuff_turns = excluded.inflict_debuff_turns,
  inflict_debuff_value = excluded.inflict_debuff_value,
  self_buff = excluded.self_buff,
  self_buff_turns = excluded.self_buff_turns,
  self_buff_value = excluded.self_buff_value,
  self_penalty_stat = excluded.self_penalty_stat,
  self_penalty_mult = excluded.self_penalty_mult,
  self_penalty_turns = excluded.self_penalty_turns,
  regen_value = excluded.regen_value,
  regen_turns = excluded.regen_turns,
  recoil_value = excluded.recoil_value,
  extra_hit_chance = excluded.extra_hit_chance,
  extra_hit_same_target = excluded.extra_hit_same_target,
  cleanse = excluded.cleanse,
  signature_species = excluded.signature_species;

-- ── STONE ───────────────────────────────────────────────────────
-- steinwurf (spam): vorher 24P 2AP S1 → jetzt 32P 2AP Stufe 1
-- erdstoss (debuff): vorher 95P 8AP S1 defenseDown 0.3 → jetzt 40P 3AP Stufe 1
-- felsschlag (mid): vorher 55P 4AP S1 → jetzt 60P 4AP Stufe 1
-- felssturm (multi): vorher 55P 0AP S2 extra0.5 → jetzt 55P 4AP Stufe 2
-- steinwall (team-buff): vorher NEU → jetzt 0P 3AP Stufe 2
-- gebirgszorn (nuke): vorher 100P 8AP S1 → jetzt 110P 6AP Stufe 3
insert into public.ability_defs (id, name, description, element, kind, target, power, ap_cost, priority, unlock_stage, heal_pct, lifesteal_pct, inflict_main, inflict_main_chance, inflict_main_turns, inflict_main_value, inflict_debuff, inflict_debuff_chance, inflict_debuff_turns, inflict_debuff_value, self_buff, self_buff_turns, self_buff_value, self_penalty_stat, self_penalty_mult, self_penalty_turns, regen_value, regen_turns, recoil_value, extra_hit_chance, extra_hit_same_target, cleanse, signature_species) values
  ('steinwurf', 'Rock Throw', 'A thrown rock — plain, cheap, reliable.', 'stone', 'damage', 'enemy', 32, 2, 0, 0, 0, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('erdstoss', 'Earth Shock', 'A tremor that cracks the target''s guard — it takes more damage for three turns.', 'stone', 'damage', 'enemy', 40, 3, 0, 0, 0, 0, null, 0, 0, 0, 'defenseDown', 1, 3, 0.5, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('felsschlag', 'Boulder Strike', 'A crushing boulder that may petrify the target.', 'stone', 'damage', 'enemy', 60, 4, 0, 0, 0, 0, 'petrify', 0.35, 2, 0.65, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('felssturm', 'Rockslide', 'A rockslide that may bury another enemy too, and another.', 'stone', 'damage', 'enemy', 55, 4, 0, 1, 0, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0.6, false, false, null),
  ('steinwall', 'Stone Wall', 'Raises a wall for the whole team: +80 % defense for three turns.', 'stone', 'buff', 'allAllies', 0, 3, 0, 1, 0, 0, null, 0, 0, 0, null, 0, 0, 0, 'armor', 3, 0.8, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('gebirgszorn', 'Mountain''s Wrath', 'The ultimate stone attack — may petrify the target.', 'stone', 'damage', 'enemy', 110, 6, 0, 2, 0, 0, 'petrify', 0.4, 2, 0.65, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null)
on conflict (id) do update set
  name = excluded.name,
  description = excluded.description,
  element = excluded.element,
  kind = excluded.kind,
  target = excluded.target,
  power = excluded.power,
  ap_cost = excluded.ap_cost,
  priority = excluded.priority,
  unlock_stage = excluded.unlock_stage,
  heal_pct = excluded.heal_pct,
  lifesteal_pct = excluded.lifesteal_pct,
  inflict_main = excluded.inflict_main,
  inflict_main_chance = excluded.inflict_main_chance,
  inflict_main_turns = excluded.inflict_main_turns,
  inflict_main_value = excluded.inflict_main_value,
  inflict_debuff = excluded.inflict_debuff,
  inflict_debuff_chance = excluded.inflict_debuff_chance,
  inflict_debuff_turns = excluded.inflict_debuff_turns,
  inflict_debuff_value = excluded.inflict_debuff_value,
  self_buff = excluded.self_buff,
  self_buff_turns = excluded.self_buff_turns,
  self_buff_value = excluded.self_buff_value,
  self_penalty_stat = excluded.self_penalty_stat,
  self_penalty_mult = excluded.self_penalty_mult,
  self_penalty_turns = excluded.self_penalty_turns,
  regen_value = excluded.regen_value,
  regen_turns = excluded.regen_turns,
  recoil_value = excluded.recoil_value,
  extra_hit_chance = excluded.extra_hit_chance,
  extra_hit_same_target = excluded.extra_hit_same_target,
  cleanse = excluded.cleanse,
  signature_species = excluded.signature_species;

-- ── LIGHT ───────────────────────────────────────────────────────
-- lichtblitz (spam): vorher 51P 4AP S1 → jetzt 30P 2AP Stufe 1
-- laeuterung (cleanse): vorher NEU → jetzt 0P 2AP Stufe 1
-- strahlenstoss (mid): vorher 61P 5AP S1 → jetzt 60P 4AP Stufe 1
-- prisma_strahl (multi): vorher 100P 8AP S1 blind 0.15 → jetzt 55P 4AP Stufe 2
-- lichtaura (team-buff): vorher NEU → jetzt 0P 2AP Stufe 2
-- sonnenzorn (nuke): vorher 100P 8AP S1 blind 0.25 → jetzt 115P 6AP Stufe 3
insert into public.ability_defs (id, name, description, element, kind, target, power, ap_cost, priority, unlock_stage, heal_pct, lifesteal_pct, inflict_main, inflict_main_chance, inflict_main_turns, inflict_main_value, inflict_debuff, inflict_debuff_chance, inflict_debuff_turns, inflict_debuff_value, self_buff, self_buff_turns, self_buff_value, self_penalty_stat, self_penalty_mult, self_penalty_turns, regen_value, regen_turns, recoil_value, extra_hit_chance, extra_hit_same_target, cleanse, signature_species) values
  ('lichtblitz', 'Light Flash', 'A blinding flash that may make the target miss.', 'light', 'damage', 'enemy', 30, 2, 0, 0, 0, 0, null, 0, 0, 0, 'blind', 0.5, 2, 0.4, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('laeuterung', 'Purify', 'Cleanses the ally worst off of every ailment, heals it a little and keeps healing it.', 'light', 'heal', 'ally', 0, 2, 0, 0, 0.2, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0.05, 2, 0, 0, false, true, null),
  ('strahlenstoss', 'Ray Burst', 'A searing ray that may dazzle the target (it misses far more often).', 'light', 'damage', 'enemy', 60, 4, 0, 0, 0, 0, 'dazzled', 0.35, 3, 0.45, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('prisma_strahl', 'Prism Beam', 'A beam that splits — it may strike another enemy too, and another.', 'light', 'damage', 'enemy', 55, 4, 0, 1, 0, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0.6, false, false, null),
  ('lichtaura', 'Radiant Aura', 'Bathes the whole team in light: +35 % speed for three turns.', 'light', 'buff', 'allAllies', 0, 2, 0, 1, 0, 0, null, 0, 0, 0, null, 0, 0, 0, 'haste', 3, 0.35, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('sonnenzorn', 'Sun''s Wrath', 'The ultimate light attack — may dazzle the target.', 'light', 'damage', 'enemy', 115, 6, 0, 2, 0, 0, 'dazzled', 0.4, 3, 0.45, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null)
on conflict (id) do update set
  name = excluded.name,
  description = excluded.description,
  element = excluded.element,
  kind = excluded.kind,
  target = excluded.target,
  power = excluded.power,
  ap_cost = excluded.ap_cost,
  priority = excluded.priority,
  unlock_stage = excluded.unlock_stage,
  heal_pct = excluded.heal_pct,
  lifesteal_pct = excluded.lifesteal_pct,
  inflict_main = excluded.inflict_main,
  inflict_main_chance = excluded.inflict_main_chance,
  inflict_main_turns = excluded.inflict_main_turns,
  inflict_main_value = excluded.inflict_main_value,
  inflict_debuff = excluded.inflict_debuff,
  inflict_debuff_chance = excluded.inflict_debuff_chance,
  inflict_debuff_turns = excluded.inflict_debuff_turns,
  inflict_debuff_value = excluded.inflict_debuff_value,
  self_buff = excluded.self_buff,
  self_buff_turns = excluded.self_buff_turns,
  self_buff_value = excluded.self_buff_value,
  self_penalty_stat = excluded.self_penalty_stat,
  self_penalty_mult = excluded.self_penalty_mult,
  self_penalty_turns = excluded.self_penalty_turns,
  regen_value = excluded.regen_value,
  regen_turns = excluded.regen_turns,
  recoil_value = excluded.recoil_value,
  extra_hit_chance = excluded.extra_hit_chance,
  extra_hit_same_target = excluded.extra_hit_same_target,
  cleanse = excluded.cleanse,
  signature_species = excluded.signature_species;

-- ── SHADOW ──────────────────────────────────────────────────────
-- schattenkralle (spam): vorher 85P 7AP S1 → jetzt 24P 2AP Stufe 1
-- dunkelpuls (status): vorher 95P 8AP S1 fear 0.15 → jetzt 36P 3AP Stufe 1
-- krallenserie (multi): vorher 35P 0AP S2 extra0.55 → jetzt 32P 4AP Stufe 2
-- finsternis (debuff): vorher 100P 8AP S1 blind 0.25 → jetzt 0P 3AP Stufe 2
-- fluch (debuff): vorher NEU → jetzt 0P 3AP Stufe 2
-- nachtschwinge (nuke): vorher 100P 8AP S1 → jetzt 105P 6AP Stufe 3
insert into public.ability_defs (id, name, description, element, kind, target, power, ap_cost, priority, unlock_stage, heal_pct, lifesteal_pct, inflict_main, inflict_main_chance, inflict_main_turns, inflict_main_value, inflict_debuff, inflict_debuff_chance, inflict_debuff_turns, inflict_debuff_value, self_buff, self_buff_turns, self_buff_value, self_penalty_stat, self_penalty_mult, self_penalty_turns, regen_value, regen_turns, recoil_value, extra_hit_chance, extra_hit_same_target, cleanse, signature_species) values
  ('schattenkralle', 'Shadow Claw', 'A raking claw that may sap the target''s attack.', 'shadow', 'damage', 'enemy', 24, 2, 0, 0, 0, 0, null, 0, 0, 0, 'attackDown', 0.35, 2, 0.25, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('dunkelpuls', 'Dark Pulse', 'A pulse of dread that will often frighten the target.', 'shadow', 'damage', 'enemy', 36, 3, 0, 0, 0, 0, 'fear', 0.4, 3, 0.35, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('krallenserie', 'Claw Flurry', 'Rakes the target, and may rake it again — and again.', 'shadow', 'damage', 'enemy', 32, 4, 0, 1, 0, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0.6, true, false, null),
  ('finsternis', 'Darkness', 'No real hit — darkness that may blind EVERY enemy.', 'shadow', 'damage', 'allEnemies', 0, 3, 0, 1, 0, 0, null, 0, 0, 0, 'blind', 0.8, 3, 0.4, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('fluch', 'Curse', 'No real hit — a curse that weakens the target''s attack, defense AND speed.', 'shadow', 'damage', 'enemy', 0, 3, 0, 1, 0, 0, null, 0, 0, 0, 'regression', 1, 3, 0.25, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('nachtschwinge', 'Night Wing', 'The ultimate shadow attack — drinks 35 % of the damage back as HP.', 'shadow', 'damage', 'enemy', 105, 6, 0, 2, 0, 0.35, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null)
on conflict (id) do update set
  name = excluded.name,
  description = excluded.description,
  element = excluded.element,
  kind = excluded.kind,
  target = excluded.target,
  power = excluded.power,
  ap_cost = excluded.ap_cost,
  priority = excluded.priority,
  unlock_stage = excluded.unlock_stage,
  heal_pct = excluded.heal_pct,
  lifesteal_pct = excluded.lifesteal_pct,
  inflict_main = excluded.inflict_main,
  inflict_main_chance = excluded.inflict_main_chance,
  inflict_main_turns = excluded.inflict_main_turns,
  inflict_main_value = excluded.inflict_main_value,
  inflict_debuff = excluded.inflict_debuff,
  inflict_debuff_chance = excluded.inflict_debuff_chance,
  inflict_debuff_turns = excluded.inflict_debuff_turns,
  inflict_debuff_value = excluded.inflict_debuff_value,
  self_buff = excluded.self_buff,
  self_buff_turns = excluded.self_buff_turns,
  self_buff_value = excluded.self_buff_value,
  self_penalty_stat = excluded.self_penalty_stat,
  self_penalty_mult = excluded.self_penalty_mult,
  self_penalty_turns = excluded.self_penalty_turns,
  regen_value = excluded.regen_value,
  regen_turns = excluded.regen_turns,
  recoil_value = excluded.recoil_value,
  extra_hit_chance = excluded.extra_hit_chance,
  extra_hit_same_target = excluded.extra_hit_same_target,
  cleanse = excluded.cleanse,
  signature_species = excluded.signature_species;

-- ── SIGNATURE ───────────────────────────────────────────────────
-- sonnenkrone (signature): vorher NEU → jetzt 0P 2AP Stufe 1
-- lichtgericht (signature): vorher NEU → jetzt 40P 4AP Stufe 1
-- titanenwall (signature): vorher NEU → jetzt 0P 3AP Stufe 1
-- urgewalt (signature): vorher NEU → jetzt 45P 4AP Stufe 1
insert into public.ability_defs (id, name, description, element, kind, target, power, ap_cost, priority, unlock_stage, heal_pct, lifesteal_pct, inflict_main, inflict_main_chance, inflict_main_turns, inflict_main_value, inflict_debuff, inflict_debuff_chance, inflict_debuff_turns, inflict_debuff_value, self_buff, self_buff_turns, self_buff_value, self_penalty_stat, self_penalty_mult, self_penalty_turns, regen_value, regen_turns, recoil_value, extra_hit_chance, extra_hit_same_target, cleanse, signature_species) values
  ('sonnenkrone', 'Solar Crown', 'Solarion crowns its team: every ally +20 % attack for three turns, all ailments cleared.', 'light', 'buff', 'allAllies', 0, 2, 0, 0, 0, 0, null, 0, 0, 0, null, 0, 0, 0, 'rage', 3, 0.2, null, 1, 1, 0, 0, 0, 0, false, true, 'solarion'),
  ('lichtgericht', 'Judgement Light', 'Solarion''s judgement falls on EVERY enemy and may dazzle each.', 'light', 'damage', 'allEnemies', 40, 4, 0, 0, 0, 0, 'dazzled', 0.4, 3, 0.45, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, 'solarion'),
  ('titanenwall', 'Titan Bulwark', 'Terraking shelters its team: every ally +80 % defense and regenerates for three turns.', 'stone', 'buff', 'allAllies', 0, 3, 0, 0, 0, 0, null, 0, 0, 0, null, 0, 0, 0, 'armor', 3, 0.8, null, 1, 1, 0.05, 3, 0, 0, false, false, 'terraking'),
  ('urgewalt', 'Primal Quake', 'Terraking shakes the earth under EVERY enemy — may weaken all their stats.', 'stone', 'damage', 'allEnemies', 45, 4, 0, 0, 0, 0, null, 0, 0, 0, 'regression', 0.6, 2, 0.2, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, 'terraking')
on conflict (id) do update set
  name = excluded.name,
  description = excluded.description,
  element = excluded.element,
  kind = excluded.kind,
  target = excluded.target,
  power = excluded.power,
  ap_cost = excluded.ap_cost,
  priority = excluded.priority,
  unlock_stage = excluded.unlock_stage,
  heal_pct = excluded.heal_pct,
  lifesteal_pct = excluded.lifesteal_pct,
  inflict_main = excluded.inflict_main,
  inflict_main_chance = excluded.inflict_main_chance,
  inflict_main_turns = excluded.inflict_main_turns,
  inflict_main_value = excluded.inflict_main_value,
  inflict_debuff = excluded.inflict_debuff,
  inflict_debuff_chance = excluded.inflict_debuff_chance,
  inflict_debuff_turns = excluded.inflict_debuff_turns,
  inflict_debuff_value = excluded.inflict_debuff_value,
  self_buff = excluded.self_buff,
  self_buff_turns = excluded.self_buff_turns,
  self_buff_value = excluded.self_buff_value,
  self_penalty_stat = excluded.self_penalty_stat,
  self_penalty_mult = excluded.self_penalty_mult,
  self_penalty_turns = excluded.self_penalty_turns,
  regen_value = excluded.regen_value,
  regen_turns = excluded.regen_turns,
  recoil_value = excluded.recoil_value,
  extra_hit_chance = excluded.extra_hit_chance,
  extra_hit_same_target = excluded.extra_hit_same_target,
  cleanse = excluded.cleanse,
  signature_species = excluded.signature_species;

-- ── Ausgerüstete Fähigkeiten über der eigenen Stufe ablegen ───────────────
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
