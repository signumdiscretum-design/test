# build_approval_console.py — интерактивная панель утверждений (самодостаточный HTML)
import sys as _sys; from pathlib import Path as _P; _sys.path.insert(0, str(_P(__file__).resolve().parent)); import paths as _paths
import json, html
from pathlib import Path

def load(p,d=None):
    p=_paths.resolve(p); return json.loads(p.read_text(encoding='utf-8')) if p.exists() else d
T=load('titles_for_approval.json',{})
A5=load('A5_SPECIFICS_PROPOSAL.json',{})
P=load('project_passport.json',{})
pending={k:v for k,v in T.items() if k not in ('A1','A2')}
clusters=[cid for cid in P['clusters'] if cid!='control']

def esc(x): return html.escape(str(x))

title_blocks=[]
for cid,v in pending.items():
    title_blocks.append(f'''
    <div class="item" data-cid="{cid}">
      <div class="item-h"><b>{cid}</b> · {esc(P['clusters'][cid]['topic'])}</div>
      <label class="opt"><input type="radio" name="title_{cid}" value="main" checked> {esc(v['title'])} <span class="len">{len(v['title'])} симв.</span></label>
      <label class="opt"><input type="radio" name="title_{cid}" value="alt"> {esc(v.get('alt',''))} <span class="len">{len(v.get('alt',''))} симв.</span></label>
      <label class="opt"><input type="radio" name="title_{cid}" value="custom"> свой вариант:</label>
      <input type="text" class="custom-title" data-cid="{cid}" placeholder="введите заголовок (≤50)" maxlength="50">
    </div>''')

brand_checks=''.join(f'<label class="opt"><input type="checkbox" class="brand" value="{esc(c["name"])}"> {esc(c["name"])}</label>' for c in A5.get('candidates',[]))

def deficit_block(cid):
    cl=P['clusters'][cid]; n=len(cl['queries']); need=7-n
    items=''.join(f'<li>{esc(q)} — {f:,}</li>'.replace(',',' ') for q,f in sorted(cl['queries'].items(),key=lambda kv:-kv[1]))
    opts=''.join(f'<option value="{c}">{c} — {esc(P["clusters"][c]["topic"])}</option>' for c in clusters if c!=cid)
    return f'''
    <div class="item deficit" data-cid="{cid}">
      <div class="item-h"><b>{cid}</b> · {esc(cl['topic'])} · сейчас {n}/7, нужно добрать ≥{need}</div>
      <ul class="phr">{items}</ul>
      <label class="opt"><input type="radio" name="dec_{cid}" value="add_phrases" checked> Добрать фразы (по одной на строку):</label>
      <textarea class="phrases" data-cid="{cid}" rows="4" placeholder="новая фраза 1&#10;новая фраза 2"></textarea>
      <label class="opt"><input type="radio" name="dec_{cid}" value="merge"> Объединить/поглотить в кластер:</label>
      <select class="merge-target" data-cid="{cid}"><option value="">— выберите —</option>{opts}</select>
      <label class="opt"><input type="radio" name="dec_{cid}" value="wait"> Оставить в ожидании (не запускать)</label>
    </div>'''

html_doc=f'''<!doctype html><html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Панель утверждений — Avito Услуги</title>
<style>
 :root{{--bg:#f5f6f8;--card:#fff;--ink:#1a1d23;--mut:#6b7280;--line:#e5e7eb;--acc:#1f6feb}}
 *{{box-sizing:border-box}} body{{margin:0;font-family:-apple-system,Segoe UI,Roboto,Arial,sans-serif;background:var(--bg);color:var(--ink);line-height:1.5}}
 header{{background:#0f172a;color:#fff;padding:22px 24px}} header h1{{margin:0 0 6px;font-size:20px}} header p{{margin:2px 0;color:#cbd5e1;font-size:13px}}
 .wrap{{max-width:860px;margin:0 auto;padding:20px}}
 section{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px 20px;margin:0 0 16px}}
 h2{{font-size:17px;margin:0 0 10px}} h3{{font-size:14px;margin:14px 0 6px}}
 .item{{border:1px solid var(--line);border-radius:10px;padding:12px 14px;margin:10px 0}}
 .item-h{{font-size:14px;margin-bottom:6px}}
 .opt{{display:block;margin:4px 0;font-size:13px}}
 .len{{color:var(--mut);font-size:12px}}
 input[type=text],textarea,select{{width:100%;padding:7px 9px;border:1px solid var(--line);border-radius:8px;font-size:13px;margin:4px 0;font-family:inherit}}
 textarea{{resize:vertical}}
 .phr{{font-size:12px;color:var(--mut);margin:4px 0;padding-left:20px}}
 .btn{{background:var(--acc);color:#fff;border:none;padding:10px 18px;border-radius:8px;font-size:14px;cursor:pointer;margin:6px 6px 6px 0}}
 .btn.sec{{background:#334155}}
 .note{{background:#fffbeb;border:1px solid #fde68a;color:#92400e;border-radius:10px;padding:10px 12px;font-size:13px;margin:10px 0}}
 #out{{width:100%;min-height:220px;font-family:ui-monospace,Consolas,monospace;font-size:12px}}
 .ok{{color:#166534;font-weight:600}} .bad{{color:#991b1b;font-weight:600}}
 footer{{color:var(--mut);font-size:12px;text-align:center;padding:18px}}
</style></head><body>
<header>
 <h1>Панель утверждений — Avito Услуги (КИПиА / промэлектрика, Казань)</h1>
 <p>Заполните решения и нажмите «Сформировать решения». Полученный JSON можно скопировать и прислать обратно — он снимет блокеры запуска.</p>
 <p>Уже утверждено: заголовок A1, цены всех работ 12000 (входная 6000), бренды A1/A2/A6, объединение A4→A3.</p>
</header>
<div class="wrap">

<section>
 <h2>1. Заголовки черновиков</h2>
 <div class="note">Выберите основной, альтернативный или свой вариант (≤50 символов). A2 и A1 уже утверждены и здесь не показываются.</div>
 {''.join(title_blocks)}
</section>

<section>
 <h2>2. A5 — бренды/устройства РЗА</h2>
 <div class="note">Отметьте только то, что реально обслуживаете. Кандидаты собраны ассистентом по рынку ретрофита/обслуживания; это не доказательство обслуживания.</div>
 {brand_checks}
 <h3>Добавить свои (через запятую)</h3>
 <input type="text" id="brand_custom" placeholder="например: Schneider Sepam, ЭКРА 217">
</section>

<section>
 <h2>3. Дефицит фраз A12 / A13</h2>
 <div class="note">Минимум 7 фраз на карточку. Можно добрать фразы, объединить/поглотить в другой кластер или оставить в ожидании. Текст дефицитной карточки не пишется.</div>
 {deficit_block('A12')}
 {deficit_block('A13')}
</section>

<section>
 <h2>4. Фото-правила (опционально, для этапа фото/выгрузки)</h2>
 <textarea id="photo_rules" rows="5" placeholder='Вставьте JSON avito_photo_rules.json, если уже готов'></textarea>
</section>

<section>
 <h2>5. Сформировать решения</h2>
 <button class="btn" onclick="build()">Сформировать решения</button>
 <button class="btn sec" onclick="copyOut()">Копировать JSON</button>
 <button class="btn sec" onclick="download()">Скачать JSON</button>
 <span id="status"></span>
 <textarea id="out" readonly placeholder="Здесь появится JSON решений"></textarea>
</section>

</div>
<footer>Самодостаточный артефакт. Работает офлайн; экспорт — через копирование или скачивание.</footer>
<script>
const PENDING={json.dumps(list(pending.keys()))};
const DEFICIT={json.dumps({'A12':len(P['clusters']['A12']['queries']),'A13':len(P['clusters']['A13']['queries'])})};
function val(name){{const e=document.querySelector(`input[name="${{name}}"]:checked`);return e?e.value:null;}}
function build(){{
  const titles={{}};
  for(const cid of PENDING){{
    const choice=val('title_'+cid);
    let title='';
    if(choice==='custom'){{title=(document.querySelector(`.custom-title[data-cid="${{cid}}"]`).value||'').trim();}}
    else{{const inp=document.querySelector(`input[name="title_${{cid}}"][value="${{choice}}"]`);title=inp?inp.dataset.title:'';}}
    titles[cid]={{choice,title}};
  }}
  const brands=[...document.querySelectorAll('.brand:checked')].map(x=>x.value);
  const custom=(document.getElementById('brand_custom').value||'').split(',').map(s=>s.trim()).filter(Boolean);
  const deficit={{}};
  for(const cid of ['A12','A13']){{
    const dec=val('dec_'+cid);
    const phrases=(document.querySelector(`.phrases[data-cid="${{cid}}"]`).value||'').split('\\n').map(s=>s.trim()).filter(Boolean);
    const target=document.querySelector(`.merge-target[data-cid="${{cid}}"]`).value;
    deficit[cid]={{decision:dec,phrases,merge_into:target||null,current:DEFICIT[cid],will_have:DEFICIT[cid]+phrases.length}};
  }}
  let photo=null;const pr=(document.getElementById('photo_rules').value||'').trim();
  if(pr){{try{{photo=JSON.parse(pr);}}catch(e){{photo={{raw:pr,parse_error:String(e)}};}}}}
  const out={{generated_at:new Date().toISOString(),titles,brands_A5:{{approved:brands,custom}},deficit,photo_rules:photo}};
  document.getElementById('out').value=JSON.stringify(out,null,2);
  // validation summary
  let msgs=[];
  for(const cid of PENDING){{const t=titles[cid].title;if(!t)msgs.push(cid+': пустой заголовок');else if(t.length>50)msgs.push(cid+': >50 симв.');}}
  if(brands.length+custom.length===0)msgs.push('A5: не отмечен ни один бренд');
  for(const cid of ['A12','A13']){{const d=deficit[cid];if(d.decision==='add_phrases'&&d.will_have<7)msgs.push(cid+': после добора '+d.will_have+'/7');if(d.decision==='merge'&&!d.merge_into)msgs.push(cid+': не выбран кластер для объединения');}}
  const st=document.getElementById('status');
  st.innerHTML=msgs.length?('<span class="bad">Проверьте: '+msgs.join('; ')+'</span>'):'<span class="ok">Готово к отправке</span>';
}}
function copyOut(){{const t=document.getElementById('out');t.select();try{{document.execCommand('copy');}}catch(e){{}}if(navigator.clipboard)navigator.clipboard.writeText(t.value).catch(()=>{{}});}}
function download(){{const blob=new Blob([document.getElementById('out').value],{{type:'application/json'}});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='approval_decisions.json';a.click();}}
</script>
</body></html>'''
_paths.resolve('APPROVAL_CONSOLE.html').write_text(html_doc,encoding='utf-8')
print('approval console written',_paths.resolve('APPROVAL_CONSOLE.html').stat().st_size)
