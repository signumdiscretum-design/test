# compose_cards.py — детерминированный композер черновиков карточек S2 из паспорта/профиля
import sys as _sys; from pathlib import Path as _P; _sys.path.insert(0, str(_P(__file__).resolve().parent)); import paths as _paths
# python3 compose_cards.py [--only A1,A3] [--dry-run]
# Цены работ не проставляются: price=null, fields_to_fill. Тексты — черновики до цен пользователя.
import json, re, argparse, datetime
from pathlib import Path
import avito_ad_gen_v3 as g
from spec_curated import SPEC
import info_gate

P = json.loads(_paths.resolve('project_passport.json').read_text(encoding='utf-8'))
PROF = json.loads(_paths.resolve('profile.json').read_text(encoding='utf-8'))
ARCH_PATH = _paths.resolve('texts_archive_v2.json')
ARCH = json.loads(ARCH_PATH.read_text(encoding='utf-8')) if ARCH_PATH.exists() else []

EXCL_PROF = PROF['filter']['excluded_professions']
GEO = PROF['geo']['city']
RADIUS = PROF['geo']['radius_km']
ENTRY = PROF['entry_service']
PROOF = PROF['proof']
WARR = PROF['warranty']
TERMS = PROF['terms']
LEGAL = PROF['legal']
FILT = PROF['filter']

SERVICE_LINE = {
 'A1': 'Настройка и ремонт частотных преобразователей для предприятий Казани.',
 'A3': 'ПНР, электролаборатория и испытания для предприятий Казани.',
 'A4': 'Электролаборатория и испытания для предприятий Казани.',
 'A5': 'Релейная защита и автоматика для предприятий Казани.',
 'A6': 'Подключение генераторов и АВР для предприятий Казани.',
 'A7': 'Сборка щитов и шкафов управления для предприятий Казани.',
 'A8': 'Ремонт станков для предприятий Казани.',
 'A9': 'Ремонт трансформаторов и КТП для предприятий Казани.',
 'A10': 'Монтаж светильников и освещения для предприятий Казани.',
 'A11': 'Промышленный электромонтаж для предприятий Казани.',
 'A14': 'Ремонт вентиляции и калориферов для предприятий Казани.',
 'A15': 'Ремонт подъемников и кран-балок для предприятий Казани.',
}
TITLE = {
 'A1': 'Настройка частотного преобразователя и ремонт',
 'A3': 'Наладчик: ПНР, электролаборатория и ЭТЛ',
 'A4': 'Электролаборатория: испытания и измерения',
 'A5': 'Релейная автоматика и защита РЗА',
 'A6': 'Подключение генератора и АВР',
 'A7': 'Сборка щита и шкафов управления',
 'A8': 'Ремонт станков с ЧПУ и токарных',
 'A9': 'Ремонт трансформаторов и КТП',
 'A10': 'Монтаж светильников и освещения',
 'A11': 'Монтаж электрооборудования и муфт',
 'A14': 'Ремонт вентиляции и калориферов',
 'A15': 'Ремонт подъемников и кран-балок',
}
TITLE_ALT = {
 'A1': 'Ремонт и подключение частотных преобразователей',
 'A3': 'Пусконаладочные работы и электролаборатория',
 'A4': 'ЭТЛ: испытания электрооборудования',
 'A5': 'Релейная защита и автоматика РЗА',
 'A6': 'АВР для генератора и монтаж ДГУ',
 'A7': 'Щит автоматики и шкаф управления насосами',
 'A8': 'Ремонт токарных и фрезерных станков',
 'A9': 'Замена трансформатора и монтаж КТП',
 'A10': 'Монтаж освещения и ремонт светильников',
 'A11': 'Монтаж концевой муфты и электрооборудования',
 'A14': 'Ремонт систем вентиляции и калориферов',
 'A15': 'Ремонт кран балки и тельфера',
}
CTA = [
 'Напишите в чат Авито: марка, модель, симптомы.',
 'Напишите в чат: модель, симптомы, фото объекта.',
 'Напишите в чат Авито: модель, что происходит, фото.',
 'Напишите в чат: марка, модель, симптомы и фото.',
]
VISIT = [
 f'Выезд: {GEO} и до {RADIUS} км; дальше — по согласованию.',
 f'Выезд по Казани и до {RADIUS} км; дальние объекты согласуем.',
 f'Работаем: {GEO} и радиус {RADIUS} км; дальше по согласованию.',
]
DISPLAY = {'пч':'ПЧ','этл':'ЭТЛ','пнр':'ПНР','ктп':'КТП','вру':'ВРУ','рза':'РЗА','авр':'АВР','дгу':'ДГУ','дэс':'ДЭС','кипиа':'КИПиА','кипа':'КИП','чпу':'ЧПУ'}
def disp(q):
    words=[DISPLAY.get(w, w) for w in q.split()]
    s=' '.join(words)
    return s[:1].upper() + s[1:]
SCOPE = {
 'A1': 'Работы с частотными преобразователями и ПЧ: параметрирование и подключение; ремонт частотных приводов.',
 'A3': 'Пусконаладочные работы: программа ПНР; проведение и выполнение ПНР; наладка и испытания электрооборудования.',
 'A4': 'Электролаборатория: испытания и измерения электрооборудования; испытание силовых трансформаторов и изоляции.',
 'A5': 'Релейная защита и автоматика, автоматика РЗА, телемеханика и ретрофит ячеек.',
 'A6': 'Генераторы, ДГУ, ДЭС и АВР: подключение и монтаж; настройка автоматики АВР; ремонт.',
 'A7': 'Щиты и шкафы управления: сборка щита и ВРУ; шкаф управления насосами и насосная автоматика; щит автоматики.',
 'A8': 'Ремонт станков: токарных и фрезерных, сверлильных и лазерных, с ЧПУ и металлорежущих; капитальный ремонт и ПНР станков.',
 'A9': 'Трансформаторы, КТП и подстанции: ремонт и замена трансформаторов; монтаж трансформаторов тока; ремонт КТП.',
 'A10': 'Освещение: монтаж и ремонт освещения; светильники, светодиодные светильники и прожекторы; щиты освещения.',
 'A11': 'Промышленный электромонтаж: монтаж электрооборудования; концевые и соединительные муфты; ремонт электрооборудования.',
 'A14': 'Вентиляция и электронагрев: ремонт вентиляции и калориферов; электронагреватели и вулканы; монтаж канальных и крышных вентиляторов.',
 'A15': 'Подъёмное оборудование: ремонт подъемников, кран-балок, талей и тельферов; настройка и подключение пультов управления.',
}

def is_profession(q):
    # целое слово-роль, а не подстрока: 'промышленная электрика' — услуга, не профессия
    return re.search(r'\b(электрик|электромеханик|инженер электрик|механик электрик)\b', q) is not None

# Отдельные биллинговые услуги для прайс-листа (цены ставит пользователь). Без синонимов-дублей.
PRICES = {
 'A1': ['настройка частотного преобразователя','подключение частотного преобразователя','ремонт частотных преобразователей','установка частотного преобразователя','замена частотного преобразователя'],
 'A3': ['пусконаладочные работы','программа пнр','наладка и испытания электрооборудования','испытание силового трансформатора','испытания изоляции электрооборудования','электрические испытания электрооборудования'],
 'A4': ['испытание силового трансформатора','испытания изоляции электрооборудования','электрические испытания электрооборудования'],
 'A5': ['релейная защита и автоматика','ретрофит ячеек','автоматика и телемеханика'],
 'A6': ['подключение генератора','авр для генератора','установка дгу','ремонт дгу'],
 'A7': ['сборка щита','шкаф управления насосами','монтаж вру','ремонт автоматики насоса'],
 'A8': ['ремонт станков','ремонт токарных станков','ремонт станков с чпу','капитальный ремонт станков','пнр станков'],
 'A9': ['ремонт трансформаторов','замена трансформатора','монтаж трансформатора','монтаж ктп'],
 'A10': ['монтаж светильников','монтаж освещения','ремонт освещения','монтаж щита освещения'],
 'A11': ['монтаж электрооборудования','монтаж концевой муфты','монтаж соединительной муфты','ремонт электрооборудования'],
 'A14': ['ремонт вентиляции','установка калориферов','монтаж канального вентилятора','ремонт вулканов'],
 'A15': ['ремонт подъемников','ремонт кран балки','ремонт тали','ремонт тельфера'],
}

def approved_specifics(cid):
    sp = PROF['specifics']['by_cluster'].get(cid)
    if isinstance(sp, dict) and sp.get('approved'):
        return sp.get('kind'), sp.get('items', [])
    if isinstance(sp, list):
        return 'brands', sp
    return None, []

def action_for(q):
    if 'ремонт' in q:
        return 'диагностика, ремонт, проверка'
    if q.startswith('замена'):
        return 'демонтаж, замена, проверка'
    if q.startswith('сборка'):
        return 'компоновка, сборка, проверка'
    if 'испытан' in q or q in ('этл', 'электролаборатория'):
        return 'измерения, испытания, протокол'
    if q.startswith('настройка') or 'настройка' in q:
        return 'настройка, режимы, ввод'
    if q.startswith('подключение') or 'подключение' in q:
        return 'подключение, проверка цепей'
    if q.startswith('монтаж') or q.startswith('установка') or 'монтаж' in q:
        return 'монтаж, подключение, проверка'
    if q.startswith('программа') or 'программа' in q:
        return 'подготовка, согласование'
    if q in ('пнр', 'пусконаладка', 'пусконаладочные работы', 'наладчик'):
        return 'пусконаладка, ввод'
    if 'авр' in q:
        return 'настройка и проверка АВР'
    if 'генератор' in q or 'дгу' in q or 'дэс' in q:
        return 'монтаж, подключение, проверка'
    return 'диагностика, проверка'

def cap(s):
    return s[:1].upper() + s[1:]

def build_input(cid):
    cl = P['clusters'][cid]
    facts = {
        'geo': GEO, 'radius_km': RADIUS,
        'experience': PROOF['experience'], 'objects': PROOF['objects'],
        'equipment': PROOF['equipment'], 'credentials': PROOF['credentials'],
        'warranty_scope': WARR['scope'], 'warranty_exclusions': WARR['exclusions'],
        'terms': TERMS, 'legal': LEGAL, 'filter': FILT,
        'executor_type': PROF['executor_type'],
    }
    kind, items = approved_specifics(cid)
    brands = items if kind == 'brands' else []
    return {
        'cluster_id': cid, 'queries': cl['queries'], 'facts': facts,
        'entry_service': ENTRY, 'brands': brands,
        'force_pricelist': [], 'policy': PROF['policy'],
    }

def compose(cid, inp):
    qs = inp['queries']
    tiers = g.tiers(qs)
    vf = list(tiers['VF'].keys())
    mf = list(tiers['MF'].keys())
    lf = list(tiers['LF'].keys())
    excluded = [q for q in qs if is_profession(q)]
    usable = [q for q in vf + mf + lf if q not in excluded]
    cur = SPEC.get(cid)
    if cur:
        spec_html = cur['html']
        spec_text = cur['text']
        variant_of = cur.get('variant_of', {})
    else:
        spec = usable[:7]
        spec_html = '<p>Специализация:</p><ul>' + ''.join(
            f'<li><strong>{disp(q)}</strong>: {action_for(q)}.</li>' for q in spec) + '</ul>'
        spec_text = spec
        variant_of = {}
    idx = int(re.sub(r'\D', '', cid) or 0)
    kind, items = approved_specifics(cid)
    specifics_html = ''
    if items and kind in ('brands', 'mixed'):
        if kind == 'mixed':
            specifics_html = f'<p>Оборудование: {", ".join(items[:3])}; {", ".join(items[3:])}.</p>'
        else:
            specifics_html = f'<p>Оборудование: {", ".join(items)}.</p>'
    equip = ', '.join(PROOF['equipment'])
    facts_html = ('<p>Факты:</p><ul>'
        f'<li>Опыт: <strong>{PROOF["experience"]}</strong>; объектов: <strong>{PROOF["objects"]}</strong>; допуск: {PROOF["credentials"][0]}.</li>'
        f'<li>Приборы: {equip}.</li>'
        f'<li>Гарантия: {WARR["scope"]}; не покрывает эксплуатацию без ввода по нормам РФ.</li>'
        '</ul>')
    stages_html = (cur.get('stages') if cur else None) or ('<p>Этапы:</p><ol>'
        '<li>Заявка: марка, модель, симптомы.</li>'
        '<li>Осмотр: причина, сумма, срок.</li>'
        '<li>Работы после согласования.</li>'
        '<li>Испытания, акт, гарантия.</li>'
        '</ol>')
    materials_html = [
        '<p>Материалы: подбор и доставка — с нас; оплата с НДС напрямую поставщику.</p>',
        '<p>Материалы: подбор и доставку берём на себя; расчёт с НДС напрямую поставщику.</p>',
        '<p>Материалы: подбираем и доставляем сами; оплата с НДС напрямую поставщику.</p>',
    ][idx % 3]
    cond_items = [
        [f'Оплата: аванс <strong>50%</strong> безналично; рассрочка от банка.',
         'До выезда: схема, паспорт оборудования, доступ.',
         'Допуск: справка об отсутствии судимости, СИЗ.',
         'Сроки: вместе с расчётом стоимости.',
         f'ЭДО; документы: договор, счёт, акт, закрывающие. {LEGAL["status"]}, {LEGAL["vat"]}.'],
        [f'Оплата: аванс <strong>50%</strong> безналичным расчётом; есть рассрочка от банка.',
         'Подготовка: схема, паспорт оборудования, доступ на место.',
         'Допуск на объект: справка об отсутствии судимости, СИЗ.',
         'Сроки: определяются вместе с расчётом стоимости.',
         f'Документы и ЭДО: договор, счёт, акт, закрывающие. {LEGAL["status"]}, {LEGAL["vat"]}.'],
        [f'Оплата: безналичный аванс <strong>50%</strong>; доступна рассрочка от банка.',
         'До выезда: схема и паспорт оборудования, доступ.',
         'Допуск: справка об отсутствии судимости, СИЗ.',
         'Сроки: согласуем вместе с расчётом стоимости.',
         f'ЭДО; документы: договор, счёт, акт, закрывающие. {LEGAL["status"]}, {LEGAL["vat"]}.'],
    ][idx % 3]
    shift = idx % len(cond_items)
    cond_items = cond_items[shift:] + cond_items[:shift]
    conditions_html = '<p>Условия:</p><ul>' + ''.join(f'<li>{x}</li>' for x in cond_items) + '</ul>'
    visit_html = f'<p>{VISIT[idx % len(VISIT)]}</p>'
    cta_html = f'<p>{(cur.get("cta") if cur else None) or CTA[idx % len(CTA)]}</p>'
    important_html = [
        ('<p>Важно:</p><ul>'
         '<li>Генподрядчикам: только нежилые объекты; ТЗ и бюджет. Жилые МКД и быт исключены.</li>'
         '<li>Б/у, неликвиды и остатки КИПиА не покупаем и не продаём.</li></ul>'),
        ('<p>Важно:</p><ul>'
         '<li>Генподрядчикам: берём только нежилые объекты, нужны ТЗ и бюджет; жилые МКД и быт исключаем.</li>'
         '<li>Б/у оборудование, неликвиды и остатки КИПиА не покупаем и не продаём.</li></ul>'),
        ('<p>Важно:</p><ul>'
         '<li>Генподрядчикам: работаем только по нежилым объектам, от вас ТЗ и бюджет; жилые МКД и быт не берём.</li>'
         '<li>Не покупаем и не продаём б/у, неликвиды и остатки КИПиА.</li></ul>'),
    ][idx % 3]
    price_fmt = f'{ENTRY["price"]:,}'.replace(',', ' ')
    b1 = (f'{SERVICE_LINE[cid]} Выезд на осмотр — <strong>{price_fmt}</strong> руб., '
          f'{ENTRY["timing"]}, гарантия <strong>{WARR["term_b1"].split()[0]}</strong> год.')
    html = (f'<p>{b1}</p>' + spec_html + specifics_html + facts_html + stages_html +
            materials_html + conditions_html + visit_html + cta_html + important_html)
    price_list = [{'name': ENTRY['name'], 'price': ENTRY['price'], 'unit': ENTRY['unit'], 'query': None}]
    work_queries = PRICES.get(cid) or [q for q in usable if q not in (set(spec_text) | set(variant_of.keys()))][:6]
    for q in work_queries:
        price_list.append({'name': disp(q), 'price': None, 'unit': 'за услугу', 'query': q})
    fields_to_fill = [f'цена: {disp(q)}' for q in work_queries]
    placement = {'text': spec_text, 'variant_of': variant_of, 'pricelist': work_queries, 'excluded_role': excluded}
    res = {
        'title': TITLE[cid], 'title_alt_ab': TITLE_ALT[cid], 'text_html': html,
        'entry_service': {'name': ENTRY['name'], 'unit': ENTRY['unit']},
        'price_field': {'name': ENTRY['name'], 'unit': ENTRY['unit']},
        'price_list': price_list, 'placement': placement, 'fields_to_fill': fields_to_fill,
    }
    return res

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', default='')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--gate-only', action='store_true')
    a = ap.parse_args()
    gate = info_gate.check()
    _paths.resolve('info_gate_report.json').write_text(json.dumps(gate, ensure_ascii=False, indent=2), encoding='utf-8')
    if a.gate_only:
        print(json.dumps(gate, ensure_ascii=False, indent=2))
        raise SystemExit(0 if gate['ok_to_launch'] else 2)
    if not gate['ok_to_launch']:
        blocked = {'status': 'blocked_missing_info', 'gate': gate}
        _paths.resolve('compose_cards_blocked.json').write_text(json.dumps(blocked, ensure_ascii=False, indent=2), encoding='utf-8')
        print('LAUNCH BLOCKED: нет нужной информации. См. info_gate_report.json')
        for m in gate['missing']:
            print('-', m.get('id'), m.get('question'))
        raise SystemExit(2)
    only = set(x.strip() for x in a.only.split(',') if x.strip())
    report = []
    for cid, cl in P['clusters'].items():
        if cid == 'control' or cid == 'A2':
            continue
        if only and cid not in only:
            continue
        if len(cl['queries']) < PROF['policy']['min_phrases_per_ad']:
            report.append({'cluster': cid, 'status': 'skipped_deficit', 'phrases': len(cl['queries'])})
            continue
        if cl.get('intent_check'):
            report.append({'cluster': cid, 'status': 'skipped_intent_check', 'intent_check': cl['intent_check']})
            continue
        inp = build_input(cid)
        _paths.resolve(f'input_{cid}_from_passport.json').write_text(json.dumps(inp, ensure_ascii=False, indent=2), encoding='utf-8')
        prompt = g.SYSTEM + '\n\n--- ВХОД ---\n' + g.build_user(inp)
        _paths.resolve(f'prompt_{cid}.md').write_text(prompt, encoding='utf-8')
        if a.dry_run:
            report.append({'cluster': cid, 'status': 'prompt_only'})
            continue
        res = compose(cid, inp)
        q = g.qa(inp, res, ARCH)
        _paths.resolve(f'result_{cid}.json').write_text(json.dumps({'result': res, 'qa': q}, ensure_ascii=False, indent=2), encoding='utf-8')
        _paths.resolve(f'{cid}_final.html').write_text(res['text_html'], encoding='utf-8')
        _paths.resolve(f'{cid}_phrases.txt').write_text(g.report(inp, res), encoding='utf-8')
        _paths.resolve(f'{cid}_machine_qa.json').write_text(json.dumps(q, ensure_ascii=False, indent=2), encoding='utf-8')
        if q['passed']:
            ARCH.append({'cluster': cid, 'title': res['title'], 'text': g.plain(res['text_html']),
                         'chars': q['metrics']['chars'], 'date': datetime.date.today().isoformat()})
            ARCH_PATH.write_text(json.dumps(ARCH, ensure_ascii=False, indent=1), encoding='utf-8')
        fails = [c['code'] for c in q['checks'] if not c['ok']]
        report.append({'cluster': cid, 'status': 'passed' if q['passed'] else 'failed',
                       'chars': q['metrics']['chars'], 'bold_share': q['metrics']['bold_share'],
                       'title_chars': q['metrics']['title_chars'], 'fails': fails,
                       'fields_to_fill': res['fields_to_fill']})
    _paths.resolve('compose_cards_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
