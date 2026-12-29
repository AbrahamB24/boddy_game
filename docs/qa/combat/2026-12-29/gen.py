import json,sys,copy
base=json.load(open('docs/qa/balance/2026-12-25/live/ability_defs.json'))
P=dict(a=json.loads(sys.argv[2])) if len(sys.argv)>2 else dict(a={})
cfg=dict(curve={1:20,2:20,3:24,4:28,5:31,6:34},aoe=0.6,buff_mult=1.0,buff_turns=0,deb_mult=1.0,deb_turns=0,buff_ap=None)
cfg.update(P['a'])
cfg['curve']={int(k):v for k,v in cfg['curve'].items()}
out=[]
for r in base:
    r=dict(r)
    if r['id']=='attack' or r['kind']!='damage' or not r['power']:
        pass
    else:
        ap=r['ap_cost']; typed=r['element'] not in(None,'neutral')
        stab=1.5 if typed else 1.0
        c=r['extra_hit_chance'] or 0; hits=1+c+c*c if c>0 else 1
        f=1.0
        if r['target']=='allEnemies': f*=cfg['aoe']
        if r['priority']: f*=0.75
        if r['inflict_debuff_chance'] and r['inflict_debuff_chance']>=0.9: f*=0.8
        if (r['inflict_main_chance'] or 0)>=0.5: f*=0.92
        if r['self_penalty_stat'] or r['recoil_value']: f*=1.1
        if r['lifesteal_pct']: f*=0.9
        r['power']=round(cfg['curve'][ap]*ap*f/(stab*hits))
    # buffs / debuffs numeric scaling
    if r['self_buff']:
        r['self_buff_value']=round(r['self_buff_value']*cfg['buff_mult'],2)
        if cfg['buff_turns']: r['self_buff_turns']=cfg['buff_turns']
    rider = r['kind']=='damage' and r['power']
    if r['inflict_debuff'] and not rider:
        r['inflict_debuff_value']=round(min(.8,r['inflict_debuff_value']*cfg['deb_mult']),2)
        if cfg['deb_turns']: r['inflict_debuff_turns']=cfg['deb_turns']
    pure = (r['kind']=='buff') or (r['kind']=='damage' and not r['power'] and (r['inflict_debuff'] or r['inflict_main']))
    if pure and cfg.get('sup_ap_delta') and r['ap_cost']>1 and r['unlock_stage']<=cfg.get('sup_ap_stage',9):
        r['ap_cost']=max(1,r['ap_cost']-cfg['sup_ap_delta'])
    if r['inflict_main'] and cfg.get('status_chance_mult'):
        r['inflict_main_chance']=round(min(1,r['inflict_main_chance']*cfg['status_chance_mult']),2)
    out.append(r)
for ov in cfg.get('over',[]):
    for r in out:
        if r['id']==ov['id']: r.update({k:v for k,v in ov.items() if k!='id'})
json.dump(out,open(sys.argv[1],'w'))
