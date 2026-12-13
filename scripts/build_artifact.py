# build_artifact.py — единый самодостаточный артефакт проекта (HTML + JSON-снимок)
import sys as _sys; from pathlib import Path as _P; _sys.path.insert(0, str(_P(__file__).resolve().parent)); import paths as _paths
import json, html, base64, hashlib
from pathlib import Path
from datetime import datetime, timezone

def load(p, d=None):
    p=Path(p)
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else d

P=load('project_passport.json',{})
PROF=load('profile.json',{})
STATE=load('pipeline_state.json',{})
MAN=load('project_manifest.json',{})
GATE=load('info_gate_report.json',{})
PRICES=load('prices_needed.json',{})
TITLES=load('titles_for_approval.json',{})
A5=load('A5_SPECIFICS_PROPOSAL.json',{})
REPORT=load('compose_cards_report.json',[])
A2=load('result_A2_v3.json',{})
A1=load('result_A1.json',{})
ARCH=load('texts_archive_v2.json',[])

def esc(x): return html.escape(str(x))
def sha(p):
    p=Path(p)
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else ''

# cluster status notes
notes={
 'A1':'Только услуги; товарные головы паркованы. Заголовок утверждён, QA passed.',
 'A2':'Финализирован v3; B1=130; цены подтверждены.',
 'A3':'Объединён с A4 (ПНР + ЭТЛ/испытания).',
 'A5':'Бренды/устройства РЗА не подтверждены; кандидаты собраны.',
 'A6':'Mixed конкретика утверждена: TSS/SDMO/Cummins/ДГУ/ДЭС/АВР.',
 'A12':'Дефицит фраз (4/7); текст не пишется.',
 'A13':'Дефицит фраз (3/7); текст не пишется.',
 'A14':'Вулканы добавлены; блок A12→A14 перенесён.',
}
cluster_rows=[]
for cid,cl in P['clusters'].items():
    if cid=='control': continue
    n=len(cl['queries']); freq=cl['freq']
    if cl.get('intent_check','').startswith('resolved'): st='service-only'
    elif n<7: st='дефицит'
    elif cid in ('A1','A2'): st='готов текст'
    else: st='черновик'
    cluster_rows.append((cid,cl['topic'],n,freq,st,notes.get(cid,'')))
cluster_rows.sort(key=lambda r:int(r[0][1:]))

# batch drafts
drafts=[x for x in REPORT if x.get('status')=='passed']

# pending titles (exclude A1 approved, A2 final)
pending_titles={k:v for k,v in TITLES.items() if k not in ('A1','A2')}

# snapshot JSON
snapshot={
 'generated_at':datetime.now(timezone.utc).isoformat(),
 'project':'Avito Услуги — КИПиА / промышленная электрика, Казань',
 'assembly_status':MAN.get('assembly_status'),
 'passport_control':P['clusters']['control'],
 'clusters':{cid:{'topic':cl['topic'],'phrases':len(cl['queries']),'freq':cl['freq'],'queries':cl['queries']} for cid,cl in P['clusters'].items() if cid!='control'},
 'policy':PROF.get('policy',{}),
 'launch_gate':GATE,
 'prices':PRICES,
 'finals':{
   'A2':{'title':A2.get('result',{}).get('title'),'html_file':'A2_final_v3.html','qa_passed':A2.get('qa',{}).get('passed'),'metrics':A2.get('qa',{}).get('metrics')},
   'A1':{'title':A1.get('result',{}).get('title'),'html_file':'A1_final.html','qa_passed':A1.get('qa',{}).get('passed'),'metrics':A1.get('qa',{}).get('metrics')},
 },
 'pending_titles':pending_titles,
 'A5_candidates':A5.get('candidates',[]),
 'journal':P.get('journal_compressed',{}),
 'files':MAN.get('files',[]),
}
snap_json=json.dumps(snapshot,ensure_ascii=False,indent=2)
_paths.resolve('PROJECT_ARTIFACT.json').write_text(snap_json,encoding='utf-8')
b64=base64.b64encode(snap_json.encode('utf-8')).decode('ascii')

# HTML pieces
def table(headers,rows):
    h='<table><thead><tr>'+''.join(f'<th>{esc(x)}</th>' for x in headers)+'</tr></thead><tbody>'
    for r in rows:
        h+='<tr>'+''.join(f'<td>{c}</td>' for c in r)+'</tr>'
    return h+'</tbody></table>'

cluster_tbl=table(['ID','Тема','Фраз','Частота','Статус','Примечание'],
    [[esc(cid),esc(t),str(n),f'{freq:,}'.replace(',',' '),esc(st),esc(nt)] for cid,t,n,freq,st,nt in cluster_rows])

draft_tbl=table(['Кластер','Заголовок (на утверждение)','Символов','QA','Цены работ'],
    [[esc(x['cluster']),esc(pending_titles.get(x['cluster'],{}).get('title','')),str(x['chars']),'passed','12000'] for x in drafts])

title_tbl=table(['Кластер','Заголовок','A/B'],
    [[esc(k),esc(v['title']),esc(v.get('alt',''))] for k,v in pending_titles.items()])

a5_tbl=table(['Кандидат','Тип'],[[esc(c['name']),esc('терминал' if c['type']=='terminal' else 'терминал РФ')] for c in A5.get('candidates',[])])

def phrases_block(cid):
    cl=P['clusters'][cid]
    items=''.join(f'<li>{esc(q)} — {f:,}'.replace(',',' ')+'</li>' for q,f in sorted(cl['queries'].items(),key=lambda kv:-kv[1]))
    return f'<h4>{esc(cid)} — {esc(cl["topic"])} ({len(cl["queries"])}/7)</h4><ul>{items}</ul>'

gate_items=''.join(f'<li><b>{esc(m["id"])}</b> — {esc(m.get("question",""))}</li>' for m in GATE.get('missing',[]))

journal_items=''.join(f'<li><b>{esc(k)}</b>: {esc(v)}</li>' for k,v in P.get('journal_compressed',{}).items())

orig_files=[f for f in MAN.get('files',[]) if f.get('source') in ('attachment','message')]
gen_files=[f for f in MAN.get('files',[]) if f.get('source') not in ('attachment','message')]
orig_tbl=table(['Файл','Источник','Байт','SHA-256 (кратко)'],
    [[esc(f['path']),esc(f.get('source','')),str(f.get('bytes','')),esc(f.get('sha256','')[:12])] for f in orig_files])
gen_tbl=table(['Файл','Роль','Байт'],
    [[esc(f['path']),esc(f.get('role','')),str(f.get('bytes',''))] for f in gen_files])

a2_html=_paths.resolve('A2_final_v3.html').read_text(encoding='utf-8') if _paths.resolve('A2_final_v3.html').exists() else A2.get('result',{}).get('text_html','')
a1_html=_paths.resolve('A1_final.html').read_text(encoding='utf-8') if _paths.resolve('A1_final.html').exists() else A1.get('result',{}).get('text_html','')
a2m=A2.get('qa',{}).get('metrics',{}); a1m=A1.get('qa',{}).get('metrics',{})

pol=PROF.get('policy',{})
policy_bullets=[
 'Источник цен — только пользователь; все работы 12000, входная 6000.',
 'Не запускать генерацию/финализацию/выгрузку, пока нет нужной информации (ко всем вопросам).',
 'Бренды/конкретика — только после подтверждения; топ рынка не доказывает обслуживание.',
 '«в течение дня» — срок только выезда на осмотр, не ремонта/монтажа.',
 'Исключены профессии: электрик, электромеханик, инженер электрик, механик электрик.',
 'Антиспам: синонимы группируются, описания разные, без одинакового хвоста на каждый ключ.',
 'Дефицит фраз блокирует запуск карточки; минимум 7 фраз.',
 'Объединение/поглощение кластеров — только по явному подтверждению.',
 'Правила площадки выше проектных.',
]
policy_html='<ul>'+''.join(f'<li>{esc(x)}</li>' for x in policy_bullets)+'</ul>'

html_doc=f'''<!doctype html><html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Артефакт проекта — Avito Услуги КИПиА</title>
<style>
 :root{{--bg:#f5f6f8;--card:#fff;--ink:#1a1d23;--mut:#6b7280;--line:#e5e7eb;--acc:#1f6feb;--ok:#166534;--okbg:#dcfce7;--warn:#92400e;--warnbg:#fffbeb;--bad:#991b1b;--badbg:#fee2e2}}
 *{{box-sizing:border-box}}
 body{{margin:0;font-family:-apple-system,Segoe UI,Roboto,Arial,sans-serif;background:var(--bg);color:var(--ink);line-height:1.5}}
 header{{background:#0f172a;color:#fff;padding:26px 24px}}
 header h1{{margin:0 0 6px;font-size:22px}}
 header p{{margin:2px 0;color:#cbd5e1;font-size:13px}}
 .wrap{{max-width:980px;margin:0 auto;padding:22px}}
 .badge{{display:inline-block;padding:3px 10px;border-radius:999px;font-size:12px;font-weight:600}}
 .b-ok{{background:var(--okbg);color:var(--ok)}} .b-warn{{background:var(--warnbg);color:var(--warn)}} .b-bad{{background:var(--badbg);color:var(--bad)}}
 nav{{position:sticky;top:0;background:#fff;border-bottom:1px solid var(--line);padding:10px 24px;font-size:13px;z-index:5}}
 nav a{{margin-right:14px;color:var(--acc);text-decoration:none}}
 section{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:20px 22px;margin:0 0 18px}}
 h2{{font-size:18px;margin:0 0 12px}} h3{{font-size:15px;margin:16px 0 8px}} h4{{margin:12px 0 6px}}
 table{{border-collapse:collapse;width:100%;font-size:13px;margin:8px 0}}
 th,td{{border:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}}
 th{{background:#f3f4f6}}
 ul{{margin:6px 0;padding-left:22px}} li{{margin:3px 0}}
 .cards{{display:flex;gap:12px;flex-wrap:wrap;margin:10px 0}}
 .kpi{{flex:1;min-width:150px;background:#f8fafc;border:1px solid var(--line);border-radius:10px;padding:12px}}
 .kpi .v{{font-size:22px;font-weight:700}} .kpi .l{{font-size:12px;color:var(--mut)}}
 .note{{background:var(--warnbg);border:1px solid #fde68a;color:var(--warn);border-radius:10px;padding:12px 14px;font-size:13px;margin:10px 0}}
 .ad{{border:1px solid var(--line);border-radius:10px;padding:14px 16px;margin:10px 0;background:#fff}}
 .ad p{{margin:7px 0}} .ad ul,.ad ol{{margin:6px 0;padding-left:22px}}
 details{{margin:8px 0}} summary{{cursor:pointer;font-weight:600;color:var(--acc)}}
 .dl{{display:inline-block;background:var(--acc);color:#fff;padding:8px 14px;border-radius:8px;text-decoration:none;font-size:13px;margin:6px 0}}
 code{{background:#f3f4f6;padding:1px 5px;border-radius:4px;font-size:12px}}
 footer{{color:var(--mut);font-size:12px;text-align:center;padding:20px}}
</style></head><body>
<header>
 <h1>Артефакт проекта — Avito Услуги: КИПиА и промышленная электрика</h1>
 <p>Гео: Казань + до 100 км · Аудитория: B2B · Исполнитель: Компания (ИП, без НДС)</p>
 <p>Сформирован: 2026-12-01 · Основание: чат + вложения + рабочие файлы конвейера</p>
 <p><span class="badge b-bad">Запуск заблокирован: не хватает информации</span> <span class="badge b-ok">A2 и A1 — текст готов, QA passed</span></p>
</header>
<nav>
 <a href="#summary">Сводка</a><a href="#rules">Правила</a><a href="#clusters">Кластеры</a><a href="#finals">Готовые</a><a href="#drafts">Черновики</a><a href="#pending">На утверждение</a><a href="#decisions">Решения</a><a href="#files">Файлы</a><a href="#next">Дальше</a>
</nav>
<div class="wrap">

<section id="summary">
 <h2>1. Сводка</h2>
 <div class="cards">
  <div class="kpi"><div class="v">{P['clusters']['control']['ads']}</div><div class="l">кластеров</div></div>
  <div class="kpi"><div class="v">{P['clusters']['control']['phrases']}</div><div class="l">фраз</div></div>
  <div class="kpi"><div class="v">{P['clusters']['control']['freq_sum']:,}</div><div class="l">суммарная частота</div></div>
  <div class="kpi"><div class="v">2</div><div class="l">готовых текста (A2, A1)</div></div>
  <div class="kpi"><div class="v">{GATE.get('launch_blockers',0)}</div><div class="l">блокеров запуска</div></div>
 </div>
 <p>Конвейер собран из присланных модулей без изменения оригиналов. Паспорт обновляется по подтверждённым решениям. Действует правило: <b>не запускать, пока нет нужной информации</b> (ко всем вопросам).</p>
 <div class="note">Открытые вопросы: утверждение заголовков, бренды A5, дефицит фраз A12/A13, фото-правила (на этапе фото/выгрузки).</div>
</section>

<section id="rules">
 <h2>2. Правила и шлюз запуска</h2>
 {policy_html}
 <h3>Блокеры запуска сейчас</h3>
 <ul>{gate_items}</ul>
 <p>Механизм: <code>info_gate.py</code> + <code>required_info_registry.json</code> → <code>info_gate_report.json</code>. Генерация блокируется при <code>ok_to_launch=false</code>.</p>
</section>

<section id="clusters">
 <h2>3. Кластеры</h2>
 {cluster_tbl}
</section>

<section id="finals">
 <h2>4. Готовые тексты</h2>
 <h3>A2 — КИПиА и промышленная автоматика</h3>
 <p>Заголовок: <b>{esc(A2.get('result',{}).get('title',''))}</b> · QA passed · символов {a2m.get('chars','')} · B1 130/130 · цены работ 12000, входная 6000.</p>
 <details open><summary>Текст A2</summary><div class="ad">{a2_html}</div></details>
 <h3>A1 — Частотные преобразователи (только услуги)</h3>
 <p>Заголовок: <b>{esc(A1.get('result',{}).get('title',''))}</b> · QA passed · символов {a1m.get('chars','')} · B1 130/130 · бренды ОВЕН/INVT/Delta · работы 12000.</p>
 <details open><summary>Текст A1</summary><div class="ad">{a1_html}</div></details>
</section>

<section id="drafts">
 <h2>5. Черновики пакета (цены проставлены, заголовки на утверждение)</h2>
 {draft_tbl}
 <p>Антиспам исправлен: синонимы сгруппированы, описания разные. Все черновики прошли машинный QA, но не запускаются до утверждения.</p>
</section>

<section id="pending">
 <h2>6. На утверждение / открытые вопросы</h2>
 <h3>6.1. Заголовки</h3>
 {title_tbl}
 <h3>6.2. A5 — бренды/устройства РЗА (кандидаты собраны ассистентом)</h3>
 {a5_tbl}
 <p>Отметьте, какие реально обслуживаете. Топ рынка не доказывает обслуживание.</p>
 <h3>6.3. Дефицит фраз A12/A13</h3>
 {phrases_block('A12')}
 {phrases_block('A13')}
 <h3>6.4. Фото-правила</h3>
 <p><code>avito_photo_rules.json</code> — передать, когда текстовая часть будет закрыта; блокируют этап фото/выгрузки.</p>
</section>

<section id="decisions">
 <h2>7. Журнал решений</h2>
 <ul>{journal_items}</ul>
</section>

<section id="files">
 <h2>8. Файлы</h2>
 <a class="dl" download="PROJECT_ARTIFACT.json" href="data:application/json;base64,{b64}">Скачать JSON-снимок артефакта</a>
 <h3>8.1. Исходники пользователя (без изменений)</h3>
 {orig_tbl}
 <h3>8.2. Созданные модули / данные / отчёты</h3>
 <details><summary>Показать {len(gen_files)} файлов</summary>{gen_tbl}</details>
</section>

<section id="next">
 <h2>9. Что дальше</h2>
 <ol>
  <li>Утвердить заголовки черновиков (или прислать правки).</li>
  <li>Подтвердить бренды A5 из списка кандидатов.</li>
  <li>Решить A12/A13: добрать фразы до ≥7, объединить/поглотить или оставить в ожидании.</li>
  <li>После закрытия вопросов — снять шлюз и запустить генерацию/финализацию пакета.</li>
  <li>Перед фото/выгрузкой — получить <code>avito_photo_rules.json</code> и выполнить фото-сверку.</li>
 </ol>
</section>

</div>
<footer>Артефакт сформирован автоматически на основе чата, вложений и рабочих файлов. JSON-снимок прилагается.</footer>
</body></html>'''
_paths.resolve('PROJECT_ARTIFACT.html').write_text(html_doc,encoding='utf-8')
print('artifact written; html bytes',_paths.resolve('PROJECT_ARTIFACT.html').stat().st_size,'json bytes',_paths.resolve('PROJECT_ARTIFACT.json').stat().st_size)
