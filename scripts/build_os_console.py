# build_os_console.py — единый самодостаточный интерфейс PROJECT_OS с подсказками
import sys as _sys; from pathlib import Path as _P; _sys.path.insert(0, str(_P(__file__).resolve().parent)); import paths as _paths
import json, html
from pathlib import Path

def load(p,d=None):
    p=_paths.resolve(p); return json.loads(p.read_text(encoding='utf-8')) if p.exists() else d
def esc(x): return html.escape(str(x))

P=load('project_passport.json',{})
PROF=load('profile.json',{})
GATE=load('info_gate_report.json',{})
T=load('titles_for_approval.json',{})
A5=load('A5_SPECIFICS_PROPOSAL.json',{})
QA=load('pipeline_qa_report.json',[])
PRICES=load('prices_needed.json',{})
DEC=load('decisions.json',{})
CTRL=P['clusters']['control']
clusters={cid:cl for cid,cl in P['clusters'].items() if cid!='control'}
pending={k:v for k,v in T.items() if k not in ('A1','A2')}
approved=load('approved_titles.json',{})

CSS="""
:root{--bg:#f4f6f9;--card:#fff;--ink:#161a22;--mut:#6b7280;--line:#e5e7eb;--acc:#1f6feb;--ok:#166534;--okbg:#dcfce7;--warn:#92400e;--warnbg:#fffbeb;--bad:#991b1b;--badbg:#fee2e2}
*{box-sizing:border-box}body{margin:0;font-family:-apple-system,Segoe UI,Roboto,Arial,sans-serif;background:var(--bg);color:var(--ink);line-height:1.5}
header{background:#0f172a;color:#fff;padding:22px 24px}header h1{margin:0 0 6px;font-size:21px}header p{margin:2px 0;color:#cbd5e1;font-size:13px}
.badge{display:inline-block;padding:3px 10px;border-radius:999px;font-size:12px;font-weight:600;margin-right:6px}
.b-ok{background:var(--okbg);color:var(--ok)}.b-warn{background:var(--warnbg);color:var(--warn)}.b-bad{background:var(--badbg);color:var(--bad)}
.wrap{max-width:1000px;margin:0 auto;padding:20px}
nav{position:sticky;top:0;background:#fff;border-bottom:1px solid var(--line);padding:8px 16px;z-index:10;display:flex;flex-wrap:wrap;gap:4px}
nav button{border:1px solid var(--line);background:#f8fafc;color:var(--ink);padding:6px 12px;border-radius:8px;font-size:13px;cursor:pointer}
nav button.active{background:var(--acc);color:#fff;border-color:var(--acc)}
section.tab{display:none;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:20px 22px;margin:0 0 16px}
section.tab.active{display:block}
h2{font-size:18px;margin:0 0 10px}h3{font-size:15px;margin:16px 0 8px}h4{margin:12px 0 6px}
table{border-collapse:collapse;width:100%;font-size:13px;margin:8px 0}th,td{border:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}th{background:#f3f4f6}
ul{margin:6px 0;padding-left:22px}li{margin:3px 0}
.cards{display:flex;gap:12px;flex-wrap:wrap;margin:10px 0}.kpi{flex:1;min-width:130px;background:#f8fafc;border:1px solid var(--line);border-radius:10px;padding:12px}.kpi .v{font-size:22px;font-weight:700}.kpi .l{font-size:12px;color:var(--mut)}
.hint{background:#eff6ff;border:1px solid #bfdbfe;color:#1e3a8a;border-radius:10px;padding:10px 12px;font-size:13px;margin:10px 0}
.note{background:var(--warnbg);border:1px solid #fde68a;color:var(--warn);border-radius:10px;padding:10px 12px;font-size:13px;margin:10px 0}
.item{border:1px solid var(--line);border-radius:10px;padding:12px 14px;margin:10px 0}
.item-h{font-size:14px;margin-bottom:6px}
.opt{display:block;margin:4px 0;font-size:13px}
.len{color:var(--mut);font-size:12px}
input[type=text],textarea,select{width:100%;padding:7px 9px;border:1px solid var(--line);border-radius:8px;font-size:13px;margin:4px 0;font-family:inherit}
textarea{resize:vertical}
.btn{background:var(--acc);color:#fff;border:none;padding:9px 16px;border-radius:8px;font-size:14px;cursor:pointer;margin:6px 6px 6px 0}
.btn.sec{background:#334155}.btn.ghost{background:#eef2ff;color:var(--acc)}
.ok{color:var(--ok);font-weight:600}.bad{color:var(--bad);font-weight:600}
#out{width:100%;min-height:200px;font-family:ui-monospace,Consolas,monospace;font-size:12px}
.ad{border:1px solid var(--line);border-radius:10px;padding:14px 16px;margin:10px 0;background:#fff}.ad p{margin:7px 0}.ad ul,.ad ol{margin:6px 0;padding-left:22px}
code{background:#f3f4f6;padding:1px 5px;border-radius:4px;font-size:12px}
pre{background:#0f172a;color:#e2e8f0;padding:12px;border-radius:8px;overflow:auto;font-size:12px}
.q{display:inline-block;width:16px;height:16px;line-height:16px;text-align:center;background:#e0e7ff;color:var(--acc);border-radius:50%;font-size:11px;cursor:help;margin-left:4px}
#helpDrawer{position:fixed;right:0;top:0;width:320px;max-width:90vw;height:100%;background:#fff;border-left:1px solid var(--line);box-shadow:-4px 0 16px rgba(0,0,0,.08);padding:18px;overflow:auto;z-index:50;display:none}
#helpDrawer.open{display:block}
#helpBtn{position:fixed;right:18px;bottom:18px;width:48px;height:48px;border-radius:50%;background:var(--acc);color:#fff;border:none;font-size:20px;cursor:pointer;z-index:40;box-shadow:0 4px 12px rgba(0,0,0,.2)}
.close{float:right;border:none;background:none;font-size:18px;cursor:pointer;color:var(--mut)}
footer{color:var(--mut);font-size:12px;text-align:center;padding:18px}
details{margin:8px 0}summary{cursor:pointer;font-weight:600;color:var(--acc)}
"""

def table(headers,rows):
    h='<table><thead><tr>'+''.join(f'<th>{esc(x)}</th>' for x in headers)+'</tr></thead><tbody>'
    for r in rows: h+='<tr>'+''.join(f'<td>{c}</td>' for c in r)+'</tr>'
    return h+'</tbody></table>'

# ---- static blocks ----
cluster_rows=[]
for cid,cl in sorted(clusters.items(),key=lambda kv:int(kv[0][1:])):
    n=len(cl['queries'])
    st='дефицит' if n<7 else ('готов' if cid in approved else 'черновик')
    cluster_rows.append([esc(cid),esc(cl['topic']),str(n),f"{cl['freq']:,}".replace(',',' '),esc(st)])
cluster_tbl=table(['ID','Тема','Фраз','Частота','Статус'],cluster_rows)

qa_rows=[[esc(x['cluster']),'<span class="ok">passed</span>' if x['passed'] else '<span class="bad">FAIL</span>',str(x['chars']),esc(', '.join(x['fails']) or '—')] for x in QA]
qa_tbl=table(['Кластер','QA','Символов','Fail'],qa_rows)

gate_hints={
 'titles_approval':'Откройте вкладку «Утверждения» → выберите заголовки → сформируйте JSON.',
 'brands:A5':'Отметьте реально обслуживаемые бренды A5 во вкладке «Утверждения».',
 'phrases:A12':'Доберите фразы до ≥7, объедините кластер или оставьте в ожидании.',
 'phrases:A13':'Доберите фразы до ≥7, объедините кластер или оставьте в ожидании.',
 'photo_rules':'Вставьте JSON avito_photo_rules.json во вкладке «Утверждения» (блок фото).',
}
gate_items=''
for m in GATE.get('missing',[]):
    h=gate_hints.get(m['id'],'')
    gate_items+=f'<li><b>{esc(m["id"])}</b> — {esc(m.get("question",""))}<div class="hint">Подсказка: {esc(h)}</div></li>'

# titles form
title_blocks=''
for cid,v in pending.items():
    title_blocks+=f'''
    <div class="item">
      <div class="item-h"><b>{cid}</b> · {esc(clusters[cid]['topic'])} <span class="q" title="Заголовок ≤50 символов, без контактов. Основной вариант содержит топ-запрос.">?</span></div>
      <label class="opt"><input type="radio" name="title_{cid}" value="main" data-title="{esc(v['title'])}" checked> {esc(v['title'])} <span class="len">{len(v['title'])} симв.</span></label>
      <label class="opt"><input type="radio" name="title_{cid}" value="alt" data-title="{esc(v.get('alt',''))}"> {esc(v.get('alt',''))} <span class="len">{len(v.get('alt',''))} симв.</span></label>
      <label class="opt"><input type="radio" name="title_{cid}" value="custom"> свой вариант (≤50):</label>
      <input type="text" class="custom-title" data-cid="{cid}" maxlength="50" placeholder="введите заголовок" title="Свой заголовок, не длиннее 50 символов">
    </div>'''

brand_checks=''.join(f'<label class="opt"><input type="checkbox" class="brand" value="{esc(c["name"])}" title="Отметьте, только если реально обслуживаете"> {esc(c["name"])}</label>' for c in A5.get('candidates',[]))

def deficit_block(cid):
    cl=clusters[cid]; n=len(cl['queries']); need=7-n
    items=''.join(f'<li>{esc(q)} — {f:,}</li>'.replace(',',' ') for q,f in sorted(cl['queries'].items(),key=lambda kv:-kv[1]))
    opts=''.join(f'<option value="{c}">{c} — {esc(clusters[c]["topic"])}</option>' for c in sorted(clusters,key=lambda x:int(x[1:])) if c!=cid)
    return f'''
    <div class="item">
      <div class="item-h"><b>{cid}</b> · {esc(cl['topic'])} · сейчас {n}/7, добрать ≥{need} <span class="q" title="Минимум 7 фраз на карточку. Текст дефицитной карточки не пишется.">?</span></div>
      <ul class="len">{items}</ul>
      <label class="opt"><input type="radio" name="dec_{cid}" value="add_phrases" checked> Добрать фразы (по одной на строку):</label>
      <textarea class="phrases" data-cid="{cid}" rows="3" placeholder="новая фраза 1&#10;новая фраза 2" title="Каждая новая фраза с новой строки"></textarea>
      <label class="opt"><input type="radio" name="dec_{cid}" value="merge"> Объединить/поглотить в кластер:</label>
      <select class="merge-target" data-cid="{cid}" title="Выберите кластер-приёмник"><option value="">— выберите —</option>{opts}</select>
      <label class="opt"><input type="radio" name="dec_{cid}" value="wait"> Оставить в ожидании (не запускать)</label>
    </div>'''

prices_rows=[]
for cid,items in PRICES.get('clusters',{}).items():
    for it in items:
        prices_rows.append([esc(cid),esc(it['name']),str(it.get('price','')),esc(it.get('unit',''))])
prices_tbl=table(['Кластер','Услуга','Цена','Ед.'],prices_rows[:60])

a1_html=_paths.resolve('A1_final.html').read_text(encoding='utf-8') if _paths.resolve('A1_final.html').exists() else ''
a2_html=_paths.resolve('A2_final_v3.html').read_text(encoding='utf-8') if _paths.resolve('A2_final_v3.html').exists() else ''

DATA={'pending':list(pending.keys()),'deficit':{'A12':len(clusters['A12']['queries']),'A13':len(clusters['A13']['queries'])}}
data_json=json.dumps(DATA,ensure_ascii=False)

JS="""
const CFG=__DATA__;
function show(tab){
  document.querySelectorAll('section.tab').forEach(s=>s.classList.remove('active'));
  document.querySelectorAll('nav button[data-tab]').forEach(b=>b.classList.remove('active'));
  const sec=document.getElementById('tab-'+tab); if(sec)sec.classList.add('active');
  const btn=document.querySelector('nav button[data-tab="'+tab+'"]'); if(btn)btn.classList.add('active');
  window.scrollTo(0,0);
}
document.querySelectorAll('nav button[data-tab]').forEach(b=>b.addEventListener('click',()=>show(b.dataset.tab)));
document.querySelectorAll('[data-goto]').forEach(b=>b.addEventListener('click',()=>show(b.dataset.goto)));
// help drawer
const drawer=document.getElementById('helpDrawer');
document.getElementById('helpBtn').addEventListener('click',()=>drawer.classList.toggle('open'));
document.getElementById('helpClose').addEventListener('click',()=>drawer.classList.remove('open'));
// dismiss onboarding
const ob=document.getElementById('onboard');
if(ob){document.getElementById('onboardClose').addEventListener('click',()=>ob.style.display='none');}
// approvals
function val(name){const e=document.querySelector('input[name="'+name+'"]:checked');return e?e.value:null;}
function build(){
  const titles={};
  for(const cid of CFG.pending){
    const choice=val('title_'+cid); let title='';
    if(choice==='custom'){title=(document.querySelector('.custom-title[data-cid="'+cid+'"]').value||'').trim();}
    else{const inp=document.querySelector('input[name="title_'+cid+'"][value="'+choice+'"]');title=inp?inp.dataset.title:'';}
    titles[cid]={choice,title};
  }
  const brands=[...document.querySelectorAll('.brand:checked')].map(x=>x.value);
  const custom=(document.getElementById('brand_custom').value||'').split(',').map(s=>s.trim()).filter(Boolean);
  const deficit={};
  for(const cid of ['A12','A13']){
    const dec=val('dec_'+cid);
    const ph=document.querySelector('.phrases[data-cid="'+cid+'"]');
    const phrases=(ph?ph.value:'').split('\\n').map(s=>s.trim()).filter(Boolean);
    const mt=document.querySelector('.merge-target[data-cid="'+cid+'"]');
    const target=mt?mt.value:'';
    deficit[cid]={decision:dec,phrases,merge_into:target||null,current:CFG.deficit[cid],will_have:CFG.deficit[cid]+phrases.length};
  }
  let photo=null;const pr=(document.getElementById('photo_rules').value||'').trim();
  if(pr){try{photo=JSON.parse(pr);}catch(e){photo={raw:pr,parse_error:String(e)};}}
  const out={generated_at:new Date().toISOString(),titles,brands_A5:{approved:brands,custom},deficit,photo_rules:photo};
  document.getElementById('out').value=JSON.stringify(out,null,2);
  let msgs=[];
  for(const cid of CFG.pending){const t=titles[cid].title;if(!t)msgs.push(cid+': пустой заголовок');else if(t.length>50)msgs.push(cid+': >50 симв.');}
  if(brands.length+custom.length===0)msgs.push('A5: не отмечен ни один бренд');
  for(const cid of ['A12','A13']){const d=deficit[cid];if(d.decision==='add_phrases'&&d.will_have<7)msgs.push(cid+': после добора '+d.will_have+'/7');if(d.decision==='merge'&&!d.merge_into)msgs.push(cid+': не выбран кластер');}
  const st=document.getElementById('status');
  st.innerHTML=msgs.length?('<span class="bad">Проверьте: '+msgs.join('; ')+'</span>'):'<span class="ok">Готово к отправке</span>';
}
document.getElementById('buildBtn').addEventListener('click',build);
document.getElementById('copyBtn').addEventListener('click',()=>{const t=document.getElementById('out');t.select();try{document.execCommand('copy');}catch(e){}if(navigator.clipboard)navigator.clipboard.writeText(t.value).catch(()=>{});});
document.getElementById('dlBtn').addEventListener('click',()=>{try{const blob=new Blob([document.getElementById('out').value],{type:'application/json'});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='approval_decisions.json';a.click();}catch(e){alert('Скачивание недоступно в предпросмотре — используйте «Копировать JSON».');}});
// live hint on custom title length
document.querySelectorAll('.custom-title').forEach(inp=>inp.addEventListener('input',()=>{inp.style.borderColor=inp.value.length>50?'#991b1b':'';}));
show('summary');
"""
JS=JS.replace('__DATA__',data_json)

help_content="""
<h3>Как пользоваться</h3>
<ol>
<li><b>Сводка</b> — общее состояние и блокеры.</li>
<li><b>Шлюз</b> — что мешает запуску и как закрыть.</li>
<li><b>Утверждения</b> — выберите заголовки, бренды A5, решение по A12/A13, фото-правила.</li>
<li>Нажмите <b>«Сформировать решения»</b>, скопируйте JSON и пришлите агенту.</li>
<li>Агент применит решения и снимет шлюз.</li>
</ol>
<h3>Статусы</h3>
<ul>
<li><b>готов</b> — заголовок утверждён, QA passed.</li>
<li><b>черновик</b> — текст собран, ждёт утверждения.</li>
<li><b>дефицит</b> — меньше 7 фраз, текст не пишется.</li>
</ul>
<h3>Правила</h3>
<ul>
<li>Заголовок ≤50 символов, без контактов.</li>
<li>Цены только от пользователя: работы 12000, входная 6000.</li>
<li>Бренды — только реально обслуживаемые.</li>
<li>Минимум 7 фраз на карточку.</li>
<li>Правила площадки выше проектных.</li>
</ul>
<h3>Если не работает</h3>
<ul>
<li>В предпросмотре ссылки на другие файлы могут не открываться — этот интерфейс самодостаточен.</li>
<li>Скачивание JSON может блокироваться — используйте «Копировать JSON».</li>
<li>Для полного просмотра откройте файл в браузере или запустите <code>console/serve.py</code>.</li>
</ul>
"""

doc=f'''<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>PROJECT_OS — интерфейс с подсказками</title><style>{CSS}</style></head><body>
<header>
<h1>PROJECT_OS — Операционная система проекта</h1>
<p>Avito Услуги · КИПиА / промэлектрика · Казань · самодостаточный интерфейс</p>
<p><span class="badge b-bad">Запуск заблокирован шлюзом</span><span class="badge b-ok">A2 и A1 — QA passed</span></p>
</header>
<nav>
<button data-tab="summary" class="active">Сводка</button>
<button data-tab="clusters">Кластеры</button>
<button data-tab="qa">QA / Карточки</button>
<button data-tab="gate">Шлюз</button>
<button data-tab="approve">Утверждения</button>
<button data-tab="prices">Цены</button>
<button data-tab="help">Подсказки</button>
<button data-tab="files">Файлы</button>
</nav>
<div class="wrap">

<div class="hint" id="onboard">
<b>Быстрый старт:</b> перейдите во вкладку <button class="btn ghost" data-goto="approve" style="padding:2px 8px;font-size:12px">Утверждения</button>, закройте блокеры и сформируйте JSON. Кнопка <b>?</b> справа внизу открывает подсказки.
<button class="close" id="onboardClose" title="Скрыть">×</button>
</div>

<section id="tab-summary" class="tab active">
<h2>Сводка</h2>
<div class="cards">
<div class="kpi" title="Количество кластеров в паспорте"><div class="v">{CTRL['ads']}</div><div class="l">кластеров</div></div>
<div class="kpi" title="Суммарное число фраз"><div class="v">{CTRL['phrases']}</div><div class="l">фраз</div></div>
<div class="kpi" title="Суммарная частотность"><div class="v">{CTRL['freq_sum']:,}</div><div class="l">частота</div></div>
<div class="kpi" title="Число блокеров запуска"><div class="v">{GATE.get('launch_blockers',0)}</div><div class="l">блокеров</div></div>
</div>
<div class="note">Шлюз не обходится: запуск заблокирован до утверждения заголовков, брендов A5 и решения по A12/A13. Фото-правила — на этапе фото/выгрузки.</div>
<p><button class="btn" data-goto="approve">Закрыть блокеры →</button> <button class="btn sec" data-goto="gate">Что блокирует?</button></p>
</section>

<section id="tab-clusters" class="tab">
<h2>Кластеры</h2>
<div class="hint">Подсказка: «дефицит» — меньше 7 фраз, текст не пишется; «черновик» — ждёт утверждения заголовка; «готов» — утверждён и прошёл QA.</div>
{cluster_tbl}
</section>

<section id="tab-qa" class="tab">
<h2>QA / Карточки</h2>
<div class="hint">Подсказка: QA passed — машинная проверка пройдена. B1 ≤130, длина ~1700, жирный только ключи/числа, без переспама.</div>
{qa_tbl}
<details><summary>Текст A1</summary><div class="ad">{a1_html}</div></details>
<details><summary>Текст A2</summary><div class="ad">{a2_html}</div></details>
</section>

<section id="tab-gate" class="tab">
<h2>Шлюз запуска</h2>
<p>ok_to_launch: <b>{GATE.get('ok_to_launch')}</b> · missing: {GATE.get('missing_count')} · launch_blockers: {GATE.get('launch_blockers')}</p>
<ul>{gate_items}</ul>
<p><button class="btn" data-goto="approve">Перейти к утверждениям →</button></p>
</section>

<section id="tab-approve" class="tab">
<h2>Утверждения</h2>
<div class="hint">Подсказка: заполните все блоки и нажмите «Сформировать решения». JSON можно скопировать и прислать агенту — он применит решения и снимет шлюз. Уже утверждено: A1, A2, цены 12000/6000, бренды A1/A2/A6.</div>
<h3>1. Заголовки <span class="q" title="Выберите основной, альтернативный или свой вариант ≤50 символов">?</span></h3>
{title_blocks}
<h3>2. Бренды A5 <span class="q" title="Отметьте только реально обслуживаемые бренды/устройства РЗА">?</span></h3>
<div class="note">Кандидаты собраны по рынку; это не доказательство обслуживания. Отметьте то, что реально делаете.</div>
{brand_checks}
<input type="text" id="brand_custom" placeholder="добавить свои через запятую" title="Свои бренды через запятую">
<h3>3. Дефицит A12 / A13 <span class="q" title="Минимум 7 фраз. Добрать, объединить или оставить в ожидании.">?</span></h3>
{deficit_block('A12')}
{deficit_block('A13')}
<h3>4. Фото-правила <span class="q" title="Вставьте JSON avito_photo_rules.json, если готов. Блокирует фото/экспорт.">?</span></h3>
<textarea id="photo_rules" rows="4" placeholder='Вставьте JSON avito_photo_rules.json'></textarea>
<h3>5. Сформировать решения</h3>
<button class="btn" id="buildBtn">Сформировать решения</button>
<button class="btn sec" id="copyBtn">Копировать JSON</button>
<button class="btn sec" id="dlBtn">Скачать JSON</button>
<span id="status"></span>
<textarea id="out" readonly placeholder="Здесь появится JSON решений"></textarea>
</section>

<section id="tab-prices" class="tab">
<h2>Цены</h2>
<div class="hint">Подсказка: источник цен — только пользователь. Все работы 12000, входная «Выезд на осмотр» 6000.</div>
<p>Подтверждено: все работы <b>{DEC['prices']['all_work']}</b> · входная <b>{DEC['prices']['entry_service']['price']}</b>.</p>
{prices_tbl}
</section>

<section id="tab-help" class="tab">
<h2>Подсказки</h2>
{help_content}
</section>

<section id="tab-files" class="tab">
<h2>Файлы и команды</h2>
<div class="hint">Подсказка: в предпросмотре ссылки на другие файлы могут не открываться. Откройте пакет в браузере или запустите локальный сервер.</div>
<pre>cd PROJECT_OS
python3 agent_pipeline.py all      # полный цикл
python3 agent_pipeline.py status   # состояние
python3 tests/run_tests.py         # регрессия
python3 console/serve.py           # локальный просмотр</pre>
<h3>Ключевые файлы</h3>
<ul>
<li><code>index.html</code> — этот интерфейс.</li>
<li><code>agent_pipeline.py</code> — ядро конвейера.</li>
<li><code>console/approvals.html</code> — отдельная панель утверждений.</li>
<li><code>docs/</code> — ТЗ, runbook, правила, ADR, handoff.</li>
<li><code>visual/</code> — карта, графики, галерея.</li>
<li><code>reports/</code> — QA, риски, go/no-go.</li>
<li><code>PROJECT_OS.zip</code> — переносимый пакет.</li>
</ul>
</section>

</div>
<button id="helpBtn" title="Открыть подсказки">?</button>
<div id="helpDrawer"><button class="close" id="helpClose" title="Закрыть">×</button>{help_content}</div>
<footer>PROJECT_OS · самодостаточный интерфейс · правила площадки выше проектных</footer>
<script>{JS}</script>
</body></html>'''

targets=[_paths.resolve('PROJECT_OS/index.html'),_paths.resolve('PROJECT_OS/console/os_console.html'),_paths.resolve('PROJECT_OS/console/dashboard.html'),_paths.resolve('OS_CONSOLE.html')]
for t in targets:
    t.parent.mkdir(parents=True,exist_ok=True)
    t.write_text(doc,encoding='utf-8')
print('written',len(doc),'bytes to',[str(t) for t in targets])
