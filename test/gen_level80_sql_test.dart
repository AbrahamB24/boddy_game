// GENERATOR (not a real test): writes supabase/balance_level80_2026-12-22.sql
// — the LIVE-row patch for docs/balancing.md §14 (80 levels, 20 seats per
// building, effect ladders to level 80). Run with:
//   flutter test test/gen_level80_sql_test.dart
//
// Unlike building_roster.sql (which REPLACES every def) this only rewrites the
// numbers §14 changed and leaves every other live tuning (mults, factors,
// storage values, costs) alone:
//   • metadata.maxLevelPerEra = era × 10 (castle: era), costPerEra only where
//     a row has none;
//   • each work post (matched by `resource`): slots + slotSteps, and mult /
//     levelFactor for the two clay camps whose L1 seats went 6/10 → 1;
//   • each ladder effect the code authors (matched by type + key): value +
//     levelSteps — the DB's ladder wins over the code's at load
//     (reconcileEffects), so without this the live game keeps the old ones.
import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/settlement/data/building_definitions.dart';

String _q(String s) => "'${s.replaceAll("'", "''")}'";
String _jb(Object? v) => '${_q(jsonEncode(v))}::jsonb';

const _multChanged = {'clay_camp_e2', 'clay_works_e2'};

/// The only max_count values §14 changes (0 = unlimited was a bug there).
const _countChanged = {'builder_camp', 'workshop'};

String _patch(BuildingDef d) {
  final row = d.toDefRow();
  final meta = row['metadata'] as Map<String, dynamic>;
  final cases = <String>[];
  for (final e in (row['effects'] as List).cast<Map<String, dynamic>>()) {
    if (e['type'] == 'workshop') {
      final set = <String, dynamic>{
        'slots': e['slots'],
        'slotSteps': e['slotSteps'] ?? <String, int>{},
        if (_multChanged.contains(d.id)) 'mult': e['mult'],
        if (_multChanged.contains(d.id) && e['levelFactor'] != null)
          'levelFactor': e['levelFactor'],
      };
      cases.add(
        "    when t.e->>'type' = 'workshop' and t.e->>'resource' = "
        "${_q(e['resource'] as String)} then t.e || ${_jb(set)}",
      );
    } else if (e['levelSteps'] != null) {
      final set = {'value': e['value'], 'levelSteps': e['levelSteps']};
      cases.add(
        "    when t.e->>'type' = ${_q(e['type'] as String)} and "
        "coalesce(t.e->>'key', '') = ${_q((e['key'] as String?) ?? '')} "
        "then (t.e - 'levelFactor') || ${_jb(set)}",
      );
    }
  }
  final caps = _jb({'maxLevelPerEra': meta['maxLevelPerEra']});
  final costs = meta['costPerEra'] == null
      ? "'{}'::jsonb"
      : _jb({'costPerEra': meta['costPerEra']});
  final effectsSql = cases.isEmpty
      ? ''
      : ''',
  effects = (
    select coalesce(jsonb_agg(case
${cases.join('\n')}
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )''';
  return '''
-- ${d.id}
update public.building_defs b set
  metadata = $costs || coalesce(b.metadata, '{}'::jsonb) || $caps${_countChanged.contains(d.id) ? ',\n  max_count = ${d.maxCount}' : ''}$effectsSql
where b.id = ${_q(d.id)};''';
}

void main() {
  test('generate the §14 live patch', () {
    final defs = kFallbackBuildingDefs.values
        .where((d) => !d.isRoad && !d.isBuildPlot && d.id != kGuildHallBuildingId)
        .toList();
    final body = defs.map(_patch).join('\n');
    File('supabase/balance_level80_2026-12-22.sql').writeAsStringSync('''
-- ═══════════════════════════════════════════════════════════════════════════
-- Bøddy — 80 Gebäude-Level, max. 20 Monster pro Gebäude (docs/balancing.md §14)
-- ANZUWENDEN im Supabase SQL-Editor (vom User). Idempotent: setzt nur Werte,
-- mehrfaches Ausführen ändert nichts weiter.
-- Generiert von test/gen_level80_sql_test.dart aus kFallbackBuildingDefs —
-- nicht von Hand ändern, sondern Code ändern und neu generieren.
--
-- Was es tut, je Gebäude des Code-Rosters:
--   • metadata.maxLevelPerEra = Ära × 10 (Burg: Level = Ära); costPerEra nur,
--     wo die Zeile keine hat;
--   • Arbeitsplätze (slots + slotSteps) nach den drei Kurven früh/gleich/spät,
--     20 bei Level 80; Lehm-Camps: 1 Platz auf L1, mult ×6 bzw. ×10;
--   • Leiter-Effekte (Heil-/Bau-/Trainings-/Werkbank-/Zucht-/Brut-/Karawanen-
--     plätze, Warteschlangen, Jagdlängen, Handel, Wohnplätze) bis Level 80;
--   • max_count = 1 nur für Builders Hall und Workshop (war 0 = unbegrenzt).
-- Zeilen, die es im Code-Roster nicht mehr gibt (lux_*, *_e3+ …), bleiben
-- unberührt — die entfernt building_roster.sql.
-- ═══════════════════════════════════════════════════════════════════════════
begin;
$body
commit;
''');
    expect(defs.length, greaterThan(15));
  });
}
