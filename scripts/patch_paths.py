#!/usr/bin/env python3
# patch_paths.py — разовый патчер: перевод всех скриптов на единую карту путей scripts/paths.py
import re, sys
from pathlib import Path

S = Path(__file__).resolve().parent
TARGETS = [f for f in S.glob('*.py') if f.name not in ('paths.py', 'patch_paths.py')]

LOAD_RE = re.compile(r"def load\(p,d=None\):\n\s*p=Path\(p\); return json\.loads\(p\.read_text\(encoding='utf-8'\)\) if p\.exists\(\) else d")
LOAD_RE2 = re.compile(r"def load\(p, ?d=None\):\n\s*p=Path\(p\); ?return json\.loads\(p\.read_text\(encoding='utf-8'\)\) if p\.exists\(\) else d")
SAVE_RE = re.compile(r"def save\(p,o\): Path\(p\)\.write_text\(json\.dumps\(o,ensure_ascii=False,indent=2\),encoding='utf-8'\)")
NEW_LOAD = "def load(p,d=None):\n    p=_paths.resolve(p); return json.loads(p.read_text(encoding='utf-8')) if p.exists() else d"
NEW_SAVE = "def save(p,o):\n    p=_paths.resolve(p); p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(o,ensure_ascii=False,indent=2),encoding='utf-8')"

STAT_CALL = re.compile(r"(?<!def )(?<!_paths\.)(?<![\w.])Path\((f?'[^']*?')\)")
OPEN_CALL = re.compile(r"(?<!_)open\((f?'[^']*?')")
ARG_DEF = re.compile(r"add_argument\('--(profile|passport|normalized|out|input|archive|validate|out-dir)'[^)]*\)")

for f in TARGETS:
    src = orig = f.read_text(encoding='utf-8')
    # 1. load/save helpers
    src = LOAD_RE.sub(NEW_LOAD, src); src = LOAD_RE2.sub(NEW_LOAD, src)
    src = SAVE_RE.sub(NEW_SAVE, src)
    # 2. Path('literal') / open('literal') -> resolve
    src = STAT_CALL.sub(lambda m: "_paths.resolve(%s)" % m.group(1), src)
    src = OPEN_CALL.sub(lambda m: "open(_paths.resolve(%s)" % m.group(1), src)
    # glob('.') -> glob(data/cards)
    src = src.replace("Path('.').glob('result_*.json')", "_paths.CARDS.glob('result_*.json')")
    # 3. argparse defaults через resolve (значения аргументов CLI резолвятся в main вручную ниже)
    f.write_text(src, encoding='utf-8')
    print('patched', f.name, 'changed' if src != orig else '(no change)')
