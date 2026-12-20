-- Balance 2026-12-06: kill XP factor 9 -> 6.
--
-- Why (user): the 20 campaign fights should leave a monster about two levels
-- under the era cap, so the guild tower (kill XP x1.5, no walking) is how the
-- gap closes. Estimate from the formulas: a team that fights every campaign
-- battle once ends at Lv 9 of 10 with a factor of 9 and at about Lv 8 with 6.
-- Repeating a won campaign battle now pays 40 % (kReplayXpFactor in the app).
--
-- Only the one key is touched. To undo: same statement with 9.

update public.game_config
set value = jsonb_set(value, '{killFactor}', '6'::jsonb, true)
where key = 'xp_balance';
