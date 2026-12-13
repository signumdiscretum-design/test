# agent_pipeline.py — единый воспроизводимый конвейер агента (детерминированный, без LLM)
import sys as _sys; from pathlib import Path as _P; _sys.path.insert(0, str(_P(__file__).resolve().parent)); import paths as _paths
# Повторяет действия агента: решения -> предфильтр -> шлюз -> сборка утверждённых -> QA -> финализация -> артефакты -> пакет.
# Запуск: python3 agent_pipeline.py all
import json, subprocess, sys, argparse, zipfile, hashlib
from pathlib import Path
from datetime import datetime, timezone
import avito_ad_gen_v3 as g

ROOT=_paths.resolve('.')
def load(p,d=None):
    p=_paths.resolve(p); return json.loads(p.read_text(encoding='utf-8')) if p.exists() else d
def save(p,o):
    p=_paths.resolve(p); p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(o,ensure_ascii=False,indent=2),encoding='utf-8')
SCRIPTS=_P(__file__).resolve().parent
def run(cmd, check=False):
    r=subprocess.run(cmd,shell=isinstance(cmd,str),text=True,capture_output=True,cwd=str(SCRIPTS))
    print(' '.join(cmd) if isinstance(cmd,list) else cmd, '->', r.returncode)
    if r.stdout.strip(): print(r.stdout.strip()[:1500])
    if r.stderr.strip(): print(r.stderr.strip()[:800], file=sys.stderr)
    if check and r.returncode!=0: raise SystemExit(r.returncode)
    return r

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def cmd_apply_decisions(a):
    run([sys.executable,'apply_decisions.py'], check=True)

def cmd_preflight(a):
    run([sys.executable,'preflight_protected.py','queries.tsv','project_passport.json','profile.json','--out-dir','.'])

def cmd_gate(a):
    run([sys.executable,'info_gate.py','--json'])
    rep=load('info_gate_report.json',{})
    ok=bool(rep.get('ok_to_launch'))
    _paths.stage_log('gate', ok, f"missing={rep.get('missing_count')} blockers={rep.get('launch_blockers')}")
    print('ok_to_launch',ok,'missing',rep.get('missing_count'),'launch_blockers',rep.get('launch_blockers'))
    if not ok and not getattr(a,'force',False): raise SystemExit(2)

def cluster_ready(cid):
    reg=load('required_info_registry.json',{'required':[]})
    res={r['id']:r for r in reg['required'] if r.get('status','').startswith(('resolved','approved'))}
    P=load('project_passport.json',{})
    cl=P['clusters'].get(cid,{})
    if len(cl.get('queries',{}))<7: return False,'phrases<7'
    if f'titles:{cid}' not in res: return False,'title not approved'
    # brands required if registry has a brands item for cluster and not resolved
    for r in reg['required']:
        if r.get('cluster')==cid and r.get('kind')=='approval' and r['id'].startswith('brands:') and not r.get('status','').startswith(('resolved','approved')):
            return False,'brands not approved'
    ic=cl.get('intent_check','')
    if ic and not ic.startswith(('resolved','approved')): return False,'intent unresolved'
    return True,'ready'

def cmd_compose(a):
    import compose_cards as cc
    approved=load('approved_titles.json',{})
    arch=load('texts_archive_v2.json',[])
    report=load('compose_cards_report.json',[])
    rep_idx={x['cluster']:x for x in report}
    done=[]
    for cid,title in approved.items():
        if cid=='A2' and not a.recompose_a2:
            print('A2: сохранён финальный v3, пропуск'); continue
        ok,why=cluster_ready(cid)
        if not ok and not a.force:
            print(f'{cid}: пропуск ({why})'); continue
        inp=cc.build_input(cid)
        save(f'input_{cid}_from_passport.json',inp)
        res=cc.compose(cid,inp)
        res['title']=title
        for it in res['price_list']:
            if it.get('name')=='Выезд на осмотр': it['price']=6000
            elif it.get('price') in (None,''): it['price']=12000
        res['fields_to_fill']=[]
        arch_other=[x for x in arch if x['cluster']!=cid]
        q=g.qa(inp,res,arch_other)
        save(f'result_{cid}.json',{'result':res,'qa':q})
        _paths.resolve(f'{cid}_final.html').write_text(res['text_html'],encoding='utf-8')
        save(f'{cid}_machine_qa.json',q)
        _paths.resolve(f'{cid}_phrases.txt').write_text(g.report(inp,res),encoding='utf-8')
        if q['passed']:
            arch_other.append({'cluster':cid,'title':res['title'],'text':g.plain(res['text_html']),'chars':q['metrics']['chars'],'date':datetime.now(timezone.utc).date().isoformat()})
            arch=arch_other
        rep_idx[cid]={'cluster':cid,'status':'passed' if q['passed'] else 'failed','title':res['title'],'chars':q['metrics']['chars'],'b1_len':len(g.plain(res['text_html'].split('</p>')[0])),'fails':[c['code'] for c in q['checks'] if not c['ok']]}
        done.append((cid,q['passed']))
        print(cid,'passed',q['passed'],'chars',q['metrics']['chars'])
    save('texts_archive_v2.json',arch)
    save('compose_cards_report.json',list(rep_idx.values()))
    print('composed',done)

def cmd_qa(a):
    arch=load('texts_archive_v2.json',[])
    rows=[]
    for f in sorted(_paths.resolve('.').glob('result_*.json')):
        cid=f.stem.replace('result_','')
        o=load(f,{}); res=o.get('result',{})
        inp=load(f'input_{cid}_from_passport.json',None)
        if not inp or 'text_html' not in res: continue
        q=g.qa(inp,res,[x for x in arch if x['cluster']!=cid])
        rows.append({'cluster':cid,'passed':q['passed'],'chars':q['metrics']['chars'],'fails':[c['code'] for c in q['checks'] if not c['ok']]})
    save('pipeline_qa_report.json',rows)
    print(json.dumps(rows,ensure_ascii=False))

def cmd_finalize(a):
    run([sys.executable,'finalize_batch.py'])

def cmd_artifact(a):
    run([sys.executable,'build_artifact.py'], check=True)
    run([sys.executable,'build_approval_console.py'], check=True)

def cmd_bundle(a):
    out=_paths.resolve('AGENT_PIPELINE_BUNDLE.zip')
    include_ext={'.py','.json','.md','.html','.tsv','.js','.txt','.css'}
    skip_dirs={'__pycache__','superseded_A4','Unselected files','.git'}
    n=0
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(ROOT.rglob('*')):
            if not p.is_file(): continue
            if any(part in skip_dirs for part in p.parts): continue
            if p.suffix.lower() not in include_ext: continue
            if p.name==out.name: continue
            z.write(p,p.as_posix()); n+=1
        # ensure runner + readme present
    print('bundle',out,'files',n,'bytes',out.stat().st_size)

def cmd_status(a):
    rep=load('info_gate_report.json',{})
    P=load('project_passport.json',{})
    print('control',P['clusters']['control'])
    print('gate ok_to_launch',rep.get('ok_to_launch'),'missing',rep.get('missing_count'),'blockers',rep.get('launch_blockers'))
    print('approved titles',list(load('approved_titles.json',{})))

def _logged(name, fn, a):
    try:
        fn(a); _paths.stage_log(name, True)
    except SystemExit as e:
        _paths.stage_log(name, False, f'SystemExit {e}'); raise
    except Exception as e:
        _paths.stage_log(name, False, repr(e)); raise

def cmd_all(a):
    for name, fn in [('apply-decisions',cmd_apply_decisions),('preflight',cmd_preflight),('gate',cmd_gate),
                     ('compose',cmd_compose),('qa',cmd_qa),('finalize',cmd_finalize),('artifact',cmd_artifact),('bundle',cmd_bundle)]:
        _logged(name, fn, a)
    print('ALL DONE (запуск пакета остаётся заблокированным шлюзом до утверждения оставшихся вопросов)')

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('stage',choices=['apply-decisions','preflight','gate','compose','qa','finalize','artifact','bundle','status','all'])
    ap.add_argument('--force',action='store_true',help='собрать утверждённые кластеры даже при частичной готовности (осторожно)')
    ap.add_argument('--recompose-a2',action='store_true')
    a=ap.parse_args()
    {'apply-decisions':cmd_apply_decisions,'preflight':cmd_preflight,'gate':cmd_gate,'compose':cmd_compose,'qa':cmd_qa,'finalize':cmd_finalize,'artifact':cmd_artifact,'bundle':cmd_bundle,'status':cmd_status,'all':cmd_all}[a.stage](a)

if __name__=='__main__':
    main()
