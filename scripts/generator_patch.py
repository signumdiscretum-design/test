# generator_patch.py — три правки avito_ad_gen_v3.py, вставить в функцию qa()
import sys as _sys; from pathlib import Path as _P; _sys.path.insert(0, str(_P(__file__).resolve().parent)); import paths as _paths
# 1) конкретика вместо брендов
spec = inp.get("specifics", {"applicable": True})
pool = spec.get("brands", []) + spec.get("models", []) + spec.get("materials", []) + spec.get("equipment", [])
if spec.get("applicable", True):
    add("SPECIFICS", bool(pool) and all(s.lower() in txt.lower() for s in pool), "internal")
else:
    add("SPECIFICS", True, "internal", "не применимо к теме")

# 2) длина и лимиты из профиля, не из констант
pol = inp.get("policy", {})
add("TARGET_LEN", len(txt) <= pol.get("text_length_target", 1700), "warn", str(len(txt)))
add("PLATFORM_LEN", len(txt) <= pol.get("text_length_hard_max", 7500), "blocking", str(len(txt)))
add("BOLD_SHARE", share <= pol.get("bold_share_max", 0.30), "internal", f"{share:.1%}")

# 3) дефицит фраз — не генерировать
if len(inp["queries"]) < pol.get("min_phrases_per_ad", 7):
    raise SystemExit(f"awaiting_phrases: {len(inp['queries'])} из {pol.get('min_phrases_per_ad',7)} — доберите фразы")
