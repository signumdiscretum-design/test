# build_project_os.py — сборка «Операционной системы проекта» (PROJECT_OS)
import sys as _sys; from pathlib import Path as _P; _sys.path.insert(0, str(_P(__file__).resolve().parent)); import paths as _paths
import json, html, shutil, zipfile, hashlib
from pathlib import Path
from datetime import datetime, timezone

ROOT=_paths.resolve('.')
OS=_paths.resolve('PROJECT_OS')
def load(p,d=None):
    p=_paths.resolve(p); return json.loads(p.read_text(encoding='utf-8')) if p.exists() else d
def esc(x): return html.escape(str(x))
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

P=load('project_passport.json',{})
PROF=load('profile.json',{})
GATE=load('info_gate_report.json',{})
DEC=load('decisions.json',{})
TITLES=load('titles_for_approval.json',{})
A5=load('A5_SPECIFICS_PROPOSAL.json',{})
QA=load('pipeline_qa_report.json',[])
SPAM=load('anti_spam_check.json',[])
PRICES=load('prices_needed.json',{})
MAN=load('project_manifest.json',{})
CTRL=P['clusters']['control']
clusters={cid:cl for cid,cl in P['clusters'].items() if cid!='control'}

CSS="""
:root{--bg:#f4f6f9;--card:#fff;--ink:#161a22;--mut:#6b7280;--line:#e5e7eb;--acc:#1f6feb;--ok:#166534;--okbg:#dcfce7;--warn:#92400e;--warnbg:#fffbeb;--bad:#991b1b;--badbg:#fee2e2}
*{box-sizing:border-box}body{margin:0;font-family:-apple-system,Segoe UI,Roboto,Arial,sans-serif;background:var(--bg);color:var(--ink);line-height:1.5}
header{background:#0f172a;color:#fff;padding:26px 24px}header h1{margin:0 0 6px;font-size:22px}header p{margin:2px 0;color:#cbd5e1;font-size:13px}
.wrap{max-width:1040px;margin:0 auto;padding:22px}
.badge{display:inline-block;padding:3px 10px;border-radius:999px;font-size:12px;font-weight:600}
.b-ok{background:var(--okbg);color:var(--ok)}.b-warn{background:var(--warnbg);color:var(--warn)}.b-bad{background:var(--badbg);color:var(--bad)}
nav{position:sticky;top:0;background:#fff;border-bottom:1px solid var(--line);padding:10px 24px;font-size:13px;z-index:5}nav a{margin-right:14px;color:var(--acc);text-decoration:none}
section{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:20px 22px;margin:0 0 18px}
h2{font-size:18px;margin:0 0 12px}h3{font-size:15px;margin:16px 0 8px}
table{border-collapse:collapse;width:100%;font-size:13px;margin:8px 0}th,td{border:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}th{background:#f3f4f6}
ul{margin:6px 0;padding-left:22px}li{margin:3px 0}
.cards{display:flex;gap:12px;flex-wrap:wrap;margin:10px 0}.kpi{flex:1;min-width:140px;background:#f8fafc;border:1px solid var(--line);border-radius:10px;padding:12px}.kpi .v{font-size:22px;font-weight:700}.kpi .l{font-size:12px;color:var(--mut)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:12px}
.tile{border:1px solid var(--line);border-radius:12px;padding:14px;background:#fff}.tile h4{margin:0 0 6px;font-size:14px}.tile p{margin:4px 0;font-size:12px;color:var(--mut)}.tile a{color:var(--acc);text-decoration:none;font-size:13px}
.note{background:var(--warnbg);border:1px solid #fde68a;color:var(--warn);border-radius:10px;padding:12px 14px;font-size:13px;margin:10px 0}
.ad{border:1px solid var(--line);border-radius:10px;padding:14px 16px;margin:10px 0;background:#fff}.ad p{margin:7px 0}.ad ul,.ad ol{margin:6px 0;padding-left:22px}
code{background:#f3f4f6;padding:1px 5px;border-radius:4px;font-size:12px}
pre{background:#0f172a;color:#e2e8f0;padding:12px;border-radius:8px;overflow:auto;font-size:12px}
footer{color:var(--mut);font-size:12px;text-align:center;padding:20px}
"""

def table(headers,rows):
    h='<table><thead><tr>'+''.join(f'<th>{esc(x)}</th>' for x in headers)+'</tr></thead><tbody>'
    for r in rows: h+='<tr>'+''.join(f'<td>{c}</td>' for c in r)+'</tr>'
    return h+'</tbody></table>'

# ---------- copy base ----------
def copy_base():
    if OS.exists(): shutil.rmtree(OS)
    OS.mkdir()
    exts={'.py','.json','.tsv','.js','.html','.md','.txt','.css','.csv'}
    skip={'__pycache__','superseded_A4','Unselected files','.git','uploads','PROJECT_OS'}
    n=0
    for p in sorted(ROOT.rglob('*')):
        if not p.is_file(): continue
        if any(s in p.parts for s in skip): continue
        if p.suffix.lower() not in exts: continue
        if p.name=='AGENT_PIPELINE_BUNDLE.zip': continue
        dest=OS/p.relative_to(ROOT); dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(p,dest); n+=1
    return n

# ---------- docs ----------
def docs():
    d=OS/'docs'; d.mkdir(exist_ok=True)
    (d/'TZ.md').write_text(f"""# Техническое задание — конвейер Avito Услуги

## Цель
Автоматизировать подготовку объявлений Avito Услуги (КИПиА / промышленная электрика, Казань) из исходных данных с машинным QA и защитой от переспама.

## Вход
- Паспорт проекта, профиль, семантическое ядро (queries.tsv), правила площадки, архив текстов.
- Подтверждённые решения пользователя (decisions.json).

## Этапы
1. Применение решений (цены, интент, бренды, объединения, политики).
2. Защищённый предфильтр A+B (паспортные фразы не теряются).
3. Шлюз информации (запуск только при полноте данных).
4. Детерминированная сборка утверждённых карточек.
5. Машинный QA + антиспам.
6. Финализация, предпросмотр, отчёты.
7. Фото-сверка и экспорт (после фото-правил).

## Критерии приёмки
- QA passed по каждой запускаемой карточке; B1 ≤ 130; длина ~1700; жирный только ключи/числа.
- Нет одинаковых описательных хвостов на каждый ключ-синоним.
- Цены только от пользователя; все работы 12000, входная 6000.
- Дефицит фраз (<7) блокирует карточку.
- Запуск блокируется шлюзом до закрытия всех вопросов.

## Ограничения
- Оригиналы пользователя не изменяются.
- Правила площадки выше проектных.
- Бренды/конкретика — только после подтверждения.
""",encoding='utf-8')
    (d/'RUNBOOK.md').write_text("""# Runbook оператора

## Полный цикл
```bash
python3 agent_pipeline.py all
```

## По этапам
```bash
python3 agent_pipeline.py apply-decisions
python3 agent_pipeline.py preflight
python3 agent_pipeline.py gate
python3 agent_pipeline.py compose
python3 agent_pipeline.py qa
python3 agent_pipeline.py finalize
python3 agent_pipeline.py artifact
python3 agent_pipeline.py bundle
python3 agent_pipeline.py status
```

## Как добавить утверждения
1. Внести заголовки в `approved_titles.json` / `decisions.json`.
2. Подтвердить бренды A5, решить A12/A13.
3. Снова `python3 agent_pipeline.py all`.

##Troubleshooting
- `gate` возвращает ok_to_launch=false: закрыть missing-вопросы в реестре.
- QA fail: смотреть `{cid}_machine_qa.json`, править spec_curated/текст, пересобрать.
- Дефицит фраз: добрать до ≥7 или объединить/оставить в ожидании.
""",encoding='utf-8')
    (d/'RULES_REGISTRY.md').write_text("""# Реестр правил

## Приоритет
Правила площадки > проектные правила > предпочтения генератора.

## Площадка (ключевое)
- Заголовок ≤50 символов, без контактов, без подарков без конкретики.
- Жирный только на ключах/числах; front-loading.
- Без эмодзи; без переспама; ФИО/ИП корректно.
- Товарный интент: фраза без сервисного слова — не услуга.

## Проект
- Все работы 12000; входная 6000; источник цен — пользователь.
- «в течение дня» — только выезд на осмотр.
- Исключены профессии: электрик, электромеханик, инженер электрик, механик электрик.
- Минимум 7 фраз на карточку; дефицит блокирует.
- Бренды только после подтверждения; топ рынка не доказывает обслуживание.
- Объединение кластеров только по явному подтверждению.
- Антиспам: синонимы группировать, описания разные.

## Пробелы (см. RULES_GAPS_EXPLAINED.md)
T05, T08, D06, PD03, PD04, T11/D11; soft/internal ломают passed; QA FAIL exit 0.
""",encoding='utf-8')
    adr='\n'.join(f"- **{k}**: {v}" for k,v in P.get('journal_compressed',{}).items())
    (d/'ADR.md').write_text(f"# Журнал решений (ADR)\n\n{adr}\n\n## Подтверждено пользователем\n- Цены всех работ 12000, входная 6000.\n- Заголовок A1: {DEC['titles_approved']['A1']}.\n- A4→A3; A1 service-only; бренды A1/A2/A6; приборы A3.\n",encoding='utf-8')
    (d/'HANDOFF.md').write_text(f"""# Handoff для новой сессии агента

## Состояние
- Контроль: {CTRL['ads']} кластеров / {CTRL['phrases']} фраз / {CTRL['freq_sum']}.
- Готовы: A2 (final v3), A1 (QA passed). Черновики пакета прошли QA, но не запускаются.
- Шлюз: ok_to_launch={GATE.get('ok_to_launch')}, missing={GATE.get('missing_count')}, launch_blockers={GATE.get('launch_blockers')}.

## Блокеры
- Утверждение заголовков остальных кластеров.
- Бренды A5 (кандидаты собраны).
- A12/A13 дефицит фраз.
- Фото-правила (этап фото/выгрузки).

## Точка входа
`python3 agent_pipeline.py all` или открыть `index.html`.

## Правило
Не запускать генерацию/финализацию/выгрузку, пока нет нужной информации (ко всем вопросам).
""",encoding='utf-8')
    (d/'GLOSSARY.md').write_text("""# Глоссарий
- КИПиА — контрольно-измерительные приборы и автоматика.
- ЧП / ПЧ — частотный преобразователь / привод.
- РЗА — релейная защита и автоматика.
- АВР — автоматический ввод резерва.
- ПНР — пусконаладочные работы.
- ЭТЛ — электролаборатория / испытания.
- КТП — комплектная трансформаторная подстанция.
- ЧПУ — числовое программное управление.
- ДГУ / ДЭС — дизель-генераторная установка / электростанция.
- СИЗ — средства индивидуальной защиты.
- ЭДО — электронный документооборот.
""",encoding='utf-8')
    (d/'CLIENT_BRIEF.md').write_text(f"""# Бриф для клиента
- Услуги: КИПиА, промэлектрика, частотные преобразователи, РЗА, генераторы/АВР, щиты, станки, трансформаторы/КТП, освещение, вентиляция, подъемники.
- Гео: Казань + до 100 км. Аудитория: B2B, нежилые объекты.
- Входная услуга: {DEC['prices']['entry_service']['name']} — {DEC['prices']['entry_service']['price']} руб., в течение дня.
- Работы: от {DEC['prices']['all_work']} руб. (подтверждено).
- Гарантия: 1 год на монтажные работы после испытаний и ПНР.
- Оплата: аванс 50% безналично; рассрочка от банка; ИП, без НДС.
""",encoding='utf-8')
    (d/'TERMS_WARRANTY.md').write_text("""# Условия и гарантия
- Гарантия на монтажные работы после испытаний и ПНР; не покрывает эксплуатацию без ввода по нормам РФ.
- Этапы: заявка → осмотр → согласование → работы → испытания → акт → гарантия.
- Материалы: подбор и доставка на исполнителе; расчёт с НДС напрямую поставщику.
- Документы: договор, счёт, акт, закрывающие; ЭДО.
- Допуск на объект: справка об отсутствии судимости, СИЗ.
- Генподрядчикам: только нежилые объекты, нужны ТЗ и бюджет; жилые МКД и быт исключаем.
- Б/у оборудование, неликвиды и остатки КИПиА не покупаем и не продаём.
""",encoding='utf-8')
    (d/'CHAT_SCRIPTS.md').write_text("""# Скрипты чата
## Приветствие
Здравствуйте! Опишите задачу: марка/модель оборудования, симптомы, фото объекта. Выезд на осмотр — 6000 руб., в течение дня.

## Квалификация
1. Что за оборудование (марка, модель)?
2. Что происходит (симптомы, ошибки)?
3. Объект: адрес, тип, доступ?
4. Срочность и бюджет?

## Возражения
- «Дорого»: осмотр фиксирует причину и сумму до работ; гарантия 1 год.
- «Нужно сегодня»: выезд в течение дня; сроки работ согласуем после осмотра.
- «Другой мастер дешевле»: работаем по договору, с актом и гарантией, допуск V.
""",encoding='utf-8')
    (d/'QUESTIONNAIRE.md').write_text("""# Анкета клиента
1. Тип объекта (производство, склад, офис, иное).
2. Оборудование: марка, модель, год.
3. Симптомы / код ошибки.
4. Адрес и доступ на объект.
5. Желаемые сроки.
6. Бюджет / согласование.
7. Контактное лицо и способ связи.
8. Фото / видео объекта.
""",encoding='utf-8')
    (d/'PHOTO_SHOTLIST.md').write_text("""# Фото-шотлист
- Общий вид объекта/щита.
- Шильдик оборудования (марка, модель, серийник).
- Место неисправности / ошибки крупно.
- Схема / паспорт оборудования.
- Результат работ до/после.
- Акт / испытания (без персональных данных).
Требования площадки — в avito_photo_rules.json (ожидается от пользователя).
""",encoding='utf-8')

# ---------- visual ----------
def visual():
    v=OS/'visual'; v.mkdir(exist_ok=True)
    items=sorted(clusters.items(),key=lambda kv:-kv[1]['freq'])
    # mind map
    W,H=900,620; cx,cy=W/2,H/2
    nodes=[]
    import math
    for i,(cid,cl) in enumerate(items):
        ang=2*math.pi*i/len(items)
        x=cx+300*math.cos(ang); y=cy+230*math.sin(ang)
        nodes.append((cid,cl,x,y))
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Arial">']
    svg.append(f'<rect width="{W}" height="{H}" fill="#f8fafc"/>')
    for cid,cl,x,y in nodes:
        svg.append(f'<line x1="{cx}" y1="{cy}" x2="{x}" y2="{y}" stroke="#cbd5e1"/>')
    svg.append(f'<circle cx="{cx}" cy="{cy}" r="60" fill="#0f172a"/><text x="{cx}" y="{cy-6}" fill="#fff" text-anchor="middle" font-size="14">КИПиА</text><text x="{cx}" y="{cy+14}" fill="#cbd5e1" text-anchor="middle" font-size="11">{CTRL["ads"]} кластеров</text>')
    for cid,cl,x,y in nodes:
        svg.append(f'<circle cx="{x}" cy="{y}" r="34" fill="#1f6feb"/><text x="{x}" y="{y-2}" fill="#fff" text-anchor="middle" font-size="12">{cid}</text><text x="{x}" y="{y+13}" fill="#dbeafe" text-anchor="middle" font-size="9">{cl["freq"]:,}</text>'.replace(',',' '))
    svg.append('</svg>')
    (v/'cluster_map.svg').write_text('\n'.join(svg),encoding='utf-8')
    # freq bar chart
    maxf=max(cl['freq'] for _,cl in items); bw=600/maxf
    rows=[]
    for i,(cid,cl) in enumerate(items):
        y=30+i*34; w=cl['freq']*bw
        rows.append(f'<text x="10" y="{y+15}" font-size="12">{cid}</text><rect x="50" y="{y}" width="{w:.0f}" height="20" fill="#1f6feb"/><text x="{55+w:.0f}" y="{y+15}" font-size="11">{cl["freq"]:,}</text>'.replace(',',' '))
    (v/'freq_chart.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="820" height="{40+len(items)*34}" font-family="Arial"><rect width="100%" height="100%" fill="#fff"/>{"".join(rows)}</svg>',encoding='utf-8')
    # coverage
    rows=[]
    for i,(cid,cl) in enumerate(sorted(clusters.items())):
        n=len(cl['queries']); y=30+i*30; w=n*40; color='#166534' if n>=7 else '#991b1b'
        rows.append(f'<text x="10" y="{y+15}" font-size="12">{cid}</text><rect x="50" y="{y}" width="{w}" height="18" fill="{color}"/><text x="{55+w}" y="{y+15}" font-size="11">{n}/7</text>')
    (v/'coverage_chart.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="500" height="{40+len(clusters)*30}" font-family="Arial"><rect width="100%" height="100%" fill="#fff"/><line x1="330" y1="20" x2="330" y2="{30+len(clusters)*30}" stroke="#9ca3af" stroke-dasharray="4"/>{"".join(rows)}</svg>',encoding='utf-8')
    # timeline
    stages=['Решения','Предфильтр','Шлюз','Сборка','QA','Финализация','Фото','Экспорт']
    tl=[]
    for i,s in enumerate(stages):
        x=40+i*105
        tl.append(f'<circle cx="{x}" cy="60" r="10" fill="#1f6feb"/><text x="{x}" y="95" text-anchor="middle" font-size="11">{s}</text>')
        if i<len(stages)-1: tl.append(f'<line x1="{x+10}" y1="60" x2="{x+95}" y2="60" stroke="#cbd5e1"/>')
    (v/'timeline.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="900" height="130" font-family="Arial"><rect width="100%" height="100%" fill="#fff"/>{"".join(tl)}</svg>',encoding='utf-8')
    # gallery
    cards=[]
    for cid in sorted(clusters):
        f=_paths.resolve(f'{cid}_final.html')
        if f.exists():
            cards.append(f'<section class="ad"><h3>{cid} — {esc(clusters[cid]["topic"])}</h3>{f.read_text(encoding="utf-8")}</section>')
    a2=_paths.resolve('A2_final_v3.html')
    if a2.exists(): cards.insert(0,f'<section class="ad"><h3>A2 — КИПиА и автоматика</h3>{a2.read_text(encoding="utf-8")}</section>')
    (v/'gallery.html').write_text(f'<!doctype html><html lang="ru"><head><meta charset="utf-8"><title>Галерея карточек</title><style>{CSS}</style></head><body><header><h1>Галерея карточек</h1></header><div class="wrap">{"".join(cards)}</div></body></html>',encoding='utf-8')

# ---------- reports ----------
def reports():
    r=OS/'reports'; r.mkdir(exist_ok=True)
    qa_rows=[[esc(x['cluster']),'passed' if x['passed'] else 'FAIL',str(x['chars']),esc(', '.join(x['fails']) or '—')] for x in QA]
    (r/'QA_DASHBOARD.html').write_text(f'<!doctype html><html lang="ru"><head><meta charset="utf-8"><title>QA-дашборд</title><style>{CSS}</style></head><body><header><h1>QA-дашборд</h1></header><div class="wrap"><section>{table(["Кластер","QA","Символов","Fail"],qa_rows)}</section></div></body></html>',encoding='utf-8')
    (r/'ANTI_SPAM.md').write_text('# Антиспам\n\n'+json.dumps(SPAM,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    pf=load('preflight_protected_report.json',{})
    (r/'PREFLIGHT.md').write_text('# Предфильтр\n\n```json\n'+json.dumps(pf,ensure_ascii=False,indent=2)+'\n```\n',encoding='utf-8')
    (r/'RISK_REGISTER.md').write_text("""# Реестр рисков
| Риск | Вероятность | Влияние | Митигация |
|---|---|---|---|
| Товарный интент A1 | средняя | высокое | service-only, товарные головы паркованы |
| Переспам синонимов | средняя | высокое | группировка, разные описания, антиспам-проверка |
| Дефицит фраз A12/A13 | высокая | среднее | не писать текст, добрать/объединить |
| Неподтверждённые бренды A5 | высокая | среднее | кандидаты собраны, ждать подтверждения |
| Фото-правила не переданы | высокая | среднее | блокировать фото/экспорт |
| Правила площадки выше проектных | постоянная | высокое | приоритет площадки, шлюз |
""",encoding='utf-8')
    missing='\n'.join(f"- {m['id']}: {m.get('question','')}" for m in GATE.get('missing',[]))
    (r/'OPEN_QUESTIONS.md').write_text(f"# Открытые вопросы\n\n{missing}\n",encoding='utf-8')
    (r/'RACI.md').write_text("""# Матрица ответственности
| Задача | Агент | Пользователь |
|---|---|---|
| Сбор кандидатов брендов | R | C |
| Подтверждение брендов/заголовков | C | A/R |
| Цены | I | A/R |
| Генерация/QA | R/A | I |
| Фото-правила | C | A/R |
| Выгрузка на площадку | R | A |
""",encoding='utf-8')
    (r/'GO_NO_GO.md').write_text(f"""# Go/No-Go чеклист
- [x] Цены подтверждены (12000/6000)
- [x] A1 service-only, заголовок утверждён
- [x] A2 final v3 QA passed
- [ ] Заголовки остальных кластеров утверждены
- [ ] Бренды A5 подтверждены
- [ ] A12/A13 решены (≥7 фраз / объединение / ожидание)
- [ ] Фото-правила переданы
- [ ] Шлюз ok_to_launch=true

Текущий статус: **NO-GO** (launch_blockers={GATE.get('launch_blockers')}).
""",encoding='utf-8')

# ---------- tests ----------
def tests():
    t=OS/'tests'; t.mkdir(exist_ok=True)
    (t/'run_tests.py').write_text('''# run_tests.py — регрессионные проверки конвейера
import json, sys, os
from pathlib import Path
os.chdir(Path(__file__).resolve().parent.parent)
sys.path.insert(0,'.')
import avito_ad_gen_v3 as g
def load(p,d=None):
    p=_paths.resolve(p); return json.loads(p.read_text(encoding='utf-8')) if p.exists() else d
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
    f=_paths.resolve(f'result_{cid}.json') if cid=='A1' else _paths.resolve('result_A2_v3.json')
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
_paths.resolve('tests/test_report.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
sys.exit(0 if passed==len(results) else 1)
''',encoding='utf-8')

# ---------- export ----------
def export():
    e=OS/'export'; e.mkdir(exist_ok=True)
    shutil.copy2('collector_cluster_queries.tsv',e/'collector_plan.tsv')
    (e/'EXPORT_READINESS.md').write_text(f"""# Готовность к экспорту
Статус: **заблокировано** (фото-правила не переданы, шлюз ok_to_launch={GATE.get('ok_to_launch')}).

## Что нужно
1. Закрыть блокеры шлюза (заголовки, бренды A5, A12/A13).
2. Передать avito_photo_rules.json.
3. Выполнить фото-сверку.
4. Сформировать экспортный пакет Avito (CSV/JSON).

## План коллектора
См. collector_plan.tsv — очередь экспортов по кластерам.
""",encoding='utf-8')
    (e/'avito_export_placeholder.json').write_text(json.dumps({'status':'blocked_photo_rules','note':'Экспорт будет сформирован после фото-правил и снятия шлюза.','clusters':list(clusters)},ensure_ascii=False,indent=2),encoding='utf-8')

# ---------- console ----------
def console():
    c=OS/'console'; c.mkdir(exist_ok=True)
    shutil.copy2('APPROVAL_CONSOLE.html',c/'approvals.html')
    snapshot={'control':CTRL,'gate':GATE,'clusters':{cid:{'topic':cl['topic'],'phrases':len(cl['queries']),'freq':cl['freq']} for cid,cl in clusters.items()},'qa':QA,'prices':PRICES.get('confirmed',{}),'titles':TITLES,'a5':A5.get('candidates',[])}
    data_json=json.dumps(snapshot,ensure_ascii=False)
    JS="""
const DATA=__DATA__;
function show(tab){document.querySelectorAll('.tab').forEach(t=>t.style.display='none');document.getElementById(tab).style.display='block';document.querySelectorAll('nav a').forEach(a=>a.classList.remove('active'));}
function render(){
 document.getElementById('kpi').innerHTML=`<div class="kpi"><div class="v">${DATA.control.ads}</div><div class="l">кластеров</div></div><div class="kpi"><div class="v">${DATA.control.phrases}</div><div class="l">фраз</div></div><div class="kpi"><div class="v">${DATA.control.freq_sum.toLocaleString('ru')}</div><div class="l">частота</div></div><div class="kpi"><div class="v">${DATA.gate.launch_blockers}</div><div class="l">блокеров</div></div>`;
 let ct='<table><tr><th>ID</th><th>Тема</th><th>Фраз</th><th>Частота</th></tr>';
 for(const [cid,c] of Object.entries(DATA.clusters)){ct+=`<tr><td>${cid}</td><td>${c.topic}</td><td>${c.phrases}</td><td>${c.freq.toLocaleString('ru')}</td></tr>`;}
 document.getElementById('clusters').innerHTML=ct+'</table>';
 let qt='<table><tr><th>Кластер</th><th>QA</th><th>Символов</th></tr>';
 for(const x of DATA.qa){qt+=`<tr><td>${x.cluster}</td><td>${x.passed?'passed':'FAIL'}</td><td>${x.chars}</td></tr>`;}
 document.getElementById('qa').innerHTML=qt+'</table>';
 document.getElementById('gate').innerHTML='<p>ok_to_launch: <b>'+DATA.gate.ok_to_launch+'</b></p><ul>'+DATA.gate.missing.map(m=>`<li><b>${m.id}</b> — ${m.question||''}</li>`).join('')+'</ul>';
 document.getElementById('prices').innerHTML='<p>Все работы: <b>'+DATA.prices.all_work+'</b> · Входная: <b>'+DATA.prices.entry_service+'</b></p>';
 let tt='<table><tr><th>Кластер</th><th>Заголовок</th></tr>';
 for(const [k,v] of Object.entries(DATA.titles)){tt+=`<tr><td>${k}</td><td>${v.title}</td></tr>`;}
 document.getElementById('titles').innerHTML=tt+'</table>';
 document.getElementById('a5').innerHTML='<ul>'+DATA.a5.map(x=>`<li>${x.name}</li>`).join('')+'</ul>';
}
render();show('summary');
"""
    JS=JS.replace('__DATA__',data_json)
    dash=f'''<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Панель управления PROJECT_OS</title><style>{CSS}
nav a.active{{font-weight:700}}.tab{{display:none}}</style></head><body>
<header><h1>Панель управления — PROJECT_OS</h1><p>КИПиА / промэлектрика, Казань · офлайн-дашборд</p></header>
<nav>
<a href="#" onclick="show('summary');return false">Сводка</a>
<a href="#" onclick="show('clusters');return false">Кластеры</a>
<a href="#" onclick="show('qa');return false">QA</a>
<a href="#" onclick="show('gate');return false">Шлюз</a>
<a href="#" onclick="show('prices');return false">Цены</a>
<a href="#" onclick="show('titles');return false">Заголовки</a>
<a href="#" onclick="show('a5');return false">A5</a>
<a href="approvals.html">Панель утверждений →</a>
</nav>
<div class="wrap">
<section id="summary" class="tab"><h2>Сводка</h2><div class="cards" id="kpi"></div><div class="note">Запуск заблокирован шлюзом до утверждения оставшихся вопросов. Откройте «Панель утверждений», чтобы закрыть блокеры.</div></section>
<section id="clusters" class="tab"><h2>Кластеры</h2></section>
<section id="qa" class="tab"><h2>QA</h2></section>
<section id="gate" class="tab"><h2>Шлюз</h2></section>
<section id="prices" class="tab"><h2>Цены</h2></section>
<section id="titles" class="tab"><h2>Заголовки на утверждение</h2></section>
<section id="a5" class="tab"><h2>A5 — кандидаты брендов</h2></section>
</div><script>{JS}</script></body></html>'''
    (c/'dashboard.html').write_text(dash,encoding='utf-8')
    (c/'serve.py').write_text('''# serve.py — локальный сервер для просмотра PROJECT_OS в браузере
import http.server, socketserver, os, sys
os.chdir(os.path.dirname(os.path.abspath(__file__)) or '.')
os.chdir('..')
PORT=int(sys.argv[1]) if len(sys.argv)>1 else 8000
with socketserver.TCPServer(("0.0.0.0",PORT),http.server.SimpleHTTPRequestHandler) as httpd:
    print(f"PROJECT_OS: http://localhost:{PORT}/index.html")
    httpd.serve_forever()
''',encoding='utf-8')

# ---------- index + readme ----------
def index():
    tiles=[
        ('Панель управления','console/dashboard.html','Интерактивный дашборд: сводка, кластеры, QA, шлюз, цены.'),
        ('Панель утверждений','console/approvals.html','Закрыть блокеры: заголовки, бренды A5, A12/A13, фото-правила.'),
        ('Досье проекта','PROJECT_ARTIFACT.html','Полный артефакт: решения, карточки, файлы.'),
        ('Галерея карточек','visual/gallery.html','Все тексты объявлений в одном месте.'),
        ('Карта кластеров','visual/cluster_map.svg','Mind-map семантического ядра.'),
        ('График частот','visual/freq_chart.svg','Частоты по кластерам.'),
        ('Покрытие фраз','visual/coverage_chart.svg','Фразы vs минимум 7.'),
        ('Таймлайн','visual/timeline.svg','Этапы запуска.'),
        ('QA-дашборд','reports/QA_DASHBOARD.html','Метрики и статусы карточек.'),
        ('Go/No-Go','reports/GO_NO_GO.md','Чеклист готовности к запуску.'),
        ('Реестр рисков','reports/RISK_REGISTER.md','Риски и митигации.'),
        ('Открытые вопросы','reports/OPEN_QUESTIONS.md','Что ждёт пользователя.'),
        ('ТЗ','docs/TZ.md','Техническое задание конвейера.'),
        ('Runbook','docs/RUNBOOK.md','Инструкция оператора.'),
        ('Реестр правил','docs/RULES_REGISTRY.md','Площадка + проект.'),
        ('ADR','docs/ADR.md','Журнал решений.'),
        ('Handoff','docs/HANDOFF.md','Передача новой сессии агента.'),
        ('Экспорт','export/EXPORT_READINESS.md','Готовность и план коллектора.'),
        ('Тесты','tests/run_tests.py','Регрессионные проверки.'),
    ]
    tile_html=''.join(f'<div class="tile"><h4>{esc(t)}</h4><p>{esc(desc)}</p><a href="{href}">Открыть →</a></div>' for t,href,desc in tiles)
    doc=f'''<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>PROJECT_OS — Операционная система проекта</title><style>{CSS}</style></head><body>
<header><h1>PROJECT_OS — Операционная система проекта</h1>
<p>Avito Услуги · КИПиА / промышленная электрика · Казань</p>
<p><span class="badge b-bad">Запуск заблокирован шлюзом</span> <span class="badge b-ok">A2 и A1 — QA passed</span></p></header>
<div class="wrap">
<section><h2>Быстрый старт</h2>
<pre>python3 agent_pipeline.py all      # полный цикл
python3 agent_pipeline.py status   # состояние
python3 console/serve.py           # локальный просмотр в браузере</pre>
<div class="cards">
<div class="kpi"><div class="v">{CTRL['ads']}</div><div class="l">кластеров</div></div>
<div class="kpi"><div class="v">{CTRL['phrases']}</div><div class="l">фраз</div></div>
<div class="kpi"><div class="v">{CTRL['freq_sum']:,}</div><div class="l">частота</div></div>
<div class="kpi"><div class="v">{GATE.get('launch_blockers',0)}</div><div class="l">блокеров</div></div>
</div>
<div class="note">Шлюз не обходится: утвердите заголовки, бренды A5 и решение по A12/A13 через панель утверждений. Фото-правила — на этапе фото/выгрузки.</div>
</section>
<section><h2>Компоненты</h2><div class="grid">{tile_html}</div></section>
<section><h2>Структура</h2><pre>PROJECT_OS/
  index.html            # эта страница
  agent_pipeline.py     # ядро конвейера
  apply_decisions.py, decisions.json
  console/              # дашборд + утверждения + serve.py
  docs/                 # ТЗ, runbook, правила, ADR, handoff, клиентские
  visual/               # SVG-карта, графики, таймлайн, галерея
  reports/              # QA, антиспам, риски, go/no-go, RACI
  export/               # план коллектора, готовность к экспорту
  tests/                # регрессия
  core-модули и данные  # в корне (паспорт, профиль, композер, QA, шлюз)</pre></section>
</div><footer>PROJECT_OS · самодостаточный пакет · правила площадки выше проектных</footer></body></html>'''
    (OS/'index.html').write_text(doc,encoding='utf-8')
    (OS/'README.md').write_text("""# PROJECT_OS — Операционная система проекта

Единый переносимый пакет: ядро конвейера, панель управления, документация, данные, визуал, отчёты, тесты, экспорт.

## Запуск
```bash
python3 agent_pipeline.py all
python3 agent_pipeline.py status
python3 console/serve.py   # локальный просмотр
```
Открыть `index.html` как точку входа.

## Состав
- `agent_pipeline.py` — оркестратор (решения → предфильтр → шлюз → сборка → QA → финализация → артефакты → пакет).
- `console/` — дашборд, панель утверждений, локальный сервер.
- `docs/` — ТЗ, runbook, правила, ADR, handoff, глоссарий, клиентские материалы.
- `visual/` — карта кластеров, графики, таймлайн, галерея карточек.
- `reports/` — QA, антиспам, предфильтр, риски, открытые вопросы, RACI, go/no-go.
- `export/` — план коллектора, готовность к экспорту.
- `tests/` — регрессионные проверки.
- Core-модули и данные в корне.

## Правило
Не запускать генерацию/финализацию/выгрузку, пока нет нужной информации. Шлюз блокирует запуск до утверждения оставшихся вопросов.
""",encoding='utf-8')

def main():
    n=copy_base()
    docs(); visual(); reports(); tests(); export(); console(); index()
    print('base copied',n)
    # zip
    out=_paths.resolve('PROJECT_OS.zip')
    skip={'__pycache__','AGENT_PIPELINE_BUNDLE.zip'}
    cnt=0
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(OS.rglob('*')):
            if not p.is_file(): continue
            if any(s in p.parts for s in skip): continue
            z.write(p,p.relative_to(ROOT)); cnt+=1
    print('PROJECT_OS.zip files',cnt,'bytes',out.stat().st_size)

if __name__=='__main__':
    main()
