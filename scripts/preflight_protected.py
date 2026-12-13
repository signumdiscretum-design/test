# preflight_protected.py — A+B: паспортные фразы защищены, словари расширены из profile.json
import sys as _sys; from pathlib import Path as _P; _sys.path.insert(0, str(_P(__file__).resolve().parent)); import paths as _paths
# python preflight_protected.py queries.tsv project_passport.json profile.json [--out-dir DIR]
import json, sys, re, argparse
from collections import OrderedDict
from pathlib import Path

def norm(s):
    return re.sub(r'\s+', ' ', str(s).lower().replace('ё', 'е')).strip()

def load_tsv(path):
    d = OrderedDict()
    for line in Path(path).read_text(encoding='utf-8').splitlines():
        if not line.strip() or line.lstrip().startswith('#') or '\t' not in line:
            continue
        q, f = line.rsplit('\t', 1)
        digits = re.sub(r'\D', '', f)
        if not digits:
            continue
        q = norm(q)
        if not q:
            continue
        d[q] = max(d.get(q, 0), int(digits))
    return d

def passport_phrases(passport):
    out = {}
    for k, v in passport.get('clusters', {}).items():
        if k == 'control':
            continue
        for q, f in v.get('queries', {}).items():
            out[norm(q)] = {'cluster': k, 'freq': f}
    return out

def contains_marker(q, markers):
    qn = norm(q)
    for m in markers:
        mn = norm(m)
        if not mn:
            continue
        if mn.endswith(' '):
            if mn in qn or qn.endswith(mn.strip()):
                return True
        elif mn in qn:
            return True
    return False

def run(d, passport, profile):
    protected = passport_phrases(passport)
    subj = profile['subject']
    pol = profile['policy']
    ind = subj.get('industry_markers', [])
    off = subj.get('off_topic_markers', [])
    b2c = profile.get('b2c_markers_default', [])
    prod = profile.get('product_markers', [])
    audience = profile.get('audience')
    total = sum(d.values()) or 1
    excluded_professions = set(norm(x) for x in profile.get('filter', {}).get('excluded_professions', []) + profile.get('policy', {}).get('excluded_professions', []))
    acc, parked, check, protected_hits = {}, {}, {}, {}
    for q, f in d.items():
        if q in excluded_professions:
            parked[q] = {'freq': f, 'reason': 'E4 профессия исключена по решению пользователя'}
            continue
        if q in protected:
            acc[q] = f
            protected_hits[q] = protected[q]
            # still flag E5b for review, but do not park protected phrase
            if len(q.split()) == 1:
                check[q] = {'freq': f, 'reason': 'E5b intent_check protected', 'threshold': pol.get('product_intent_threshold', 0.5), 'measure': pol.get('product_intent_measure', '')}
            continue
        reason = None
        if contains_marker(q, prod):
            reason = 'E5a товарный интент'
        elif audience == 'B2B' and (contains_marker(q, off) or contains_marker(q, b2c)):
            reason = 'E1 вне аудитории'
        elif not contains_marker(q, ind):
            reason = 'E3 BROAD >25% без маркера' if f / total > 0.25 else 'E4 без отраслевого маркера'
        if reason:
            parked[q] = {'freq': f, 'reason': reason}
            continue
        acc[q] = f
        if len(q.split()) == 1:
            check[q] = {'freq': f, 'reason': 'E5b intent_check', 'threshold': pol.get('product_intent_threshold', 0.5), 'measure': pol.get('product_intent_measure', '')}
    return acc, parked, check, protected_hits

def verify(passport, acc, parked, protected_hits, input_queries=None):
    seen = {}
    for k, v in passport.get('clusters', {}).items():
        if k == 'control':
            continue
        for q in v.get('queries', {}):
            seen[norm(q)] = k
    input_set = set(input_queries or [])
    protected_in_input = [q for q in seen if q in input_set]
    missing_protected = [q for q in protected_in_input if q not in acc]
    parked_protected = [q for q in seen if q in parked]
    missing_from_input = [q for q in seen if q not in input_set] if input_queries is not None else []
    accepted_not_clustered = [q for q in acc if q not in seen]
    return {
        'passport_phrases': len(seen),
        'protected_in_input': len(protected_in_input),
        'protected_hits': len(protected_hits),
        'missing_protected': missing_protected,
        'parked_protected': parked_protected,
        'missing_from_input': missing_from_input,
        'accepted_not_clustered': accepted_not_clustered,
        'ok': not missing_protected and not parked_protected,
        'note': 'missing_from_input — паспортные фразы, отсутствующие в текущем TSV; они не считаются потерянным фильтром и не блокируют пакет.',
    }

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('queries', nargs='?', default='queries.tsv')
    ap.add_argument('passport', nargs='?', default='project_passport.json')
    ap.add_argument('profile', nargs='?', default='profile.json')
    ap.add_argument('--out-dir', default=None)
    a = ap.parse_args()
    out = _paths.resolve(a.out_dir) if a.out_dir else _paths.DATA
    out.mkdir(parents=True, exist_ok=True)
    d = load_tsv(_paths.resolve(a.queries))
    P = json.loads(_paths.resolve(a.passport).read_text(encoding='utf-8'))
    prof = json.loads(_paths.resolve(a.profile).read_text(encoding='utf-8'))
    acc, parked, check, protected_hits = run(d, P, prof)
    report = verify(P, acc, parked, protected_hits, input_queries=d.keys())
    for name, obj in [('queries_accepted.json', acc), ('queries_parked.json', parked), ('queries_intent_check.json', check), ('protected_passport_hits.json', protected_hits), ('preflight_protected_report.json', report)]:
        (_paths.resolve(name)).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'unique': len(d), 'accepted': len(acc), 'parked': len(parked), 'intent_check': len(check), 'verify': report}, ensure_ascii=False, indent=2))
    if not report['ok']:
        raise SystemExit(2)

if __name__ == '__main__':
    main()
