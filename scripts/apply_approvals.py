# apply_approvals.py — применить решения пользователя из approval_decisions.json
import sys as _sys; from pathlib import Path as _P; _sys.path.insert(0, str(_P(__file__).resolve().parent)); import paths as _paths
import json, shutil
from pathlib import Path
from datetime import datetime, timezone

def load(p,d=None):
    p=_paths.resolve(p); return json.loads(p.read_text(encoding='utf-8')) if p.exists() else d
def save(p,o):
    p=_paths.resolve(p); p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(o,ensure_ascii=False,indent=2),encoding='utf-8')

A=load('approval_decisions.json',{})
P=load('project_passport.json',{})
PROF=load('profile.json',{})
REG=load('required_info_registry.json',{'required':[]})
DEC=load('decisions.json',{})
AT=load('approved_titles.json',{})
TFA=load('titles_for_approval.json',{})

def reg_set(id,status,resolution='',cluster=None,kind='approval',blocks=None,question=''):
    for r in REG['required']:
        if r['id']==id:
            r['status']=status; r['resolution']=resolution
            return
    REG['required'].append({'id':id,'scope':'cluster' if cluster else 'global','cluster':cluster,'kind':kind,'status':status,'blocks':blocks or ['generation','finalization','export'],'question':question or id,'resolution':resolution})

# 1. titles
bad=[]
for cid,v in A.get('titles',{}).items():
    t=v['title']
    if len(t)>50: bad.append((cid,len(t)))
    AT[cid]=t
    DEC.setdefault('titles_approved',{})[cid]=t
    reg_set(f'titles:{cid}','resolved',t,cluster=cid)
    if cid in P.get('cards',{}):
        P['cards'][cid]['title_approved']=t
        P['cards'][cid]['status']='title_approved_draft'
if bad: print('TITLE TOO LONG',bad)

# 2. brands A5
items=A.get('brands_A5',{}).get('approved',[])+A.get('brands_A5',{}).get('custom',[])
if items:
    PROF.setdefault('specifics',{}).setdefault('by_cluster',{})['A5']={'kind':'brands','items':items,'approved':True,'source':'user_confirmed'}
    reg_set('brands:A5','resolved',', '.join(items),cluster='A5',kind='specifics')
    DEC.setdefault('brands_approved',{})['A5']=items

# 3. A12 add phrases (dedupe, no invented freq)
d=A.get('deficit',{}).get('A12',{})
added=[]
if d.get('decision')=='add_phrases':
    cl=P['clusters']['A12']; q=cl['queries']
    pending=[]
    for ph in d.get('phrases',[]):
        ph=ph.strip()
        if ph and ph not in q:
            q[ph]=0; added.append(ph); pending.append(ph)
    cl['freq']=sum(q.values())
    cl['freq_pending_collector']=pending
    cl['intent_check']='resolved_service_only'
    reg_set('phrases:A12','resolved',f'добавлено {len(added)} фраз, всего {len(q)}',cluster='A12',kind='phrases')
    # propose title for A12 (needs approval)
    prop='Ремонт электродвигателей и электроприводов'
    TFA['A12']={'title':prop,'alt':'Ремонт и подключение электродвигателей'}
    reg_set('titles:A12','missing','ожидает утверждения',cluster='A12',question='Утвердить заголовок A12')

# 4. A13 wait
d13=A.get('deficit',{}).get('A13',{})
if d13.get('decision')=='wait':
    reg_set('phrases:A13','awaiting_phrases','пользователь выбрал ожидание; текст не пишется',cluster='A13',kind='phrases',question='A13 в ожидании: добрать фразы до ≥7 или объединить')

# 5. global titles_approval -> resolved for approved batch; A12 captured separately
reg_set('titles_approval','resolved','утверждены 10 заголовков; A12 ожидает заголовок (titles:A12)')

# 6. remove approved from titles_for_approval
for cid in A.get('titles',{}): TFA.pop(cid,None)
save('titles_for_approval.json',TFA)

# recompute control
cl_all={cid:cl for cid,cl in P['clusters'].items() if cid!='control'}
P['clusters']['control']={'ads':len(cl_all),'phrases':sum(len(c['queries']) for c in cl_all.values()),'freq_sum':sum(c['freq'] for c in cl_all.values())}
P.setdefault('journal_compressed',{})['P89']='Применены утверждения: 10 заголовков, бренды A5, A12 +6 фраз (частоты ждут коллектор), A13 ожидание.'

save('project_passport.json',P); save('profile.json',PROF); save('required_info_registry.json',REG)
save('approved_titles.json',AT); save('decisions.json',DEC)
print('applied titles',list(A.get('titles',{})),'A5 brands',items,'A12 added',added,'control',P['clusters']['control'])
