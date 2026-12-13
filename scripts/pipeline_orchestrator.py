# pipeline_orchestrator.py — оркестратор этапов проектного конвейера
import sys as _sys; from pathlib import Path as _P; _sys.path.insert(0, str(_P(__file__).resolve().parent)); import paths as _paths
# python pipeline_orchestrator.py init
# python pipeline_orchestrator.py preflight
# python pipeline_orchestrator.py verify
# python pipeline_orchestrator.py capacity
# python pipeline_orchestrator.py specifics
# python pipeline_orchestrator.py gate
# python pipeline_orchestrator.py qa-a2
# python pipeline_orchestrator.py status
import json, subprocess, sys, argparse
from pathlib import Path
from datetime import datetime, timezone
import info_gate

STATE='pipeline_state.json'

def load(p, default=None):
    p=Path(p)
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else default

def save_state(s):
    Path(STATE).write_text(json.dumps(s,ensure_ascii=False,indent=2),encoding='utf-8')

def init():
    s={'created_at':datetime.now(timezone.utc).isoformat(),'capacity_mode':'unlimited','stages':{}}
    for name in ['profile','preflight','verify','capacity','specifics','generation','qa','photo','export']:
        s['stages'][name]={'status':'pending'}
    save_state(s)
    print(STATE)

def run_cmd(cmd):
    r=subprocess.run(cmd,shell=isinstance(cmd,str),text=True,capture_output=True)
    return {'cmd':cmd,'returncode':r.returncode,'stdout':r.stdout,'stderr':r.stderr}

def stage(name, fn):
    s=load(STATE,{'stages':{}})
    res=fn()
    s.setdefault('stages',{})[name]={'status':'done' if res.get('ok',True) else 'failed','updated_at':datetime.now(timezone.utc).isoformat(),'result':res}
    save_state(s)
    print(json.dumps(res,ensure_ascii=False,indent=2))
    if not res.get('ok',True): raise SystemExit(2)

def preflight():
    r=run_cmd([sys.executable,'preflight_protected.py','queries.tsv','project_passport.json','profile.json','--out-dir','.'])
    return {'ok':r['returncode']==0,'cmd':r}

def verify():
    rep=load('preflight_protected_report.json',{})
    return {'ok':rep.get('ok',False),'report':rep}

def capacity():
    P=load('project_passport.json')
    rows=[]
    for cid,cl in P['clusters'].items():
        if cid=='control': continue
        n=len(cl['queries'])
        status='ready' if n>=7 else 'awaiting_phrases'
        if cl.get('intent_check'): status='intent_check'
        rows.append({'cluster':cid,'topic':cl['topic'],'freq':cl['freq'],'phrases':n,'need_more':max(0,7-n),'status':status})
    rows.sort(key=lambda r:-r['freq'])
    _paths.resolve('capacity_unlimited.json').write_text(json.dumps({'capacity_mode':'unlimited','clusters':rows},ensure_ascii=False,indent=2),encoding='utf-8')
    return {'ok':True,'capacity_mode':'unlimited','ready':sum(r['status']=='ready' for r in rows),'awaiting_phrases':sum(r['status']=='awaiting_phrases' for r in rows)}

def specifics():
    r=run_cmd([sys.executable,'brand_candidates.py','--profile','profile.json','--passport','project_passport.json','--normalized','avito_export_2026-12-01_normalized.json','--out','brand_candidates_auto.json'])
    return {'ok':r['returncode']==0,'cmd':r}

def qa_a2():
    r=run_cmd([sys.executable,'-c',"import json;from pathlib import Path;import avito_ad_gen_v3 as g;R=json.loads(_paths.resolve('result_A2_v3.json').read_text(encoding='utf-8'));html=_paths.resolve('A2_final_v3.html').read_text(encoding='utf-8');inp=json.loads(_paths.resolve('input_A2_from_passport.json').read_text(encoding='utf-8'));archive=json.loads(_paths.resolve('texts_archive.json').read_text(encoding='utf-8'));q=g.qa(inp,{**R['result'],'text_html':html},archive);_paths.resolve('A2_machine_qa_v3.json').write_text(json.dumps(q,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(q,ensure_ascii=False))"])
    q=load('A2_machine_qa_v3.json',{})
    return {'ok':q.get('passed',False),'cmd':r,'qa':q}

def gate():
    rep=info_gate.check()
    _paths.resolve('info_gate_report.json').write_text(json.dumps(rep,ensure_ascii=False,indent=2),encoding='utf-8')
    return {'ok':rep['ok_to_launch'],'report':rep}

def generation():
    # Жёсткий шлюз: не запускать, пока нет нужной информации (правило пользователя, все вопросы).
    rep=info_gate.check()
    _paths.resolve('info_gate_report.json').write_text(json.dumps(rep,ensure_ascii=False,indent=2),encoding='utf-8')
    if not rep['ok_to_launch']:
        return {'ok':False,'blocked_missing_info':True,'missing_count':rep['missing_count'],'report':rep}
    r=run_cmd([sys.executable,'compose_cards.py'])
    return {'ok':r['returncode']==0,'cmd':r}

def status():
    s=load(STATE,{})
    print(json.dumps(s,ensure_ascii=False,indent=2))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('stage',choices=['init','preflight','verify','capacity','specifics','gate','generation','qa-a2','status'])
    a=ap.parse_args()
    if a.stage=='init': init()
    elif a.stage=='status': status()
    elif a.stage=='preflight': stage('preflight',preflight)
    elif a.stage=='verify': stage('verify',verify)
    elif a.stage=='capacity': stage('capacity',capacity)
    elif a.stage=='specifics': stage('specifics',specifics)
    elif a.stage=='gate': stage('gate',gate)
    elif a.stage=='generation': stage('generation',generation)
    elif a.stage=='qa-a2': stage('qa',qa_a2)

if __name__=='__main__':
    main()
