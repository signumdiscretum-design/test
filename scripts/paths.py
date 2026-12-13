import json
# paths.py — единая карта путей проекта. Все скрипты обращаются к файлам только через resolve().
# Структура: scripts/ (код), data/ (данные), reports/ (отчёты/логи прогонов), console/ (интерфейсы), docs/ (документация).
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # корень репозитория (рядом с README.md)
DATA, REPORTS, CONSOLE, DOCS = ROOT/'data', ROOT/'reports', ROOT/'console', ROOT/'docs'
CARDS, QA, PROMPTS, RULES, PASSPORTS, EXPORTS = DATA/'cards', DATA/'qa', DATA/'prompts', DATA/'rules', DATA/'passports', DATA/'exports'

# Точные относительные пути (файл -> новый путь)
MAP = {
    # --- данные / passports ---
    'project_passport.json': PASSPORTS/'project_passport.json',
    'profile.json': PASSPORTS/'profile.json',
    'profile_template.json': PASSPORTS/'profile_template.json',
    'own_ids.txt': PASSPORTS/'own_ids.txt',
    'passport_additions_applied.json': PASSPORTS/'passport_additions_applied.json',
    # --- правила ---
    'title rules.json': RULES/'title_rules.json',
    'description rules.json': RULES/'description_rules.json',
    'rules_check_map.json': RULES/'rules_check_map.json',
    'required_info_registry.json': RULES/'required_info_registry.json',
    'structure_universal.json': RULES/'structure_universal.json',
    'capacity_table.json': RULES/'capacity_table.json',
    'capacity_unlimited.json': RULES/'capacity_unlimited.json',
    'USER_REQUEST_TEMPLATES.json': RULES/'USER_REQUEST_TEMPLATES.json',
    # --- решения / утверждения ---
    'decisions.json': DATA/'decisions.json',
    'approval_decisions.json': DATA/'approval_decisions.json',
    'approved_titles.json': DATA/'approved_titles.json',
    'titles_for_approval.json': DATA/'titles_for_approval.json',
    'prices_confirmed.json': DATA/'prices_confirmed.json',
    'prices_needed.json': DATA/'prices_needed.json',
    'A1_product_heads_parked.json': DATA/'A1_product_heads_parked.json',
    'A5_SPECIFICS_PROPOSAL.json': DATA/'A5_SPECIFICS_PROPOSAL.json',
    'brand_candidates_auto.json': DATA/'brand_candidates_auto.json',
    'brand_candidates_draft.json': DATA/'brand_candidates_draft.json',
    'cluster_additions_proposed.json': DATA/'cluster_additions_proposed.json',
    # --- семантика / тексты ---
    'queries.tsv': DATA/'queries.tsv',
    'queries_accepted.json': DATA/'queries_accepted.json',
    'queries_intent_check.json': DATA/'queries_intent_check.json',
    'queries_parked.json': DATA/'queries_parked.json',
    'additional_queries.template.tsv': DATA/'additional_queries.template.tsv',
    'additional_queries_submitted.tsv': DATA/'additional_queries_submitted.tsv',
    'additional_queries_review.json': DATA/'additional_queries_review.json',
    'collector_cluster_queries.tsv': DATA/'collector_cluster_queries.tsv',
    'texts_archive.json': DATA/'texts_archive.json',
    'texts_archive_v2.json': DATA/'texts_archive_v2.json',
    # --- экспорт ---
    'avito_export_2026-12-01.json': EXPORTS/'avito_export_2026-12-01.json',
    'avito_export_2026-12-01_normalized.json': EXPORTS/'avito_export_2026-12-01_normalized.json',
    'avito_export_2026-12-01_report.json': EXPORTS/'avito_export_2026-12-01_report.json',
    # --- состояние конвейера ---
    'pipeline_state.json': DATA/'pipeline_state.json',
    'project_manifest.json': DATA/'project_manifest.json',
    # --- карточки (результаты кластеров) ---
    'PROJECT_ARTIFACT.json': CARDS/'PROJECT_ARTIFACT.json',
    'A2_final_v3.html': CARDS/'A2_final_v3.html',
    'A2_machine_qa_v3.json': QA/'A2_machine_qa_v3.json',
    # --- отчёты ---
    'info_gate_report.json': REPORTS/'info_gate_report.json',
    'pipeline_qa_report.json': REPORTS/'pipeline_qa_report.json',
    'anti_spam_check.json': REPORTS/'anti_spam_check.json',
    'compose_cards_blocked.json': REPORTS/'compose_cards_blocked.json',
    'compose_cards_final_verify.json': REPORTS/'compose_cards_final_verify.json',
    'compose_cards_report.json': REPORTS/'compose_cards_report.json',
    'preflight_protected_report.json': REPORTS/'preflight_protected_report.json',
    'protected_passport_hits.json': REPORTS/'protected_passport_hits.json',
    'A2_platform_check.json': REPORTS/'A2_platform_check.json',
    # --- интерфейс (генерируется в console/) ---
    'OS_CONSOLE.html': CONSOLE/'OS_CONSOLE.html',
    'APPROVAL_CONSOLE.html': CONSOLE/'APPROVAL_CONSOLE.html',
    'CARDS_BATCH_PREVIEW.html': CONSOLE/'CARDS_BATCH_PREVIEW.html',
    'PROJECT_ARTIFACT.html': CONSOLE/'PROJECT_ARTIFACT.html',
    # --- промпты / стартовые файлы ---
    'start_prompt_project.txt': PROMPTS/'start_prompt_project.txt',
    'start_prompt_universal.txt': PROMPTS/'start_prompt_universal.txt',
    '1_start_prompt_universal.txt': PROMPTS/'start_prompt_universal.txt',
    'questionnaire.txt': PROMPTS/'questionnaire.txt',
}

def resolve(name):
    """Ленивое сопоставление имени файла с новым путём; неизвестные имена пишутся в data/."""
    n = str(name)
    if n in ('.', '', ROOT.name, str(ROOT)): return ROOT
    if n in MAP: return MAP[n]
    b = Path(n).name
    if b in MAP: return MAP[b]
    if b.startswith('result_') and b.endswith('.json'): return CARDS/b
    if b.startswith('input_') and b.endswith('_from_passport.json'): return CARDS/b
    if b.endswith('_final.html'): return CARDS/b
    if b.endswith('_machine_qa.json'): return QA/b
    if b.endswith('_phrases.txt'): return QA/b
    if b.startswith('prompt_') and b.endswith('.md'): return PROMPTS/b
    if b.endswith('_stdout.json') or b.endswith('_stdout.txt'): return REPORTS/b
    if 'dryrun' in b or 'report' in b: return REPORTS/b
    return DATA/b


STAGES = ['preflight','gate','compose','qa','finalize','artifact']

def state_load():
    f = DATA/'pipeline_state.json'
    st = json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}
    st.setdefault('stages', {})
    return st

def stage_done(stage):
    return state_load()['stages'].get(stage, {}).get('status') == 'done'

def stage_log(stage, ok, detail=''):
    from datetime import datetime, timezone
    st = state_load()
    st['stages'][stage] = {'status': 'done' if ok else 'failed',
                           'at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
                           'detail': str(detail)[:400]}
    st['updated'] = datetime.now(timezone.utc).isoformat(timespec='seconds')
    (DATA/'pipeline_state.json').write_text(json.dumps(st, ensure_ascii=False, indent=2), encoding='utf-8')
