# apply_decisions.py — идемпотентное применение подтверждённых решений из decisions.json
import sys as _sys; from pathlib import Path as _P; _sys.path.insert(0, str(_P(__file__).resolve().parent)); import paths as _paths
import json
from pathlib import Path
from datetime import datetime, timezone

def load(p,d=None):
    p=_paths.resolve(p); return json.loads(p.read_text(encoding='utf-8')) if p.exists() else d
def save(p,o):
    p=_paths.resolve(p); p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(o,ensure_ascii=False,indent=2),encoding='utf-8')

D=load('decisions.json',{})
work=D['prices']['all_work']; entry=D['prices']['entry_service']

# profile
prof=load('profile.json',{})
prof.setdefault('entry_service',{}).update({'name':entry['name'],'price':entry['price'],'unit':entry.get('unit','за услугу'),'timing':entry.get('timing'),'timing_scope':entry.get('timing_scope')})
pol=prof.setdefault('policy',{})
pol['prices_source']='user_only'; pol['excluded_professions']=D['excluded_professions']
pol.update(D['launch_policy']); pol['capacity_mode']=D['capacity_mode']; pol['filter_strategy']=D['filter_strategy']
spec=prof.setdefault('specifics',{}).setdefault('by_cluster',{})
for cid,items in D.get('brands_approved',{}).items():
    spec.setdefault(cid,{}).update({'kind':'mixed' if cid=='A6' else 'brands','items':items,'approved':True})
for cid,items in D.get('equipment_approved',{}).items():
    spec.setdefault(cid,{}).update({'kind':'equipment','items':items,'approved':True})
save('profile.json',prof)

# approved titles
save('approved_titles.json',D.get('titles_approved',{}))

# prices_needed / confirmed
pn=load('prices_needed.json',{'clusters':{}})
for cid,items in pn.get('clusters',{}).items():
    for it in items:
        if it.get('price') is None or it.get('name')!='Выезд на осмотр':
            if it.get('name')=='Выезд на осмотр': it['price']=entry['price']
            else: it['price']=work
pn['confirmed']={'all_work':work,'entry_service':entry['price'],'source':'user_only','confirmed_at':datetime.now(timezone.utc).isoformat()}
save('prices_needed.json',pn); save('prices_confirmed.json',pn)

# result price lists
for f in _paths.resolve('.').glob('result_*.json'):
    o=load(f,{})
    res=o.get('result',o)
    changed=False
    for it in res.get('price_list',[]):
        if it.get('name')=='Выезд на осмотр':
            if it.get('price')!=entry['price']: it['price']=entry['price']; changed=True
        elif it.get('price') in (None,''):
            it['price']=work; changed=True
    if 'fields_to_fill' in res:
        res['fields_to_fill']=[x for x in res['fields_to_fill'] if not str(x).lower().startswith('цена')]
    if changed: save(f,o)

# registry resolved entries
reg=load('required_info_registry.json',{'required':[]})
have={r['id'] for r in reg['required']}
def add(id,kind,scope='global',cluster=None,resolution=''):
    if id in have:
        for r in reg['required']:
            if r['id']==id: r['status']='resolved'; r['resolution']=resolution
        return
    reg['required'].append({'id':id,'scope':scope,'cluster':cluster,'kind':kind,'status':'resolved','blocks':['generation','finalization','export'],'question':id,'resolution':resolution})
add('prices:all_work','price',resolution=f'все работы {work}, входная {entry["price"]}')
add('intent:A1','intent','cluster','A1','service_only; товарные головы паркованы')
add('merge:A4','approval','cluster','A4','объединён в A3')
for cid in D.get('titles_approved',{}): add(f'titles:{cid}','approval','cluster',cid,D['titles_approved'][cid])
for cid in D.get('brands_approved',{}): add(f'brands:{cid}','approval','cluster',cid,', '.join(D['brands_approved'][cid]))
save('required_info_registry.json',reg)

# passport card statuses
P=load('project_passport.json',{})
for cid,title in D.get('titles_approved',{}).items():
    if cid in P.get('cards',{}):
        P['cards'][cid]['title_approved']=title
save('project_passport.json',P)
print('decisions applied: prices',work,'entry',entry['price'],'titles',list(D.get('titles_approved',{})))
