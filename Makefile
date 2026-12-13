PY ?= python3
S := $(PY) scripts/os_cli.py
.PHONY: status all gate compose qa artifact bundle serve console check clean

status: ## состояние конвейера и шлюза
	@$(S) status
all: ## полный прогон конвейера
	@$(S) run all
gate:
	@$(S) run gate
compose:
	@$(S) run compose
qa:
	@$(S) run qa
artifact:
	@$(S) run artifact
bundle:
	@$(S) run bundle
serve: ## веб-консоль Project OS (http://localhost:8000)
	@$(S) serve
console: ## пересобрать статический OS_CONSOLE.html
	@$(S) console
check: ## синтаксис/импорты всех скриптов
	@$(S) check
clean: ## удалить кэш
	rm -rf scripts/__pycache__ console/__pycache__
