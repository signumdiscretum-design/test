#!/usr/bin/env python3
# console_server.py — Project OS Console: локальная панель управления конвейером.
# Разделы: Обзор (стадии/шлюз), Утверждения (заголовки), Карточки (превью), Запуск (этапы конвейера).
# Только stdlib. Запуск: python3 scripts/os_cli.py serve  (или python3 console/console_server.py)
import sys as _sys, json, subprocess, threading, time, html
from pathlib import Path as _P
_sys.path.insert(0, str(_P(__file__).resolve().parent.parent / 'scripts'))
import paths as _paths
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

SCRIPTS = _paths.ROOT / 'scripts'
RUN_LOG = []          # буфер вывода последнего запуска
RUN_LOCK = threading.Lock()
RUNNING = {'flag': False}

def jload(p, d=None):
    p = _paths.resolve(p)
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else d

def snapshot():
    st = _paths.state_load()
    gate = jload('info_gate_report.json', {})
    approved = jload('approved_titles.json', {})
    tfa = jload('titles_for_approval.json', [])
    cards = sorted([f.stem.replace('_final', '') for f in _paths.CARDS.glob('*_final.html')])
    qa = jload('pipeline_qa_report.json', [])
    P = jload('project_passport.json', {})
    return {
        'stages': st.get('stages', {}),
        'stage_order': _paths.STAGES,
        'gate': {'ok': gate.get('ok_to_launch'), 'missing': gate.get('missing_count'),
                 'blockers': gate.get('launch_blockers', 0)},
        'approved': approved,
        'pending': [t if isinstance(t, dict) else {'id': t} for t in tfa],
        'cards': cards,
        'qa': {r['cluster']: r for r in qa},
        'control': P.get('clusters', {}).get('control', {}),
        'running': RUNNING['flag'],
        'log': RUN_LOG[-200:],
    }

def runner(stage, force=False):
    cmd = [sys.executable, str(SCRIPTS / 'agent_pipeline.py'), stage] + (['--force'] if force else [])
    with RUN_LOCK:
        RUN_LOG.append(f'=== {time.strftime("%H:%M:%S")} запуск: {" ".join(cmd[1:])} ===')
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
        out = (r.stdout or '') + (('\nSTDERR:\n' + r.stderr) if r.stderr else '')
        with RUN_LOCK:
            RUN_LOG.extend(out.splitlines()[-150:])
            RUN_LOG.append(f'=== finished rc={r.returncode} ===')
    except Exception as e:
        with RUN_LOCK:
            RUN_LOG.append(f'!!! ошибка: {e!r}')
    finally:
        RUNNING['flag'] = False

def apply_decision(cid, action, title=''):
    dec = jload('approval_decisions.json', {}) or {}
    dec[cid] = {'action': action, 'title': title, 'at': time.strftime('%Y-%m-%dT%H:%M:%S')}
    p = _paths.resolve('approval_decisions.json')
    p.write_text(json.dumps(dec, ensure_ascii=False, indent=2), encoding='utf-8')
    if action == 'approve' and title:
        at = jload('approved_titles.json', {}) or {}
        at[cid] = title
        _paths.resolve('approved_titles.json').write_text(json.dumps(at, ensure_ascii=False, indent=2), encoding='utf-8')

PAGE = """<!doctype html><html lang=ru><head><meta charset=utf-8>
<title>Project OS Console</title><style>
body{font-family:system-ui,sans-serif;margin:0;background:#0f1419;color:#d7dde4}
header{padding:14px 24px;background:#161d26;display:flex;align-items:center;gap:16px}
h1{font-size:18px;margin:0} nav a{color:#7aa2c9;margin-right:14px;text-decoration:none;font-size:14px}
main{padding:20px 24px;max-width:1100px} .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px}
.card,.stage{background:#1a222c;border:1px solid #2a3644;border-radius:8px;padding:12px}
.ok{color:#5dd47e}.fail{color:#ff6b6b}.pend{color:#8b98a8}
.badge{display:inline-block;padding:2px 8px;border-radius:10px;font-size:12px;background:#2a3644}
button,input[type=text]{background:#243244;color:#d7dde4;border:1px solid #374a61;border-radius:6px;padding:6px 12px;cursor:pointer;font-size:13px}
button:hover{background:#2e4058} pre{background:#10161d;border-radius:8px;padding:12px;overflow:auto;font-size:12px;max-height:400px}
table{border-collapse:collapse;width:100%} td,th{padding:6px 10px;border-bottom:1px solid #2a3644;text-align:left;font-size:13px}
iframe{width:100%;height:70vh;border:1px solid #2a3644;border-radius:8px;background:#fff}
</style></head><body>
<header><h1>&#9881; Project OS Console</h1>
<nav><a href=/>Обзор</a><a href=/approvals>Утверждения</a><a href=/cards>Карточки</a><a href=/run>Запуск</a></nav>
<span id=runstate class=badge></span></header>
<main>__BODY__</main>
<script>
async function poll(){try{const r=await fetch('/api/snapshot');const s=await r.json();
document.getElementById('runstate').textContent=s.running?'ВЫПОЛНЯЕТСЯ...':'ожидание';}catch(e){}
setTimeout(poll,2000);}poll();
async function post(url,data){await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});location.reload();}
function decide(cid,title,act){post('/api/decide',{cid,act,title:prompt('Заголовок для '+cid)||title});}
function runStage(st){post('/api/run',{stage:st});setTimeout(()=>location.href='/run',300);}
</script></body></html>"""

def page(body): return PAGE.replace('__BODY__', body)

def render_dashboard(s):
    g = s['gate']
    rows = ''
    marks = {'done': ('OK', 'ok'), 'failed': ('FAIL', 'fail')}
    for st in s['stage_order']:
        info = s['stages'].get(st, {})
        label, cls = marks.get(info.get('status'), ('—', 'pend'))
        rows += f"<tr><td>{st}</td><td class={cls}>{label}</td><td>{info.get('at','')}</td><td class=pend>{html.escape(str(info.get('detail','')))[:120]}</td></tr>"
    c = s['control']
    return page(f"""
<h2>Обзор</h2>
<div class=grid>
 <div class=card>Шлюз<br><b class={'ok' if g['ok'] else 'fail'}>{'РАЗРЕШЁН' if g['ok'] else 'ЗАБЛОКИРОВАН'}</b><br><small>не хватает: {g['missing']} · блокировки: {g['blockers']}</small></div>
 <div class=card>Утверждено заголовков<br><b>{len(s['approved'])}</b></div>
 <div class=card>Карточек собрано<br><b>{len(s['cards'])}</b></div>
 <div class=card>Контроль<br><small>объявлений {c.get('ads','?')} · фраз {c.get('phrases','?')}</small></div>
</div>
<h3>Этапы конвейера</h3><table><tr><th>этап</th><th>статус</th><th>когда</th><th>детали</th></tr>{rows}</table>""")

def render_approvals(s):
    rows = ''
    for cid, title in sorted(s['approved'].items()):
        q = s['qa'].get(cid, {})
        stat = 'QA пройден' if q.get('passed') else ('QA провален' if q else 'нет QA')
        cls = 'ok' if q.get('passed') else 'fail'
        rows += f'<tr><td>{cid}</td><td>{html.escape(title)}</td><td class={cls}>{stat}</td><td><button onclick="runStage(\'{cid}\')">пересобрать</button></td></tr>'
    pend = ''.join('<li>%s — %s <button onclick="decide(\'%s\',\'\')">утвердить</button></li>' % (p_.get('id','?'), html.escape(str(p_.get('question', p_.get('title',''))))[:100], p_.get('id','')) for p_ in s['pending'] if p_.get('id') not in s['approved'])
    return page(f"""<h2>Утверждения</h2><p>Утверждённые заголовки ({len(s['approved'])}):</p>
<table><tr><th>ID</th><th>заголовок</th><th>QA</th><th></th></tr>{rows}</table>
<h3>Ожидают решения</h3><ul>{pend or '<li class=ok>Все утверждены ✓</li>'}</ul>""")

def render_cards(s):
    opts = ''.join(f"<option value={c}>{c}</option>" for c in s['cards'])
    sel = s['cards'][0] if s['cards'] else ''
    return page(f"""<h2>Просмотр карточек</h2>
<select id=c style="background:#243244;color:#d7dde4;padding:6px">{opts}</select>
<button onclick="document.getElementById('f').src='/card/'+document.getElementById('c').value">показать</button>
<iframe id=f src="/card/{sel}"></iframe>""")

def render_run(s):
    stages = ['all'] + _paths.STAGES
    btns = ''.join('<button onclick="runStage(\'%s\')"%s>%s</button> ' % (x, ' disabled' if s['running'] else '', x) for x in stages)
    log = html.escape('\n'.join(s['log'][-120:]))
    return page(f"""<h2>Запуск конвейера</h2><p>{btns}<button onclick="fetch('/api/log').then(r=>r.text()).then(t=>document.getElementById('log').textContent=t)">обновить лог</button></p>
<pre id=log>{log}</pre>""")

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, body, code=200, ctype='text/html; charset=utf-8'):
        b = body.encode('utf-8')
        self.send_response(code); self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        u = urlparse(self.path).path
        s = snapshot()
        if u == '/': self._send(render_dashboard(s))
        elif u == '/approvals': self._send(render_approvals(s))
        elif u == '/cards': self._send(render_cards(s))
        elif u == '/run': self._send(render_run(s))
        elif u == '/api/snapshot': self._send(json.dumps(s, ensure_ascii=False), ctype='application/json')
        elif u == '/api/log': self._send('\n'.join(RUN_LOG[-200:]), ctype='text/plain; charset=utf-8')
        elif u.startswith('/card/'):
            cid = u.split('/')[-1].replace('.html', '')
            if not cid.isalnum(): return self._send('bad id', 400, 'text/plain')
            f = _paths.CARDS / f'{cid}_final.html'
            self._send(f.read_text(encoding='utf-8')) if f.exists() else self._send('not found', 404, 'text/plain')
        elif u.startswith('/static/'):
            name = u.split('/')[-1].replace('/', '')
            f = _paths.CONSOLE / name
            if f.exists() and f.suffix == '.html': self._send(f.read_text(encoding='utf-8'))
            else: self._send('not found', 404, 'text/plain')
        else: self._send('not found', 404, 'text/plain')
    def do_POST(self):
        n = int(self.headers.get('Content-Length', 0))
        data = json.loads(self.rfile.read(n) or b'{}')
        u = urlparse(self.path).path
        if u == '/api/decide':
            apply_decision(data.get('cid', ''), data.get('act', 'approve'), data.get('title', ''))
            self._send(json.dumps({'ok': True}), ctype='application/json')
        elif u == '/api/run':
            stage = data.get('stage', 'status')
            if stage not in _paths.STAGES + ['all', 'apply-decisions', 'bundle', 'status']:
                return self._send('bad stage', 400, 'text/plain')
            if RUNNING['flag']:
                return self._send('already running', 409, 'text/plain')
            RUNNING['flag'] = True
            threading.Thread(target=runner, args=(stage,), daemon=True).start()
            self._send(json.dumps({'ok': True}), ctype='application/json')
        else: self._send('not found', 404, 'text/plain')

if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument('--port', type=int, default=8000)
    a = ap.parse_args()
    print(f'Project OS Console → http://localhost:{a.port}')
    HTTPServer(('127.0.0.1', a.port), H).serve_forever()
