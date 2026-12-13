# info_gate.py — шлюз полноты информации перед запуском генерации/финализации
import sys as _sys; from pathlib import Path as _P; _sys.path.insert(0, str(_P(__file__).resolve().parent)); import paths as _paths
# Правило пользователя: НЕ запускать, пока нет нужной информации. Относится ко всем вопросам.
# python3 info_gate.py            -> отчёт и exit 0 если можно запускать, exit 2 если нельзя
# python3 info_gate.py --json     -> только JSON
import json, sys
from pathlib import Path
from datetime import datetime, timezone

def load(p, default=None):
    p=Path(p)
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else default

def check():
    P=load('project_passport.json',{})
    PROF=load('profile.json',{})
    REG=load('required_info_registry.json',{})
    prices=load('prices_needed.json',{})
    missing=[]
    # registry items
    for item in REG.get('required',[]):
        if item.get('status')!='resolved':
            missing.append(item)
    # auto: prices still null
    for cid,items in (prices.get('clusters') or {}).items():
        nulls=[it['name'] for it in items if it.get('price') is None]
        if nulls:
            missing.append({'id':f'prices:{cid}','scope':'cluster','cluster':cid,'kind':'prices','status':'missing','blocks':['generation','finalization','export'],'question':f'Цены работ для {cid}: {", ".join(nulls)}'})
    # auto: intent checks unresolved
    for cid,ic in (P.get('profile',{}).get('intent_checks') or {}).items():
        if not str(ic.get('status','')).startswith(('resolved','approved')):
            missing.append({'id':f'intent:{cid}','scope':'cluster','cluster':cid,'kind':'intent_check','status':'missing','blocks':['generation','finalization','export'],'question':f'Проверка интента выдачи для {cid}'})
    # auto: phrase deficit
    minph=PROF.get('policy',{}).get('min_phrases_per_ad',7)
    for cid,cl in (P.get('clusters') or {}).items():
        if cid=='control': continue
        n=len(cl.get('queries',{}))
        if n<minph:
            missing.append({'id':f'phrases:{cid}','scope':'cluster','cluster':cid,'kind':'phrases','status':'missing','blocks':['generation','finalization','export'],'question':f'Добрать фразы для {cid} до ≥{minph} (сейчас {n})'})
    ok = not missing
    # дедупликация по id
    seen={}
    for m in missing:
        seen.setdefault(m.get('id'),m)
    missing=list(seen.values())
    launch_blockers=[m for m in missing if set(m.get('blocks',[])) & {'generation','finalization'}]
    export_blockers=[m for m in missing if 'export' in m.get('blocks',[])]
    return {'ok_to_launch':not launch_blockers,'ok_to_export':not export_blockers,'checked_at':datetime.now(timezone.utc).isoformat(),'missing_count':len(missing),'launch_blockers':len(launch_blockers),'missing':missing}

def main():
    rep=check()
    _paths.resolve('info_gate_report.json').write_text(json.dumps(rep,ensure_ascii=False,indent=2),encoding='utf-8')
    if '--json' in sys.argv:
        print(json.dumps(rep,ensure_ascii=False,indent=2))
    else:
        print('ok_to_launch:',rep['ok_to_launch'],'missing:',rep['missing_count'])
        for m in rep['missing']:
            print('-',m.get('id'),m.get('question'))
    raise SystemExit(0 if rep['ok_to_launch'] else 2)

if __name__=='__main__':
    main()
