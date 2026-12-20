-- ═══════════════════════════════════════════════════════════════════════════
-- Karawanserei -> Handelsposten (Trade Center)  ·  User 2026-12-20
--
-- "Karawanserei in den Handelsposten übernehmen, ein Gebäude, in welchem ich
--  handle und die Waren aussende. Karawanserei löschen. Wir sprechen nicht von
--  Karawanen, sondern von Transporten."
--
-- Im Supabase SQL-Editor als EIN Skript ausführen, danach App neu laden.
-- Idempotent: ein zweiter Lauf ändert nichts.
--
-- Was passiert:
--   1. Die Transport-Effekte der Karawanserei (Arbeitsplatz `caravan` und
--      `caravanSlots`) wandern mit ihren LIVE-Werten auf `trading_post`.
--      Die Effekt-Schlüssel behalten ihre alten Namen (caravan/caravanSlots) —
--      nur die Anzeige heisst jetzt „Transport".
--   2. Platzierte Karawansereien werden gelöscht (Spieler bauen ggf. den
--      Handelsposten, der schon Ära II ist).
--   3. Die Def und alle Pfad-Belohnungen, die sie freischalten, fallen weg.
--
-- Code-Default: building_effects.dart ('trading_post'), Def entfernt aus
-- building_definitions.dart.
-- ═══════════════════════════════════════════════════════════════════════════

begin;

-- 1. Effekte anhängen, aber nur einmal.
update public.building_defs t
set effects = t.effects || coalesce((
      select jsonb_agg(e)
      from public.building_defs c, jsonb_array_elements(c.effects) e
      where c.id = 'caravanserai'
        and e->>'type' in ('workshop', 'caravanSlots')
    ), '[]'::jsonb)
where t.id = 'trading_post'
  and exists (select 1 from public.building_defs where id = 'caravanserai')
  and not t.effects @> '[{"type":"caravanSlots"}]'::jsonb;

-- 2. Platzierte Karawansereien entfernen.
delete from public.placed_buildings where building_type_id = 'caravanserai';

-- 3. Aus Pfad-Belohnungen streichen, dann die Def selbst löschen.
update public.path_nodes
set rewards = jsonb_set(rewards, '{buildings}',
      coalesce((select jsonb_agg(b) from jsonb_array_elements(rewards->'buildings') b
                where b <> '"caravanserai"'::jsonb), '[]'::jsonb))
where rewards ? 'buildings' and rewards->'buildings' @> '"caravanserai"'::jsonb;

delete from public.building_defs where id = 'caravanserai';

commit;

-- Kontrolle: Handelsposten hat jetzt Handel + Transport; Karawanserei weg.
select id, jsonb_array_length(effects) as effekte
from public.building_defs
where id in ('trading_post', 'caravanserai');
