# run_tests.py — регрессионные проверки конвейера
import json, sys, os
from pathlib import Path
os.chdir(Path(__file__).resolve().parent.parent)
sys.path.insert(0,'.')
import avito_ad_gen_v3 as g
def load(p,d=None):
    p=Path(p); return json.loads(p.read_text(encoding='utf-8')) if p.exists() else d
results=[]
def check(name,ok,detail=''):
    results.append({'name':name,'ok':bool(ok),'detail':detail})
P=load('project_passport.json',{})
check('passport_control', P['clusters']['control']['phrases']==sum(len(c['queries']) for k,c in P['clusters'].items() if k!='control'))
gate=load('info_gate_report.json',{})
check('gate_report_exists', 'ok_to_launch' in gate)
prices=load('prices_needed.json',{})
check('prices_confirmed', prices.get('confirmed',{}).get('all_work')==12000)
for cid in ['A1','A2']:
    f=Path(f'result_{cid}.json') if cid=='A1' else Path('result_A2_v3.json')
    o=load(f,{})
    q=o.get('qa',{})
    check(f'qa_{cid}', q.get('passed',False), str(q.get('metrics',{}).get('chars')))
spam=load('anti_spam_check.json',[])
check('anti_spam', all(s['max_identical_tail']<=1 for s in spam) if spam else True)
titles=load('approved_titles.json',{})
check('titles_len', all(len(t)<=50 for t in titles.values()))
excl=load('profile.json',{}).get('policy',{}).get('excluded_professions',[])
check('excluded_professions_set', len(excl)==4)
passed=sum(1 for r in results if r['ok'])
print(json.dumps({'passed':passed,'total':len(results),'results':results},ensure_ascii=False,indent=2))
Path('tests/test_report.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
sys.exit(0 if passed==len(results) else 1)
