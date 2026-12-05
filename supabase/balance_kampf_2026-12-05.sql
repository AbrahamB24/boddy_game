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
  ('attack', 'Attack', 'A plain, typeless hit with no side effect.', 'neutral', 'damage', 'enemy', 40, 2, 0, 0, 0, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('rempler', 'Tackle', 'Weak hit; the user''s next turn comes sooner.', 'neutral', 'damage', 'enemy', 24, 2, 1, 0, 0, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('biss', 'Bite', 'Hit; 50 % chance to Fear (35 % to skip each turn). Lasts 3 turns.', 'neutral', 'damage', 'enemy', 45, 3, 0, 0, 0, 0, 'fear', 0.5, 3, 0.35, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('fokus_schlag', 'Focus Strike', 'Hit that cuts the target''s defense by 40 % for 2 turns.', 'neutral', 'damage', 'enemy', 50, 4, 0, 0, 0, 0, null, 0, 0, 0, 'defenseDown', 1, 2, 0.4, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('einschuechterung', 'Intimidate', 'No damage; cuts all enemies'' attack by 30 % for 3 turns.', 'neutral', 'damage', 'allEnemies', 0, 2, 0, 0, 0, 0, null, 0, 0, 0, 'attackDown', 1, 3, 0.3, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('stolperfalle', 'Trip', 'No damage; 90 % chance to cut target speed by 35 %. Lasts 2 turns.', 'neutral', 'damage', 'enemy', 0, 1, 0, 0, 0, 0, null, 0, 0, 0, 'speedDown', 0.9, 2, 0.35, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('kampfrausch', 'Battle Rage', 'Raises the user''s attack by 35 % for 3 turns.', 'neutral', 'buff', 'self', 0, 2, 0, 0, 0, 0, null, 0, 0, 0, null, 0, 0, 0, 'rage', 3, 0.35, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('panzerung', 'Armor Up', 'Raises the user''s defense by 50 % for 3 turns.', 'neutral', 'buff', 'self', 0, 2, 0, 0, 0, 0, null, 0, 0, 0, null, 0, 0, 0, 'armor', 3, 0.5, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('zeitdruck', 'Haste', 'Raises the user''s speed by 50 % for 3 turns.', 'neutral', 'buff', 'self', 0, 2, 0, 0, 0, 0, null, 0, 0, 0, null, 0, 0, 0, 'haste', 3, 0.5, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('spurt', 'Quick Sprint', 'Raises the user''s speed by 25 % for 2 turns. Costs only 1 AP.', 'neutral', 'buff', 'self', 0, 1, 0, 0, 0, 0, null, 0, 0, 0, null, 0, 0, 0, 'haste', 2, 0.25, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('deckung', 'Guard', 'Raises an ally''s defense by 80 % for 2 turns. Costs only 1 AP.', 'neutral', 'buff', 'ally', 0, 1, 0, 0, 0, 0, null, 0, 0, 0, null, 0, 0, 0, 'armor', 2, 0.8, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('regeneration', 'Regeneration', 'Heals the user 10 % max HP, then 7 % per turn for 3 turns.', 'neutral', 'heal', 'self', 0, 4, 0, 0, 0.1, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0.07, 3, 0, 0, false, false, null),
  ('kraftakt', 'Power Surge', 'Huge hit; the user loses 30 % defense for 2 turns.', 'neutral', 'damage', 'enemy', 110, 5, 0, 1, 0, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, 'defense', 0.7, 2, 0, 0, 0, 0, false, false, null),
  ('aderlass', 'Bloodletting', 'Hit that heals the user for 60 % of the damage dealt.', 'neutral', 'damage', 'enemy', 60, 4, 0, 1, 0, 0.6, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('anheizen', 'War Cry', 'Raises all allies'' attack by 30 % for 3 turns.', 'neutral', 'buff', 'allAllies', 0, 3, 0, 1, 0, 0, null, 0, 0, 0, null, 0, 0, 0, 'rage', 3, 0.3, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('schlaflied', 'Lullaby', 'No damage; 65 % chance to Sleep (85 % to skip each turn). Lasts 2 turns.', 'neutral', 'damage', 'enemy', 0, 3, 0, 1, 0, 0, 'sleep', 0.65, 2, 0.85, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('verwirrung', 'Confuse Ray', 'No damage; 70 % chance to Confuse (40 % to hit itself). Lasts 3 turns.', 'neutral', 'damage', 'enemy', 0, 3, 0, 1, 0, 0, 'confusion', 0.7, 3, 0.4, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null)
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
  ('funke', 'Spark', 'Hit; 35 % chance to Burn (6 % max HP per turn, 3 turns).', 'fire', 'damage', 'enemy', 32, 2, 0, 0, 0, 0, 'burn', 0.35, 3, 0.06, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('glutherz', 'Kindle', 'Attack +40 %, defense −20 % for the user, for 2 turns.', 'fire', 'buff', 'self', 0, 1, 0, 0, 0, 0, null, 0, 0, 0, null, 0, 0, 0, 'rage', 2, 0.4, 'defense', 0.8, 2, 0, 0, 0, 0, false, false, null),
  ('flammenstoss', 'Flame Burst', 'Strong hit; 60 % chance to Burn (6 % max HP per turn).', 'fire', 'damage', 'enemy', 60, 4, 0, 0, 0, 0, 'burn', 0.6, 3, 0.06, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('flammenpeitsche', 'Flame Lash', 'Hit that may chain to another enemy (60 % per extra hit).', 'fire', 'damage', 'enemy', 55, 4, 0, 1, 0, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0.6, false, false, null),
  ('glutwelle', 'Ember Wave', 'Hits all enemies; 30 % chance each to Burn (5 % per turn).', 'fire', 'damage', 'allEnemies', 50, 5, 0, 1, 0, 0, 'burn', 0.3, 3, 0.05, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('inferno', 'Inferno', 'Ultimate hit; 50 % chance to Burn. The user takes 10 % recoil.', 'fire', 'damage', 'enemy', 120, 6, 0, 2, 0, 0, 'burn', 0.5, 3, 0.05, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0.1, 0, false, false, null)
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
  ('eisspitze', 'Ice Shard', 'Quick hit: next turn comes sooner. 20 % chance to Frost.', 'ice', 'damage', 'enemy', 18, 2, 1, 0, 0, 0, 'frost', 0.2, 2, 0.5, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('frostschlag', 'Frost Strike', 'Hit; 70 % chance to Frost (speed −50 % for 2 turns).', 'ice', 'damage', 'enemy', 42, 3, 0, 0, 0, 0, 'frost', 0.7, 2, 0.5, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('frostnebel', 'Freezing Fog', 'No damage; 80 % chance to slow all enemies by 40 %. Lasts 3 turns.', 'ice', 'damage', 'allEnemies', 0, 2, 0, 0, 0, 0, null, 0, 0, 0, 'speedDown', 0.8, 3, 0.4, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('gletschersturm', 'Glacier Storm', 'Hits all enemies; 35 % chance each to Frost (speed −50 %).', 'ice', 'damage', 'allEnemies', 50, 5, 0, 1, 0, 0, 'frost', 0.35, 2, 0.5, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('raureif', 'Rime Shell', 'Raises all allies'' defense by 60 % for 3 turns.', 'ice', 'buff', 'allAllies', 0, 2, 0, 1, 0, 0, null, 0, 0, 0, null, 0, 0, 0, 'armor', 3, 0.6, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('ewiger_frost', 'Eternal Frost', 'Ultimate hit; 50 % chance to Freeze (70 % to skip each turn).', 'ice', 'damage', 'enemy', 105, 6, 0, 2, 0, 0, 'freeze', 0.5, 2, 0.7, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null)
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
  ('rankenhieb', 'Vine Strike', 'Hit that heals the user for 50 % of the damage dealt.', 'plant', 'damage', 'enemy', 30, 2, 0, 0, 0, 0.5, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('giftsporen', 'Poison Spores', 'No damage; Poisons the target (8 % max HP, rising). Lasts 4 turns.', 'plant', 'damage', 'enemy', 0, 2, 0, 0, 0, 0, 'poison', 1, 4, 0.08, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('wurzelgriff', 'Root Grip', 'Hit that heals the user for 40 % of the damage dealt. 50 % chance to cut the target''s speed by 30 % for 2 turns.', 'plant', 'damage', 'enemy', 52, 4, 0, 0, 0, 0.4, null, 0, 0, 0, 'speedDown', 0.5, 2, 0.3, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('blattsturm', 'Leaf Storm', 'Hits all enemies; 35 % chance each to Poison (6 % per turn).', 'plant', 'damage', 'allEnemies', 50, 5, 0, 1, 0, 0, 'poison', 0.35, 4, 0.06, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('bluete', 'Bloom', 'Heals all allies 15 % max HP, then 7 % per turn for 3 turns.', 'plant', 'heal', 'allAllies', 0, 4, 0, 1, 0.15, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0.07, 3, 0, 0, false, false, null),
  ('gaia_zorn', 'Gaia''s Wrath', 'Ultimate hit; the user loses 30 % speed for 1 turn.', 'plant', 'damage', 'enemy', 125, 6, 0, 2, 0, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, 'speed', 0.7, 1, 0, 0, 0, 0, false, false, null)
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
  ('funkenschlag', 'Spark Strike', 'Hit; 30 % chance to Paralyse (35 % to skip each turn).', 'lightning', 'damage', 'enemy', 32, 2, 0, 0, 0, 0, 'paralysis', 0.3, 3, 0.35, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('aufladen', 'Overcharge', 'Raises the user''s speed by 70 % for 2 turns.', 'lightning', 'buff', 'self', 0, 2, 0, 0, 0, 0, null, 0, 0, 0, null, 0, 0, 0, 'haste', 2, 0.7, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('donnerkeil', 'Thunderbolt', 'Strong hit; 45 % chance to Paralyse (35 % to skip a turn).', 'lightning', 'damage', 'enemy', 62, 4, 0, 0, 0, 0, 'paralysis', 0.45, 3, 0.35, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('blitzserie', 'Lightning Barrage', 'Hit that may repeat on the same target (60 % per extra hit).', 'lightning', 'damage', 'enemy', 36, 4, 0, 1, 0, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0.6, true, false, null),
  ('gewittersturm', 'Storm Surge', 'No damage; 60 % chance to Paralyse all enemies (35 % to skip).', 'lightning', 'damage', 'allEnemies', 0, 3, 0, 1, 0, 0, 'paralysis', 0.6, 3, 0.35, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('blitzschlag_final', 'Judgement Bolt', 'Ultimate hit; the user''s next turn comes sooner.', 'lightning', 'damage', 'enemy', 105, 6, 1, 2, 0, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null)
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
  ('spritzer', 'Splash', 'Hit; 35 % chance to Soak (target attack −35 %, 3 turns).', 'water', 'damage', 'enemy', 30, 2, 0, 0, 0, 0, 'soaked', 0.35, 3, 0.35, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('aquastrahl', 'Aqua Beam', 'Hit; the user''s next turn comes sooner.', 'water', 'damage', 'enemy', 36, 3, 1, 0, 0, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('quellwasser', 'Spring Water', 'Heals an ally 35 % max HP and cures all ailments.', 'water', 'heal', 'ally', 0, 3, 0, 0, 0.35, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, true, null),
  ('flutwelle', 'Tidal Wave', 'Hits all enemies; 40 % chance each to Soak (attack −35 %).', 'water', 'damage', 'allEnemies', 50, 5, 0, 1, 0, 0, 'soaked', 0.4, 3, 0.35, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('gezeitenheil', 'Healing Tide', 'Heals all allies 20 % max HP and cures all ailments.', 'water', 'heal', 'allAllies', 0, 3, 0, 1, 0.2, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, true, null),
  ('tsunami', 'Tsunami', 'Ultimate hit; 70 % chance to cut target defense by 50 %. Lasts 3 turns.', 'water', 'damage', 'enemy', 110, 6, 0, 2, 0, 0, null, 0, 0, 0, 'defenseDown', 0.7, 3, 0.5, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null)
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
  ('steinwurf', 'Rock Throw', 'A plain, cheap rock hit with no side effect.', 'stone', 'damage', 'enemy', 32, 2, 0, 0, 0, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('erdstoss', 'Earth Shock', 'Hit that cuts the target''s defense by 50 % for 3 turns.', 'stone', 'damage', 'enemy', 40, 3, 0, 0, 0, 0, null, 0, 0, 0, 'defenseDown', 1, 3, 0.5, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('felsschlag', 'Boulder Strike', 'Strong hit; 35 % chance to Petrify (65 % to skip a turn).', 'stone', 'damage', 'enemy', 60, 4, 0, 0, 0, 0, 'petrify', 0.35, 2, 0.65, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('felssturm', 'Rockslide', 'Hit that may chain to another enemy (60 % per extra hit).', 'stone', 'damage', 'enemy', 55, 4, 0, 1, 0, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0.6, false, false, null),
  ('steinwall', 'Stone Wall', 'Raises all allies'' defense by 80 % for 3 turns.', 'stone', 'buff', 'allAllies', 0, 3, 0, 1, 0, 0, null, 0, 0, 0, null, 0, 0, 0, 'armor', 3, 0.8, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('gebirgszorn', 'Mountain''s Wrath', 'Ultimate hit; 40 % chance to Petrify (65 % to skip a turn).', 'stone', 'damage', 'enemy', 110, 6, 0, 2, 0, 0, 'petrify', 0.4, 2, 0.65, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null)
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
  ('lichtblitz', 'Light Flash', 'Hit; 50 % chance to cut target accuracy by 40 % for 2 turns.', 'light', 'damage', 'enemy', 30, 2, 0, 0, 0, 0, null, 0, 0, 0, 'blind', 0.5, 2, 0.4, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('laeuterung', 'Purify', 'Cures all ailments of an ally and heals it 20 % max HP. Then heals 5 % per turn for 2 turns.', 'light', 'heal', 'ally', 0, 2, 0, 0, 0.2, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0.05, 2, 0, 0, false, true, null),
  ('strahlenstoss', 'Ray Burst', 'Strong hit; 35 % chance to Dazzle (accuracy −45 %, 3 turns).', 'light', 'damage', 'enemy', 60, 4, 0, 0, 0, 0, 'dazzled', 0.35, 3, 0.45, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('prisma_strahl', 'Prism Beam', 'Hit that may chain to another enemy (60 % per extra hit).', 'light', 'damage', 'enemy', 55, 4, 0, 1, 0, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0.6, false, false, null),
  ('lichtaura', 'Radiant Aura', 'Raises all allies'' speed by 35 % for 3 turns.', 'light', 'buff', 'allAllies', 0, 2, 0, 1, 0, 0, null, 0, 0, 0, null, 0, 0, 0, 'haste', 3, 0.35, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('sonnenzorn', 'Sun''s Wrath', 'Ultimate hit; 40 % chance to Dazzle (accuracy −45 %).', 'light', 'damage', 'enemy', 115, 6, 0, 2, 0, 0, 'dazzled', 0.4, 3, 0.45, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null)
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
  ('schattenkralle', 'Shadow Claw', 'Hit; 35 % chance to cut target attack by 25 % for 2 turns.', 'shadow', 'damage', 'enemy', 24, 2, 0, 0, 0, 0, null, 0, 0, 0, 'attackDown', 0.35, 2, 0.25, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('dunkelpuls', 'Dark Pulse', 'Hit; 40 % chance to Fear (35 % to skip each turn). Lasts 3 turns.', 'shadow', 'damage', 'enemy', 36, 3, 0, 0, 0, 0, 'fear', 0.4, 3, 0.35, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('krallenserie', 'Claw Flurry', 'Hit that may repeat on the same target (60 % per extra hit).', 'shadow', 'damage', 'enemy', 32, 4, 0, 1, 0, 0, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0.6, true, false, null),
  ('finsternis', 'Darkness', 'No damage; 80 % chance to cut all enemies'' accuracy by 40 %.', 'shadow', 'damage', 'allEnemies', 0, 3, 0, 1, 0, 0, null, 0, 0, 0, 'blind', 0.8, 3, 0.4, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('fluch', 'Curse', 'No damage; cuts target attack, defense and speed by 25 %. Lasts 3 turns.', 'shadow', 'damage', 'enemy', 0, 3, 0, 1, 0, 0, null, 0, 0, 0, 'regression', 1, 3, 0.25, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null),
  ('nachtschwinge', 'Night Wing', 'Ultimate hit that heals the user for 35 % of the damage dealt.', 'shadow', 'damage', 'enemy', 105, 6, 0, 2, 0, 0.35, null, 0, 0, 0, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, null)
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
  ('sonnenkrone', 'Solar Crown', 'Raises all allies'' attack by 20 % for 3 turns; cures ailments. Solarion only.', 'light', 'buff', 'allAllies', 0, 2, 0, 0, 0, 0, null, 0, 0, 0, null, 0, 0, 0, 'rage', 3, 0.2, null, 1, 1, 0, 0, 0, 0, false, true, 'solarion'),
  ('lichtgericht', 'Judgement Light', 'Hits all enemies; 40 % chance each to Dazzle (accuracy −45 %). Solarion only.', 'light', 'damage', 'allEnemies', 40, 4, 0, 0, 0, 0, 'dazzled', 0.4, 3, 0.45, null, 0, 0, 0, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, 'solarion'),
  ('titanenwall', 'Titan Bulwark', 'Raises all allies'' defense by 80 % and heals 5 % per turn. Lasts 3 turns. Terraking only.', 'stone', 'buff', 'allAllies', 0, 3, 0, 0, 0, 0, null, 0, 0, 0, null, 0, 0, 0, 'armor', 3, 0.8, null, 1, 1, 0.05, 3, 0, 0, false, false, 'terraking'),
  ('urgewalt', 'Primal Quake', 'Hits all enemies; 60 % chance each to cut their stats by 20 %. Terraking only.', 'stone', 'damage', 'allEnemies', 45, 4, 0, 0, 0, 0, null, 0, 0, 0, 'regression', 0.6, 2, 0.2, null, 0, 0, null, 1, 1, 0, 0, 0, 0, false, false, 'terraking')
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
