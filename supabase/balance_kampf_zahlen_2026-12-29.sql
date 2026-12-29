-- Kampf: nur Zahlen (User 2026-12-29: alles ueber Werte und AP-Kosten, nichts anderes).
-- Schaden pro AP steigt mit dem Preis; reine Buffs/Debuffs staerker, 4 Zuege, meist 1 AP billiger.
-- Quelle: docs/qa/combat/2026-12-29 (build_sql.py, gen.py, gen_config.json, Messungen).
-- Keine neuen Spalten, kein Code, damage_scale bleibt 0.55. Idempotent: nur UPDATEs auf ability_defs.
begin;

-- 1. Zahlen
update public.ability_defs set ap_cost = 1, self_buff_value = 0.63, self_buff_turns = 4 where id = 'kampfrausch';
update public.ability_defs set self_buff_value = 0.45, self_buff_turns = 4 where id = 'spurt';
update public.ability_defs set self_buff_value = 1.6, self_buff_turns = 4 where id = 'deckung';
update public.ability_defs set power = 165 where id = 'kraftakt';
update public.ability_defs set power = 108 where id = 'aderlass';
update public.ability_defs set ap_cost = 2, self_buff_value = 0.54, self_buff_turns = 4 where id = 'anheizen';
update public.ability_defs set power = 30 where id = 'rempler';
update public.ability_defs set power = 66 where id = 'biss';
update public.ability_defs set power = 96 where id = 'fokus_schlag';
update public.ability_defs set ap_cost = 1, self_buff_value = 1.6, self_buff_turns = 4 where id = 'panzerung';
update public.ability_defs set inflict_debuff_value = 0.4, inflict_debuff_turns = 4 where id = 'einschuechterung';
update public.ability_defs set inflict_debuff_value = 0.56, inflict_debuff_turns = 4 where id = 'stolperfalle';
update public.ability_defs set ap_cost = 1, self_buff_value = 0.9, self_buff_turns = 4 where id = 'zeitdruck';
update public.ability_defs set ap_cost = 2 where id = 'schlaflied';
update public.ability_defs set ap_cost = 2 where id = 'verwirrung';
update public.ability_defs set power = 27 where id = 'funke';
update public.ability_defs set self_buff_value = 0.72, self_buff_turns = 4 where id = 'glutherz';
update public.ability_defs set power = 74 where id = 'flammenstoss';
update public.ability_defs set power = 41 where id = 'flammenpeitsche';
update public.ability_defs set power = 60 where id = 'glutwelle';
update public.ability_defs set power = 125 where id = 'inferno';
update public.ability_defs set power = 20 where id = 'eisspitze';
update public.ability_defs set power = 44 where id = 'frostschlag';
update public.ability_defs set ap_cost = 1, inflict_debuff_value = 0.64, inflict_debuff_turns = 4 where id = 'frostnebel';
update public.ability_defs set power = 60 where id = 'gletschersturm';
update public.ability_defs set ap_cost = 1, self_buff_value = 1.08, self_buff_turns = 4 where id = 'raureif';
update public.ability_defs set power = 114 where id = 'ewiger_frost';
update public.ability_defs set power = 24 where id = 'rankenhieb';
update public.ability_defs set ap_cost = 1 where id = 'giftsporen';
update public.ability_defs set power = 72 where id = 'wurzelgriff';
update public.ability_defs set ap_cost = 2, inflict_debuff_value = 0.64, inflict_debuff_turns = 4 where id = 'finsternis';
update public.ability_defs set power = 60 where id = 'blattsturm';
update public.ability_defs set power = 27 where id = 'funkenschlag';
update public.ability_defs set ap_cost = 1, self_buff_value = 0.9, self_buff_turns = 4 where id = 'aufladen';
update public.ability_defs set power = 80 where id = 'donnerkeil';
update public.ability_defs set power = 41 where id = 'blitzserie';
update public.ability_defs set ap_cost = 2 where id = 'gewittersturm';
update public.ability_defs set power = 93 where id = 'blitzschlag_final';
update public.ability_defs set power = 27 where id = 'spritzer';
update public.ability_defs set power = 60 where id = 'flutwelle';
update public.ability_defs set power = 124 where id = 'tsunami';
update public.ability_defs set power = 27 where id = 'steinwurf';
update public.ability_defs set power = 38 where id = 'erdstoss';
update public.ability_defs set power = 72 where id = 'felsschlag';
update public.ability_defs set power = 50 where id = 'felssturm';
update public.ability_defs set ap_cost = 2, self_buff_value = 1.44, self_buff_turns = 4 where id = 'steinwall';
update public.ability_defs set power = 124 where id = 'gebirgszorn';
update public.ability_defs set power = 25 where id = 'lichtblitz';
update public.ability_defs set power = 72 where id = 'strahlenstoss';
update public.ability_defs set power = 50 where id = 'prisma_strahl';
update public.ability_defs set ap_cost = 1, self_buff_value = 0.63, self_buff_turns = 4 where id = 'lichtaura';
update public.ability_defs set power = 125 where id = 'sonnenzorn';
update public.ability_defs set power = 27 where id = 'schattenkralle';
update public.ability_defs set power = 42 where id = 'dunkelpuls';
update public.ability_defs set power = 38 where id = 'krallenserie';
update public.ability_defs set ap_cost = 2, inflict_debuff_value = 0.4, inflict_debuff_turns = 4 where id = 'fluch';
update public.ability_defs set power = 125 where id = 'nachtschwinge';
update public.ability_defs set ap_cost = 1, self_buff_value = 0.36, self_buff_turns = 4 where id = 'sonnenkrone';
update public.ability_defs set power = 48 where id = 'lichtgericht';
update public.ability_defs set ap_cost = 2, self_buff_value = 1.44, self_buff_turns = 4 where id = 'titanenwall';
update public.ability_defs set power = 48 where id = 'urgewalt';

-- 2. Beschreibungen der geaenderten Buffs/Debuffs
update public.ability_defs set description = 'Raises the user''s attack by 63 % for 4 turns.' where id = 'kampfrausch';
update public.ability_defs set description = 'Raises the user''s speed by 45 % for 4 turns. Costs only 1 AP.' where id = 'spurt';
update public.ability_defs set description = 'Raises an ally''s defense by 160 % for 4 turns. Costs only 1 AP.' where id = 'deckung';
update public.ability_defs set description = 'Raises all allies'' attack by 54 % for 4 turns.' where id = 'anheizen';
update public.ability_defs set description = 'Raises the user''s defense by 160 % for 4 turns.' where id = 'panzerung';
update public.ability_defs set description = 'No damage; cuts all enemies'' attack by 40 % for 4 turns. Stat drops stack with ailments like Burn or Sleep.' where id = 'einschuechterung';
update public.ability_defs set description = 'No damage; 90 % chance to cut target speed by 56 %. Lasts 4 turns. Stat drops stack with ailments like Burn or Sleep.' where id = 'stolperfalle';
update public.ability_defs set description = 'Raises the user''s speed by 90 % for 4 turns.' where id = 'zeitdruck';
update public.ability_defs set description = 'Attack +72 % for 4 turns, defense -20 % for 2 turns, for the user.' where id = 'glutherz';
update public.ability_defs set description = 'No damage; 80 % chance to slow all enemies by 64 %. Lasts 4 turns. Stat drops stack with ailments like Burn or Sleep.' where id = 'frostnebel';
update public.ability_defs set description = 'Raises all allies'' defense by 108 % for 4 turns.' where id = 'raureif';
update public.ability_defs set description = 'No damage; 80 % chance to cut all enemies'' accuracy by 64 %. Stat drops stack with ailments like Burn or Sleep.' where id = 'finsternis';
update public.ability_defs set description = 'Raises the user''s speed by 90 % for 4 turns.' where id = 'aufladen';
update public.ability_defs set description = 'Raises all allies'' defense by 144 % for 4 turns.' where id = 'steinwall';
update public.ability_defs set description = 'Raises all allies'' speed by 63 % for 4 turns.' where id = 'lichtaura';
update public.ability_defs set description = 'No damage; cuts target attack, defense and speed by 40 %. Lasts 4 turns. Stat drops stack with ailments like Burn or Sleep.' where id = 'fluch';
update public.ability_defs set description = 'Raises all allies'' attack by 36 % for 4 turns; cures ailments. Solarion only.' where id = 'sonnenkrone';
update public.ability_defs set description = 'Raises all allies'' defense by 144 % for 4 turns and heals 5 % per turn for 3 turns. Terraking only.' where id = 'titanenwall';

commit;
