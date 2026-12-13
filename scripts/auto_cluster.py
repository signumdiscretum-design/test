# auto_cluster.py — словарь тем выводится из фраз; ручного topic_dict нет
import sys as _sys; from pathlib import Path as _P; _sys.path.insert(0, str(_P(__file__).resolve().parent)); import paths as _paths
# python auto_cluster.py queries_accepted.json profile.json
import json, sys, re
from collections import defaultdict

ACTIONS = ["ремонт","монтаж","наладка","настройка","подключение","установка","замена","сборка",
 "испытание","испытания","измерение","измерения","проверка","замер","программирование","обслуживание",
 "модернизация","пусконаладка","пнр","демонтаж","ревизия","поверка","расчёт","расчет","проектирование","услуги"]
ROLES = ["инженер","слесарь","мастер","техник","монтажник","электромонтер","электромонтёр","наладчик",
 "специалист","механик","оператор","электрик","сварщик"]
STOP = {"и","для","на","в","с","по","от","до","за","из","не"}

def canon(q, syn):
    for group in syn:
        if any(s in q for s in group): return group[0]
    return q

def object_key(q):
    t = q.split()
    while t and (t[0] in ACTIONS or t[0] in ROLES): t = t[1:]
    t = [w for w in t if w not in STOP]
    if not t: return q.split()[0]
    main = max(t, key=len)
    return main[:6]

def phrase_type(q):
    h = q.split()[0]
    if h in ROLES: return "C"
    if h in ACTIONS: return "A"
    return "B"

if __name__ == "__main__":
    acc = json.load(open(sys.argv[1], encoding="utf-8"))
    prof = json.load(open(sys.argv[2], encoding="utf-8")); pol = prof["policy"]
    syn = prof["subject"]["synonyms"]
    groups = defaultdict(dict); types = {}
    for q, f in acc.items():
        c = canon(q, syn); k = object_key(c)
        groups[k][q] = f; types[q] = phrase_type(q)
    clusters = {}; report = []; i = 0
    for k, qs in sorted(groups.items(), key=lambda kv: -sum(kv[1].values())):
        i += 1; cid = f"C{i}"
        clusters[cid] = {"topic_key": k, "freq": sum(qs.values()), "n": len(qs), "queries": qs,
                         "anchor": max(qs, key=qs.get)}
        if len(qs) < pol["min_phrases_per_ad"]:
            clusters[cid]["status"] = pol["deficit_status"]
            report.append(f"{cid} «{k}»: {len(qs)} из {pol['min_phrases_per_ad']} — {pol['on_deficit']}, нужно добрать {pol['min_phrases_per_ad']-len(qs)}")
        else:
            clusters[cid]["status"] = "ready_for_card"
    allq = [q for c in clusters.values() for q in c["queries"]]
    ctrl = {"ads": len(clusters), "phrases": len(allq), "unique": len(set(allq)),
            "freq_sum": sum(acc.values()), "losses": [q for q in acc if q not in allq]}
    json.dump({"control": ctrl, "clusters": clusters, "types": types},
              open("clusters_auto.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
    print(ctrl); print("\n".join(report) or "дефицитов нет")
    print("ТРЕБУЕТ ПОДТВЕРЖДЕНИЯ: названия тем, спорные фразы, синонимы — машина предлагает, вы утверждаете")
