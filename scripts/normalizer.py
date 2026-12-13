# normalizer.py — нормализация снапшотов collector A2b v4/v4.1, совместимая версия
import sys as _sys; from pathlib import Path as _P; _sys.path.insert(0, str(_P(__file__).resolve().parent)); import paths as _paths
# python normalizer.py avito_export_YYYY-MM-DD[_query].json [own_ids.txt]
import json, sys, re, statistics
from pathlib import Path

OWN_DEFAULT = {"8375161303"}
IND = ["промышлен","производ","цех","завод","кип","автомат","частот","пч","рза","этл","щит","станк","трансформ","электродвиг","компрессор","насос","вентиляц","кран","тельфер","генератор","авр","дгу","муфт","освещ","электромонтаж","пусконалад","пнр"]
B2C = ["квартир","бытов","домашн","частн дом","дача","розетк","люстр","смесител","унитаз","сантехник","мастер на час"]

def digits(s):
    m = re.findall(r"\d[\d\s]*", str(s or ""))
    if not m: return None
    return int(re.sub(r"\D", "", m[0])) or None

def price_min(s):
    if s is None: return None
    if isinstance(s, (int, float)): return int(s)
    return digits(s)

def norm_card(c):
    cid = str(c.get("id", ""))
    title = c.get("title", "") or ""
    desc = c.get("description", "") or ""
    raw = c.get("raw", "") or ""
    text = (title + " " + desc + " " + raw).lower()
    price = c.get("price")
    if c.get("price_negotiable"): price = None
    if price is None: price = price_min(c.get("priceText"))
    pl = []
    for x in c.get("price_list", []) or []:
        pl.append({"name": x.get("name", ""), "price_text": x.get("price", ""), "price_min": price_min(x.get("price"))})
    reviews = digits(c.get("reviews"))
    rating = None
    try: rating = float(str(c.get("rating", "")).replace(",", "."))
    except Exception: pass
    ind_score = sum(1 for m in IND if m in text)
    b2c_score = sum(1 for m in B2C if m in text)
    segment = "industrial" if ind_score > b2c_score else ("consumer" if b2c_score > ind_score else "mixed")
    loc = c.get("location", {}) or {}
    seller = c.get("seller", {}) or {}
    return {
        "id": cid, "title": title, "description": desc, "url": c.get("url", ""),
        "price": price, "price_text": c.get("priceText", ""), "price_unit": c.get("price_unit", ""),
        "price_negotiable": bool(c.get("price_negotiable")),
        "price_list": pl, "price_list_more": c.get("price_list_more", 0),
        "hidden_services": c.get("hidden_services", []),
        "location_full": loc.get("full", ""), "area": loc.get("area", ""),
        "travel_time": loc.get("travel_time", ""), "scope": loc.get("scope", ""),
        "promo": bool(c.get("promo")), "rating": rating, "reviews": reviews,
        "seller_name": seller.get("name", ""), "seller_type": seller.get("type", ""),
        "seller_badges": seller.get("badges", []), "seller_url": seller.get("url", ""),
        "photos_visible": c.get("photos_visible", 0), "photos_more": c.get("photos_more", ""),
        "segment": segment, "ind_score": ind_score, "b2c_score": b2c_score,
        "query": c.get("query", ""), "page_url": c.get("page_url", ""),
        "collected_at": c.get("collected_at", "")
    }

def main():
    path = Path(sys.argv[1])
    data = json.loads(path.read_text(encoding="utf-8"))
    meta = data.get("meta", {}) if isinstance(data, dict) else {}
    cards = data.get("cards", data if isinstance(data, list) else [])
    own = set(OWN_DEFAULT)
    if len(sys.argv) > 2:
        own |= {x.strip() for x in Path(sys.argv[2]).read_text(encoding="utf-8").splitlines() if x.strip()}
    seen, norm, excluded = set(), [], []
    for c in cards:
        cid = str(c.get("id", ""))
        if cid in own:
            excluded.append({"id": cid, "reason": "own_ad"}); continue
        if cid in seen:
            excluded.append({"id": cid, "reason": "duplicate"}); continue
        seen.add(cid); norm.append(norm_card(c))
    prices = [x["price"] for x in norm if x["price"] is not None]
    pl_prices = [p["price_min"] for x in norm for p in x["price_list"] if p["price_min"] is not None]
    report = {
        "input": str(path), "meta": meta,
        "cards_in": len(cards), "normalized": len(norm), "excluded": excluded,
        "segments": {s: sum(1 for x in norm if x["segment"] == s) for s in ("industrial","consumer","mixed")},
        "price_field": {"n": len(prices), "min": min(prices) if prices else None,
                        "median": int(statistics.median(prices)) if prices else None,
                        "max": max(prices) if prices else None},
        "price_list": {"n": len(pl_prices), "min": min(pl_prices) if pl_prices else None,
                       "median": int(statistics.median(pl_prices)) if pl_prices else None,
                       "max": max(pl_prices) if pl_prices else None},
        "promo_share": round(sum(x["promo"] for x in norm) / max(len(norm), 1), 3),
        "reviews_top": sorted([{"id": x["id"], "seller": x["seller_name"], "reviews": x["reviews"]}
                               for x in norm if x["reviews"]], key=lambda z: -z["reviews"])[:10]
    }
    out = path.with_name(path.stem + "_normalized.json")
    out.write_text(json.dumps({"report": report, "cards": norm}, ensure_ascii=False, indent=1), encoding="utf-8")
    rep = path.with_name(path.stem + "_report.json")
    rep.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
