"""Parent QA, read-only live Notion renders; no delivery/state mutation."""
import ast
import hashlib
import json
import subprocess
from pathlib import Path

H = Path('/home/agentops/.hermes')
BASE = H / 'state/da-mobile-before'
SCRIPTS = H / 'skills/productivity/daily-assistant/scripts'

def verify():
    report = {'protected_files': {}, 'protected_functions': {}, 'live': {}}
    for name, expected in json.loads((BASE/'protected-files.json').read_text()).items():
        actual = hashlib.sha256((H/name).read_bytes()).hexdigest()
        report['protected_files'][name] = actual == expected
    previous = json.loads((BASE/'protected-ast.json').read_text())
    tree = ast.parse((SCRIPTS/'render_briefing.py').read_text())
    current = {n.name: ast.dump(n, include_attributes=False) for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in previous}
    report['protected_functions'] = {k: current.get(k) == v for k,v in previous.items()}
    for mode in ['morning', 'evening']:
        result = subprocess.run([str(H/'scripts'/f'da-{mode}.sh'), '--dry-run'], capture_output=True, text=True, timeout=90)
        report['live'][mode] = {'exit': result.returncode, 'chars': len(result.stdout), 'lines': len(result.stdout.splitlines()), 'stderr_empty': not result.stderr.strip()}
        if result.returncode == 0:
            target = BASE / f'{mode}-after.txt'
            target.write_text(result.stdout)
            target.chmod(0o600)
    report_path = BASE / 'parent-verification.json'
    report_path.write_text(json.dumps(report, indent=2))
    report_path.chmod(0o600)
    print(json.dumps(report, indent=2))
    assert all(report['protected_files'].values())
    assert all(report['protected_functions'].values())
    assert all(x['exit'] == 0 and x['chars'] <= 1400 and x['stderr_empty'] for x in report['live'].values())

if __name__ == '__main__':
    verify()
