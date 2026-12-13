#!/usr/bin/env python3
# os_cli.py — единая точка входа: python3 scripts/os_cli.py <команда>
# Команды: status | run [этап] | serve | console | check
import sys as _sys; from pathlib import Path as _P; _sys.path.insert(0, str(_P(__file__).resolve().parent)); import paths as _paths
import argparse, subprocess, json, sys

SCRIPTS = _P(__file__).resolve().parent
STAGES = ['apply-decisions','preflight','gate','compose','qa','finalize','artifact','bundle','all']

def sh(cmd, **kw):
    print('>>', ' '.join(map(str, cmd)))
    return subprocess.run(cmd, **kw).returncode

def cmd_status(a):
    st = _paths.state_load()
    rep = json.loads((_paths.REPORTS/'info_gate_report.json').read_text(encoding='utf-8')) if (_paths.REPORTS/'info_gate_report.json').exists() else {}
    print('GATE ok_to_launch:', rep.get('ok_to_launch'), '| missing:', rep.get('missing_count'), '| blockers:', rep.get('launch_blockers'))
    for s in _paths.STAGES:
        info = st['stages'].get(s, {})
        mark = {'done':'OK','failed':'FAIL'}.get(info.get('status'), '--')
        print(f"  [{mark:>4}] {s:<16} {info.get('at','')}")

def cmd_run(a):
    sys.exit(sh([sys.executable, str(SCRIPTS/'agent_pipeline.py'), a.stage] + (['--force'] if a.force else [])))

def cmd_serve(a):
    sys.exit(sh([sys.executable, str(_paths.CONSOLE/'console_server.py'), '--port', str(a.port)]))

def cmd_console(a):
    sys.exit(sh([sys.executable, str(SCRIPTS/'build_os_console.py')]))

def cmd_check(a):
    rc = sh([sys.executable, '-m', 'compileall', '-q', str(SCRIPTS)])
    rc |= sh([sys.executable, '-c', 'import sys; sys.path.insert(0,r"%s"); import paths; paths.resolve("x")' % SCRIPTS])
    print('check ->', 'PASS' if rc == 0 else 'FAIL'); sys.exit(rc)

def main():
    ap = argparse.ArgumentParser(prog='os', description='Project OS — единый интерфейс управления')
    sp = ap.add_subparsers(dest='cmd', required=True)
    sp.add_parser('status').set_defaults(f=cmd_status)
    r = sp.add_parser('run'); r.add_argument('stage', choices=STAGES); r.add_argument('--force', action='store_true'); r.set_defaults(f=cmd_run)
    v = sp.add_parser('serve'); v.add_argument('--port', type=int, default=8000); v.set_defaults(f=cmd_serve)
    c = sp.add_parser('console'); c.set_defaults(f=cmd_console)
    k = sp.add_parser('check'); k.set_defaults(f=cmd_check)
    a = ap.parse_args(); a.f(a)

if __name__ == '__main__':
    main()
