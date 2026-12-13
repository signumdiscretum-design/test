# avito_ad_gen_v3.py — генератор объявлений Avito Услуги, структура S2, проектный режим
import sys as _sys; from pathlib import Path as _P; _sys.path.insert(0, str(_P(__file__).resolve().parent)); import paths as _paths
# python avito_ad_gen_v3.py input_A2.json [--dry-run | --validate result.json]
# Env: LLM_API_KEY, LLM_BASE_URL, LLM_MODEL
import json, re, os, argparse, difflib, datetime
from pathlib import Path
from platform_checks import platform_checks

CFG = {
    "TITLE_MAX": 50, "TEXT_PLATFORM_MAX": 7500, "TEXT_TARGET": 1700, "B1_MAX": 130,
    "BOLD_MAX": 0.30, "BOLD_WARN": 0.25, "CAPACITY": 10,
    "TIER_VF": 0.20, "TIER_MF": 0.50, "SIM_MAX": 0.80, "MAX_RETRY": 3,
    "ALLOWED_TAGS": {"p", "br", "strong", "em", "ul", "ol", "li"},
    "BLOCK_HEADS": ["Специализация:", "Факты:", "Этапы:", "Материалы:", "Условия:", "Важно:"],
    "TRIGGERS": ["недорого", "кликай", "заходи", "внимание", "скидка", "акция", "подарок", "презент", "бонус", "сувенир", "дешево"],
    "CLICHES": ["индивидуальный подход", "высокое качество", "лучшие мастера", "самые низкие цены", "гарантия качества", "опытные специалисты"]
}
CONTACT = re.compile(r"(\+?\d[\d\-\s()]{9,}\d)|([\w.+-]+@[\w-]+\.[a-z]{2,})|(https?://|www\.|t\.me|wa\.me)|(whatsapp|telegram|ватсап|телеграм)", re.I)
EMOJI = re.compile(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F]")

SYSTEM = """Ты — копирайтер B2B-объявлений Авито Услуги. Стиль объективный, технический, без оценок.
Только факты из входа; отсутствующие факты не выдумывать, ставить [___] или спрашивать.
Структура S2: Б1 без заголовка (услуга→гео→цена входной услуги→срок→гарантия, ≤130 симв) ·
Специализация: ul 5–7 пунктов, один запрос на пункт, запрос открывает пункт ·
Факты: ul (роль+опыт+объекты+допуск; приборы, поверенный первым; границы гарантии БЕЗ срока) ·
Этапы: ol 3–4 коротких шага, специалист один по частоте ·
Материалы: ul опционально · Условия: ul (оплата, подготовка, допуск, сроки, ЭДО/документы) ·
Выезд: абзац · CTA: абзац без обещания времени ответа · Важно: ul (фильтр, запрет б/у).

ЖЁСТКО:
— заголовки блоков ОБЫЧНЫМ шрифтом; strong ТОЛЬКО на внедрённой ключевой фразе в границах запроса и на числе отдельно от слова;
— доля strong ≤30%; эмодзи 0; теги только p,br,strong,em,ul,ol,li;
— front-loading: каждый пункт/абзац начинается с ключа или цифры;
— в тексте РОВНО ОДНА цена (входная услуга в Б1); цены работ только в price_list;
— гарантия сроком один раз в Б1; в Фактах только границы;
— каждый факт один раз; конкретика/бренды обязательны, если применимо;
— никаких списков ключей, контактов, ссылок, штампов, CAPS.
Учитывай force_pricelist: эти фразы не обязательны в тексте, уходят в прайс.

ВЫХОД — строго JSON:
{"title","title_alt_ab","text_html","entry_service":{"name","unit"},
 "price_field":{"name","unit"},"price_list":[{"name","unit","query"}],
 "placement":{"text":[],"variant_of":{},"pricelist":[],"excluded_role":[]},"fields_to_fill":[]}
Все цены работ null — их ставит пользователь."""

def norm(s): return re.sub(r"\s+", " ", str(s).lower().replace("ё", "е")).strip()
def plain(h): return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h)).strip()
def exact(q, t): return re.search(r"(?<!\w)" + re.escape(norm(q)) + r"(?!\w)", norm(t)) is not None

def tiers(qs):
    it = sorted(qs.items(), key=lambda kv: -kv[1]); n = len(it)
    k1 = round(n * CFG["TIER_VF"]); k2 = round(n * CFG["TIER_MF"])
    return {"VF": dict(it[:k1]), "MF": dict(it[k1:k2]), "LF": dict(it[k2:])}

def build_user(inp):
    t = tiers(inp["queries"])
    return json.dumps({
        "cluster": inp["cluster_id"], "facts": inp["facts"],
        "entry_service": inp["entry_service"], "brands": inp.get("brands", []),
        "force_pricelist": inp.get("force_pricelist", []),
        "queries_VF": t["VF"], "queries_MF": t["MF"], "queries_LF": t["LF"],
        "pricelist_names_seed": inp.get("pricelist_seed", []),
        "policy": inp.get("policy", {})
    }, ensure_ascii=False, indent=1)

def llm(msgs):
    import requests
    r = requests.post(
        os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/") + "/chat/completions",
        headers={"Authorization": "Bearer " + os.environ["LLM_API_KEY"]},
        json={"model": os.environ.get("LLM_MODEL", "gpt-4o"), "messages": msgs, "temperature": 0.3},
        timeout=180)
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]

def qa(inp, res, archive):
    C = []; add = lambda c, ok, sev="internal", m="": C.append({"code": c, "ok": bool(ok), "severity": sev, "msg": m})
    title = res.get("title", ""); html = res.get("text_html", ""); txt = plain(html)
    bold = sum(len(re.sub(r"<[^>]+>", "", x)) for x in re.findall(r"<strong>(.*?)</strong>", html, re.S))
    share = bold / max(len(txt), 1)
    top1 = max(inp["queries"], key=inp["queries"].get)
    forced = set(inp.get("force_pricelist", []))
    vf = {q: f for q, f in tiers(inp["queries"])["VF"].items() if q not in forced}
    pol = inp.get("policy", {})
    target = pol.get("text_length_target", CFG["TEXT_TARGET"])
    hard = pol.get("text_length_hard_max", CFG["TEXT_PLATFORM_MAX"])
    bmax = pol.get("bold_share_max", CFG["BOLD_MAX"])

    C += platform_checks(title, html, inp)
    add("TAGS", set(t.lower() for t in re.findall(r"</?([a-zA-Z0-9]+)", html)) <= CFG["ALLOWED_TAGS"], "blocking")
    add("NO_CONTACTS", not CONTACT.search(txt), "blocking")
    add("EMOJI", not EMOJI.search(html), "blocking")
    add("PLATFORM_LEN", len(txt) <= hard, "blocking", str(len(txt)))
    add("NO_KEYLIST", not any(len([p for p in s.split(",") if p.strip()]) >= 6 for s in re.split(r"[.\n]", txt)), "blocking")
    add("NO_CLICHES", not any(c in norm(txt) for c in CFG["CLICHES"]), "blocking")
    add("TITLE_LEN", len(title) <= CFG["TITLE_MAX"], "blocking", str(len(title)))
    add("TITLE_TOP1_EXACT", exact(top1, title), "internal", top1)
    add("TITLE_NO_GEO", norm(inp.get("facts", {}).get("geo", "Казань")) not in norm(title), "internal")
    add("TITLE_TRIGGERS", not any(w in norm(title) for w in CFG["TRIGGERS"]), "soft")
    add("VF_IN_TEXT", all(exact(q, txt) for q in vf), "internal", ",".join(vf))
    add("BOLD_SHARE", share <= bmax, "internal", f"{share:.1%}")
    add("BOLD_NOT_ON_HEADS", not any(f"<strong>{h}</strong>" in html for h in CFG["BLOCK_HEADS"]), "internal")
    add("ONE_PRICE", txt.count("₽") + len(re.findall(r"\d\s*руб", txt)) == 1, "internal")
    add("B1_LEN", len(plain(html.split("</p>")[0])) <= CFG["B1_MAX"], "internal")
    brands = inp.get("brands", [])
    add("BRANDS", all(b.lower() in txt.lower() for b in brands), "internal")
    add("STRUCT_UL_OL", "<ul>" in html and "<ol>" in html, "internal")
    add("CTA_ONCE", len(re.findall(r"напишите|позвоните|пришлите", norm(txt))) == 1, "internal")
    add("TARGET_LEN", len(txt) <= target, "warn", str(len(txt)))
    dup = max((difflib.SequenceMatcher(None, norm(txt), norm(a.get("text", ""))).ratio()
               for a in archive if a.get("cluster") != inp["cluster_id"]), default=0.0)
    add("ANTI_DUP", dup <= CFG["SIM_MAX"], "internal", f"{dup:.2f}")
    return {"passed": all(c["ok"] for c in C if c["severity"] != "warn"), "checks": C,
            "metrics": {"chars": len(txt), "bold_share": round(share, 3), "title_chars": len(title)}}

def report(inp, res):
    ph = res.get("placement", {}); qs = inp["queries"]
    lines = ["ВНЕДРЕНО В ТЕКСТ ДОСЛОВНО:"] + [f"  {k:<38}{qs.get(k,0)}" for k in ph.get("text", [])]
    lines += ["", "ЗАЧТЕНЫ КАК РАЗНОВИДНОСТИ:"] + [f"  {k} → {v}" for k, v in ph.get("variant_of", {}).items()]
    lines += ["", "УШЛИ В ПРАЙС-ЛИСТ:"] + [f"  {k:<38}{qs.get(k,0)}" for k in ph.get("pricelist", [])]
    lines += ["", "НЕ ИСПОЛЬЗОВАНЫ (профессии):"] + [f"  {k:<38}{qs.get(k,0)}" for k in ph.get("excluded_role", [])]
    return "\n".join(lines)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input"); ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--validate"); ap.add_argument("--archive", default="texts_archive.json")
    a = ap.parse_args()
    inp = json.loads(Path(a.input).read_text(encoding="utf-8"))
    ap_ = Path(a.archive); archive = json.loads(ap_.read_text(encoding="utf-8")) if ap_.exists() else []
    user = build_user(inp)
    if a.dry_run:
        Path(f"prompt_{inp['cluster_id']}.md").write_text(SYSTEM + "\n\n--- ВХОД ---\n" + user, encoding="utf-8")
        print(f"prompt_{inp['cluster_id']}.md"); return
    if a.validate:
        res = json.loads(Path(a.validate).read_text(encoding="utf-8")); q = qa(inp, res, archive)
    else:
        msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]
        for _ in range(CFG["MAX_RETRY"]):
            raw = llm(msgs); res = json.loads(re.search(r"\{.*\}", raw, re.S).group(0)); q = qa(inp, res, archive)
            if q["passed"]: break
            msgs += [{"role": "assistant", "content": raw},
                     {"role": "user", "content": "QA FAIL, исправь только это:\n" + json.dumps([c for c in q["checks"] if not c["ok"]], ensure_ascii=False)}]
    Path(f"result_{inp['cluster_id']}.json").write_text(json.dumps({"result": res, "qa": q}, ensure_ascii=False, indent=2), encoding="utf-8")
    Path(f"{inp['cluster_id']}_final.html").write_text(res["text_html"], encoding="utf-8")
    Path(f"{inp['cluster_id']}_phrases.txt").write_text(report(inp, res), encoding="utf-8")
    if q["passed"]:
        archive.append({"cluster": inp["cluster_id"], "title": res.get("title", ""), "text": plain(res.get("text_html", "")),
                        "chars": q["metrics"]["chars"], "date": datetime.date.today().isoformat()})
        ap_.write_text(json.dumps(archive, ensure_ascii=False, indent=1), encoding="utf-8")
    print(inp["cluster_id"], "QA:", "PASS" if q["passed"] else "FAIL", q["metrics"])

if __name__ == "__main__":
    main()
