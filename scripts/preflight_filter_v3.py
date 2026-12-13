# preflight_filter_v3.py — проектный отсев E1–E5 из project_passport.json + контроль кластеров
import sys as _sys; from pathlib import Path as _P; _sys.path.insert(0, str(_P(__file__).resolve().parent)); import paths as _paths
# python preflight_filter_v3.py queries.tsv project_passport.json
import json, sys, re
from collections import OrderedDict

def load_tsv(path):
    d = OrderedDict()
    for line in open(path, encoding="utf-8"):
        if "\t" not in line: continue
        q, f = line.rsplit("\t", 1)
        q = q.strip().lower(); f = int(re.sub(r"\D", "", f))
        d[q] = max(d.get(q, 0), f)
    return d

def run(d, prof):
    total = sum(d.values())
    subj = prof["subject"]; pol = prof["policy"]
    off = subj["off_topic_markers"]; ind = subj["industry_markers"]
    prod = prof["product_markers"]; audience = prof["audience"]
    acc, parked, check = {}, {}, {}
    for q, f in d.items():
        reason = None
        if any(m in q for m in prod):
            reason = "E5a товарный интент (явный маркер)"
        elif audience == "B2B" and any(m in q for m in off):
            reason = "E1 вне аудитории (частный сектор)"
        elif not any(m in q for m in ind):
            reason = "E3 BROAD: >25% объёма без отраслевого маркера" if f / total > 0.25 else "E4 роль/общее слово без отраслевого маркера"
        if reason:
            parked[q] = {"freq": f, "reason": reason}; continue
        head = q.split()[0]
        if len(q.split()) == 1 and head not in ("ремонт","монтаж","наладка","настройка","пнр","сборка","испытания","измерение","проверка","обслуживание"):
            check[q] = {"freq": f, "reason": "E5b intent_check",
                        "threshold": pol["product_intent_threshold"],
                        "measure": pol["product_intent_measure"]}
        acc[q] = f
    return acc, parked, check

def verify_clusters(passport, acc):
    cl = passport["clusters"]; ctrl = cl["control"]
    seen, s = {}, 0
    for k, v in cl.items():
        if k == "control": continue
        for q, f in v["queries"].items():
            if q in seen: print("ПЕРЕСЕЧЕНИЕ:", q, seen[q], k)
            seen[q] = k; s += f
    print(f"кластеров {len(cl)-1} (ожидалось {ctrl['ads']}), фраз {len(seen)} ({ctrl['phrases']}), сумма {s} ({ctrl['freq_sum']})")
    missing = [q for q in acc if q not in seen]
    if missing: print("не разложены:", missing)

if __name__ == "__main__":
    d = load_tsv(sys.argv[1])
    P = json.load(open(sys.argv[2], encoding="utf-8"))
    acc, parked, check = run(d, P["profile"])
    for name, obj in [("queries_accepted.json", acc), ("queries_parked.json", parked), ("queries_intent_check.json", check)]:
        json.dump(obj, open(name, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"уникальных {len(d)} | принято {len(acc)} ({sum(acc.values()):,}) | отсеяно {len(parked)} | на пробу {len(check)}")
    verify_clusters(P, acc)
