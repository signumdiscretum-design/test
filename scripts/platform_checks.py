# platform_checks.py — проверки правил Авито из title rules.json / description rules.json
import sys as _sys; from pathlib import Path as _P; _sys.path.insert(0, str(_P(__file__).resolve().parent)); import paths as _paths
# severity: blocking = отклонение модерацией, soft = понижение/автоудаление/обрезка, warn = ручная сверка
import re

SOCIALS = r"(инстаграм|instagram|вконтакте|ютуб|youtube|тикток|tiktok|одноклассники|фейсбук|facebook|твиттер)"
OFFSITE = r"(найти нас|ищите нас|наш сайт|на нашем сайте|в нашей группе|на нашем канале|qr[- ]?код|сканируйте)"
AVITO = r"(выбор авито|проверено авито|авито рекомендует|рекомендовано авито|одобрено авито|оценк\w* авито)"
UNPROVEN = r"(100 ?% (результат|гарантия)|№ ?1|лучши[йе] в|единственны[йе] в|гарантия результата|без отказов)"
VAGUE = r"(цена снижена|летние цены|первым \d+ (покупател|клиент)|скидки всем)"
PRIVATE = r"(я частный мастер|оказываю услуги сам|выполню для вас|приеду (на заказ )?лично|я профессиональный мастер|работаю сам)"
SPECIAL = r"[★☆✓✔✖✗→←↑↓◆◇▪▫※♦♥]"
EMOJI = re.compile(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F]")

def _plain(h): return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h)).strip()
def _caps(t):
    L = re.findall(r"[A-Za-zА-Яа-яЁё]", t)
    return len(L) >= 12 and sum(c.isupper() for c in L) / len(L) > 0.85

def platform_checks(title, html, inp):
    t = _plain(html); C = []
    add = lambda c, ok, sev="blocking", m="": C.append({"code": c, "ok": bool(ok), "severity": sev, "msg": m})
    both = title + " " + t
    add("TITLE_NO_PRICE", not re.search(r"\d\s*(₽|руб)|\bцена\b|\bот\s*\d", title.lower()))
    add("TITLE_NO_EMOJI", not EMOJI.search(title))
    add("TITLE_NO_HASHTAG", "#" not in title)
    add("TITLE_NOT_KEYLIST", len([s for s in title.split(",") if s.strip()]) < 3, "blocking")
    add("DESC_NO_HASHTAG", not re.search(r"#\w", t))
    add("NO_CAPS", not _caps(title) and not _caps(t))
    add("NO_SPECIAL", not re.search(SPECIAL, both), "soft")
    add("NO_MULTI_EXCL", both.count("!") <= 1, "soft")
    add("NO_SPACED_LETTERS", not re.search(r"(?:\b[а-яё]\s+){3,}[а-яё]\b", both.lower()), "soft")
    add("NO_REPEATED_CHARS", not re.search(r"([а-яё])\1{2,}", both.lower()), "soft")
    add("NO_REPEATED_WORDS", not re.search(r"\b([а-яё]{3,})\s+\1\b", both.lower()), "soft")
    add("NO_EXTRA_SPACES", not re.search(r"  +", both), "soft")
    add("NO_SOCIALS", not re.search(SOCIALS, both.lower()))
    add("NO_OFFSITE", not re.search(OFFSITE, both.lower()))
    add("NO_AVITO_MENTION", not re.search(AVITO, both.lower()))
    add("NO_UNPROVEN", not re.search(UNPROVEN, both.lower()))
    add("NO_VAGUE_PROMO", not re.search(VAGUE, both.lower()))
    facts = inp.get("facts", {})
    et = inp.get("executor_type") or facts.get("executor_type") or "Компания"
    if et != "Частный":
        add("EXECUTOR_TYPE", not re.search(PRIVATE, t.lower()))
    add("MIN_LEN", len(t) >= 1)
    unit = inp.get("entry_service", {}).get("unit", "")
    hidden = re.search(r"за\s*(м²|м2|час|точку|км)|минимальный заказ", t.lower()) and "услуг" in unit
    add("NO_HIDDEN_PRICE_TERMS", not hidden, "blocking")
    lat = len(re.findall(r"[A-Za-z]", t)); cyr = len(re.findall(r"[А-Яа-яЁё]", t))
    add("LATIN_SHARE", lat <= 0.3 * max(lat + cyr, 1), "warn", f"{lat}/{lat+cyr}")
    add("MANUAL_REVIEW", True, "warn",
        "вручную: нецензурная лексика, угрозы, несвязанные услуги, посторонняя реклама, противоречия с фото")
    return C
