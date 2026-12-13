# preflight_universal.py — отсев E1–E5, все словари из профиля
import sys as _sys; from pathlib import Path as _P; _sys.path.insert(0, str(_P(__file__).resolve().parent)); import paths as _paths
# python preflight_universal.py queries.tsv profile.json
import json, sys, re
from collections import OrderedDict

def load_tsv(p):
    d = OrderedDict()
    for line in open(p, encoding="utf-8"):
        if "\t" not in line: continue
        q, f = line.rsplit("\t", 1)
        q = q.strip().lower(); f = int(re.sub(r"\D", "", f))
        d[q] = max(d.get(q, 0), f)
    return d

def markers(prof):
    s = prof["subject"]
    ind = s["industry_markers"] or [w.lower()[:6] for a in s["does"] for w in a.split() if len(w) > 4]
    off = s["off_topic_markers"]
    if not off:
        off = prof["b2c_markers_default"] if prof["audience"] == "B2B" else prof["b2b_markers_default"]
    return ind, off

def run(d, prof):
    total = sum(d.values()); ind, off = markers(prof)
    prod = prof["product_markers"]; pol = prof["policy"]
    acc, parked, check = {}, {}, {}
    for q, f in d.items():
        why = None
        if any(m in q for m in prod): why = "E5a товарный интент"
        elif any(m in q for m in off): why = "E1 вне аудитории"
        elif not any(m in q for m in ind):
            why = "E3 BROAD >25% без маркера темы" if f/total > 0.25 else "E4 общее слово/роль без маркера темы"
        if why: parked[q] = {"freq": f, "reason": why}; continue
        head = q.split()[0]
        if len(q.split()) == 1 and head not in ("ремонт","монтаж","наладка","настройка","пнр","сборка","испытания","измерение","проверка","обслуживание"):
            check[q] = {"freq": f, "reason": "E5b intent_check",
                        "threshold": pol["product_intent_threshold"], "measure": pol["product_intent_measure"]}
        acc[q] = f
    return acc, parked, check

if __name__ == "__main__":
    d = load_tsv(sys.argv[1]); prof = json.load(open(sys.argv[2], encoding="utf-8"))
    acc, parked, check = run(d, prof)
    for n, o in [("queries_accepted.json",acc),("queries_parked.json",parked),("queries_intent_check.json",check)]:
        json.dump(o, open(n,"w",encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"уникальных {len(d)} | принято {len(acc)} ({sum(acc.values()):,}) | отсеяно {len(parked)} | на пробу {len(check)}")
