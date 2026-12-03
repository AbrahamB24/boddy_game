-- Expeditionen 2026-11-30: Spots sind unbegrenzt, allein die Tragkraft bestimmt
-- einen Trip. Holz/Stein: ein Carry-Punkt fasst 10 (vorher 20), damit ein
-- Durchschnitts-Trio in ~8 h zurueck ist und ein Sammler + zwei Traeger in 2-4 h.
-- Idempotent (feste Werte).
begin;
update public.gather_defs set units_per_carry = 10 where id in ('wood', 'stone');
commit;

-- Wirkung pro Monster stark gesenkt (Gebaeude fasst spaeter ~20 Monster; ein
-- Top-Monster auf Max-Stufe soll ~4,5 % bringen, 20 davon ~65 %, nie ueber 90 %).
-- Kurven-Dials in der Live-Config (tuning_settlement):
update public.game_config
   set value = value || '{"breedingK": 35000, "buildPointsForHalfTime": 17500}'::jsonb
 where key = 'tuning_settlement';
-- Heilen-/Handels-Posten: mult pro Statpunkt (0.00053 -> 0.00003, 0.002 -> 0.00003)
-- steckt in building_defs.effects; dafuer building_roster.sql neu erzeugen und einspielen.
