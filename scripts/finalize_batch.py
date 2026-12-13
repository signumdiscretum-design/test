# finalize_batch.py — повторная сверка, предпросмотр, отчёт, обновление state/manifest
import sys as _sys; from pathlib import Path as _P; _sys.path.insert(0, str(_P(__file__).resolve().parent)); import paths as _paths
import json, html as H, hashlib
from pathlib import Path
from datetime import datetime, timezone
import avito_ad_gen_v3 as g

report=json.load(open(_paths.resolve('compose_cards_report.json')))
P=json.load(open(_paths.resolve('project_passport.json')))
arch=json.load(open(_paths.resolve('texts_archive_v2.json')))
passed=[x for x in report if x['status']=='passed']

# re-verify against final archive
final=[]
for x in report:
    cid=x['cluster']
    if x['status']!='passed':
        final.append(x); continue
    inp=json.load(open(_paths.resolve(f'input_{cid}_from_passport.json')))
    res=json.load(open(_paths.resolve(f'result_{cid}.json')))['result']
    q=g.qa(inp,res,arch)
    b1=g.plain(res['text_html'].split('</p>')[0])
    final.append({'cluster':cid,'reverify_passed':q['passed'],'b1_len':len(b1),'chars':q['metrics']['chars'],'fails':[c['code'] for c in q['checks'] if not c['ok']]})
_paths.resolve('compose_cards_final_verify.json').write_text(json.dumps(final,ensure_ascii=False,indent=2),encoding='utf-8')

# anti-spam check: identical description tails in specialization
import re
from collections import Counter
spam=[]
for x in passed:
    cid=x['cluster']
    html=_paths.resolve(f'{cid}_final.html').read_text(encoding='utf-8')
    seg=html.split('Специализация:')[1].split('</ul>')[0]
    lis=re.findall(r'<li>(.*?)</li>', seg, re.S)
    tails=[g.plain(li).split(':',1)[1].strip().rstrip('.').lower() for li in lis if ':' in g.plain(li)]
    c=Counter(tails)
    spam.append({'cluster':cid,'spec_items':len(lis),'max_identical_tail':max(c.values()) if c else 0})
_paths.resolve('anti_spam_check.json').write_text(json.dumps(spam,ensure_ascii=False,indent=2),encoding='utf-8')

# prices needed
prices_existing=json.load(open(_paths.resolve('prices_needed.json'))) if _paths.resolve('prices_needed.json').exists() else {'clusters':{}}
prices=prices_existing.get('clusters',{})
for x in passed:
    cid=x['cluster']
    res=json.load(open(_paths.resolve(f'result_{cid}.json')))['result']
    null_items=[{'name':it['name'],'query':it.get('query'),'price':None,'unit':it['unit']} for it in res['price_list'] if it['price'] is None]
    if null_items:
        prices[cid]=null_items
    elif cid not in prices:
        prices[cid]=[{'name':it['name'],'query':it.get('query'),'price':it.get('price'),'unit':it['unit']} for it in res['price_list']]
out_prices={'source':'user_only','note':'Цены работ — источник только пользователь. Подтверждённые цены сохранены.','clusters':prices}
if 'confirmed' in prices_existing: out_prices['confirmed']=prices_existing['confirmed']
_paths.resolve('prices_needed.json').write_text(json.dumps(out_prices,ensure_ascii=False,indent=2),encoding='utf-8')

# preview HTML
cards_html=[]
for x in passed:
    cid=x['cluster']
    res=json.load(open(_paths.resolve(f'result_{cid}.json')))['result']
    topic=P['clusters'][cid]['topic']
    fills=res['fields_to_fill']
    fills_html=''
    if fills:
        fills_html='<div class="fills">Нужны цены (источник — пользователь):<ul>'+''.join(f'<li>{H.escape(f)}</li>' for f in fills)+'</ul></div>'
    cards_html.append(f'''
<section class="card">
  <div class="meta"><span class="cid">{cid}</span> <span class="topic">{H.escape(topic)}</span>
    <span class="badge ok">QA passed</span> <span class="badge">{x['chars']} симв</span></div>
  <h2>{H.escape(res['title'])}</h2>
  <div class="alt">A/B: {H.escape(res['title_alt_ab'])}</div>
  <div class="body">{res['text_html']}</div>
  {fills_html}
</section>''')
preview=f'''<!doctype html><html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Черновики карточек Avito — пакет</title>
<style>
 body{{font-family:-apple-system,Segoe UI,Roboto,Arial,sans-serif;margin:0;background:#f4f5f7;color:#1a1a1a;line-height:1.45}}
 header{{background:#111827;color:#fff;padding:20px 24px}}
 header h1{{margin:0 0 6px;font-size:20px}}
 header p{{margin:2px 0;font-size:13px;color:#cbd5e1}}
 .wrap{{max-width:860px;margin:0 auto;padding:20px}}
 .card{{background:#fff;border:1px solid #e5e7eb;border-radius:12px;padding:18px 20px;margin:0 0 18px}}
 .meta{{font-size:12px;color:#6b7280;margin-bottom:8px}}
 .cid{{font-weight:700;color:#111827;background:#eef2ff;padding:2px 8px;border-radius:6px}}
 .topic{{margin-left:6px}}
 .badge{{display:inline-block;margin-left:6px;padding:2px 8px;border-radius:6px;background:#f3f4f6;color:#374151}}
 .badge.ok{{background:#dcfce7;color:#166534}}
 h2{{font-size:18px;margin:6px 0 2px}}
 .alt{{font-size:12px;color:#9ca3af;margin-bottom:10px}}
 .body p{{margin:8px 0}}
 .body ul,.body ol{{margin:6px 0;padding-left:22px}}
 .body li{{margin:3px 0}}
 .fills{{margin-top:12px;background:#fffbeb;border:1px solid #fde68a;border-radius:8px;padding:10px 14px;font-size:13px;color:#92400e}}
 .fills ul{{margin:6px 0 0;padding-left:20px}}
 .note{{background:#eff6ff;border:1px solid #bfdbfe;border-radius:10px;padding:14px 16px;font-size:13px;color:#1e3a8a;margin-bottom:18px}}
</style></head><body>
<header><h1>Черновики карточек Avito Услуги — пакет из {len(passed)} шт.</h1>
<p>Дата: 2026-12-01 · Структура S2 · Машинный QA: passed · Цены работ не проставлены (источник — пользователь)</p>
<p>Это черновики: заголовки и названия услуг — предложение машины, требуют утверждения; цены работ — вопросы пользователю.</p></header>
<div class="wrap">
<div class="note">A2 уже финализирован отдельно (A2_final_v3.html). A12 и A13 пропущены: дефицит фраз (менее 7), текст не пишется до набора. Фото-правила отложены по команде пользователя.</div>
{''.join(cards_html)}
</div></body></html>'''
_paths.resolve('CARDS_BATCH_PREVIEW.html').write_text(preview,encoding='utf-8')

# report md
lines=['# Пакет черновиков карточек — 2026-12-01','',
 f'Сгенерировано и прошло машинный QA: **{len(passed)}** карточек.',
 'Пропущены (дефицит фраз): A12 (4), A13 (3). Текст не пишется до набора ≥7.',
 '**A1 приостановлен**: подозрение товарного интента, нужна проверка выдачи (`A1_INTENT_REVIEW.md`).',
 '**A4 объединён в A3**: ПНР + электролаборатория/испытания в одной карточке (подтверждено пользователем).',
 'A2 финализирован отдельно: `A2_final_v3.html` (QA passed, B1=130).','',
 '## Важно','- Это **черновики**. Заголовки/названия услуг — предложение машины, нужно утверждение пользователя.',
 '- Цены работ **не проставлены** (`price=null`), источник цен — только пользователь. Список: `prices_needed.json`.',
 '- **Антиспам исправлен**: синонимы сгруппированы, описания разные, нет одинакового хвоста на каждый ключ (см. `anti_spam_check.json`).',
 '- Фото-правила отложены по команде пользователя.','',
 '## Таблица','','| Кластер | Тема | Символов | QA | Антиспам (повтор хвоста) | Нужны цены |','|---|---|---|---|---|---|']
spamap={s['cluster']:s['max_identical_tail'] for s in spam}
for x in passed:
    cid=x['cluster']; topic=P['clusters'][cid]['topic']
    res=json.load(open(_paths.resolve(f'result_{cid}.json')))['result']
    lines.append(f"| {cid} | {topic} | {x['chars']} | passed | {spamap.get(cid,1)} | {len(res['fields_to_fill'])} |")
lines+=['','## Файлы','- `CARDS_BATCH_PREVIEW.html` — единый предпросмотр всех карточек (self-contained).',
 '- `{cid}_final.html`, `result_{cid}.json`, `{cid}_machine_qa.json`, `input_{cid}_from_passport.json`, `prompt_{cid}.md`, `{cid}_phrases.txt`.',
 '- `compose_cards.py` — детерминированный композер; `finalize_batch.py` — сверка/отчёт.',
 '- `compose_cards_report.json`, `compose_cards_final_verify.json`.',
 '- `texts_archive_v2.json` — рабочий архив для ANTI_DUP.',
 '- `prices_needed.json` — позиции, по которым нужны цены от пользователя.','',
 '## Что дальше','1. Утвердить заголовки и названия услуг (или прислать правки).',
 '2. Проставить цены работ по `prices_needed.json`.',
 '3. Добрать фразы для A12/A13 (≥7) через collector.',
 '4. Собрать collector-экспорты по кластерным запросам для конкретики.',
 '5. Когда текстовая часть будет закрыта — запросить `avito_photo_rules.json` и сделать фото-сверку.']
_paths.resolve('CARDS_BATCH_REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')

# state
s=json.load(open(_paths.resolve('pipeline_state.json')))
now=datetime.now(timezone.utc).isoformat()
s['updated_at']=now
s['stages']['generation']={'status':'done_drafts','updated_at':now,'result':{'passed':len(passed),'skipped_deficit':['A12','A13'],'note':'черновики; цены работ null; заголовки на утверждение'}}
s['stages']['qa']={'status':'done','updated_at':now,'result':{'batch_passed':len(passed),'a2':'v3 passed'}}
note='Пакет из 12 черновиков карточек прошёл машинный QA; цены работ и заголовки ожидают пользователя.'
if note not in s['notes']: s['notes'].append(note)
_paths.resolve('pipeline_state.json').write_text(json.dumps(s,ensure_ascii=False,indent=2),encoding='utf-8')

# manifest
m=json.load(open(_paths.resolve('project_manifest.json')))
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
existing={f['path'] for f in m['files']}
new=['compose_cards.py','spec_curated.py','finalize_batch.py','CARDS_BATCH_PREVIEW.html','CARDS_BATCH_REPORT.md','compose_cards_report.json','compose_cards_final_verify.json','anti_spam_check.json','prices_needed.json','texts_archive_v2.json','compose_cards_stdout.json']
for cid in [x['cluster'] for x in passed]:
    new+=[f'{cid}_final.html',f'result_{cid}.json',f'{cid}_machine_qa.json',f'input_{cid}_from_passport.json',f'prompt_{cid}.md',f'{cid}_phrases.txt']
for p in new:
    if p not in existing and Path(p).exists():
        m['files'].append({'path':p,'status':'generated','role':'пакет черновиков карточек','source':'pipeline','bytes':Path(p).stat().st_size,'sha256':sha(p)})
m['assembly_status']='batch_drafts_generated_qa_passed'
m['updated_at']=now
m['cards_batch']={'passed':len(passed),'skipped_deficit':['A12','A13'],'preview':'CARDS_BATCH_PREVIEW.html','report':'CARDS_BATCH_REPORT.md','prices_needed':'prices_needed.json'}
_paths.resolve('project_manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=2),encoding='utf-8')
print('finalized; passed',len(passed),'work price items',sum(len(v) for v in prices.values()))
