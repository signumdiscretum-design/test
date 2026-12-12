# Runbook оператора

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
