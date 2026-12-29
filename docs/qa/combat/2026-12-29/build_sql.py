# python3 build_sql.py  (aus dem Repo-Root) -> supabase/balance_kampf_zahlen_2026-12-29.sql
import json,re,subprocess
D='docs/qa/combat/2026-12-29'
subprocess.run(['python3',D+'/gen.py',D+'/ability_defs_after.json',open(D+'/gen_config.json').read()],check=True)
old={r['id']:r for r in json.load(open('docs/qa/balance/2026-12-25/live/ability_defs.json'))}
new={r['id']:r for r in json.load(open(D+'/ability_defs_after.json'))}
cols=['power','ap_cost','self_buff_value','self_buff_turns','inflict_debuff_value','inflict_debuff_turns']
pc=lambda v:f"{round(v*100)} %"
L=["-- Kampf: nur Zahlen (User 2026-12-29: alles ueber Werte und AP-Kosten, nichts anderes).",
"-- Schaden pro AP steigt mit dem Preis; reine Buffs/Debuffs staerker, 4 Zuege, meist 1 AP billiger.",
"-- Quelle: docs/qa/combat/2026-12-29 (build_sql.py, gen.py, gen_config.json, Messungen).",
"-- Keine neuen Spalten, kein Code, damage_scale bleibt 0.55. Idempotent: nur UPDATEs auf ability_defs.","begin;","","-- 1. Zahlen"]
for i,r in new.items():
    ch={c:r[c] for c in cols if r.get(c)!=old[i].get(c)}
    if ch: L.append("update public.ability_defs set "+", ".join(f"{k} = {v}" for k,v in ch.items())+f" where id = '{i}';")
L+=["","-- 2. Beschreibungen der geaenderten Buffs/Debuffs"]
for i,r in new.items():
    o=old[i]; d=o['description'] or ''
    if not (r['kind']=='buff' or (r['kind']=='damage' and not r['power'])): continue
    nd=d
    if r['self_buff'] and (r['self_buff_value']!=o['self_buff_value'] or r['self_buff_turns']!=o['self_buff_turns']):
        nd=nd.replace(pc(o['self_buff_value']),pc(r['self_buff_value']),1)
        nd=re.sub(r'(for|Lasts) %d turns'%o['self_buff_turns'],r'\1 %d turns'%r['self_buff_turns'],nd,count=1)
    if r['inflict_debuff'] and (r['inflict_debuff_value']!=o['inflict_debuff_value'] or r['inflict_debuff_turns']!=o['inflict_debuff_turns']):
        nd=nd.replace(pc(o['inflict_debuff_value']),pc(r['inflict_debuff_value']),1)
        nd=re.sub(r'(for|Lasts) %d turns'%o['inflict_debuff_turns'],r'\1 %d turns'%r['inflict_debuff_turns'],nd,count=1)
    if i=='glutherz': nd="Attack +%s for %d turns, defense -20 %% for 2 turns, for the user."%(pc(r['self_buff_value']),r['self_buff_turns'])
    if i=='titanenwall': nd="Raises all allies' defense by %s for %d turns and heals 5 %% per turn for 3 turns. Terraking only."%(pc(r['self_buff_value']),r['self_buff_turns'])
    if nd!=d: L.append("update public.ability_defs set description = '%s' where id = '%s';"%(nd.replace("'","''"),i))
L+=["","commit;"]
open('supabase/balance_kampf_zahlen_2026-12-29.sql','w',encoding='ascii',errors='replace').write('\n'.join(L)+'\n')
