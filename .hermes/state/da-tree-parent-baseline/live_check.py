"""Exercise real wrappers without printing task text or sending."""
from pathlib import Path
import subprocess,json
h=Path('/home/agentops/.hermes');b=h/'state/da-tree-parent-baseline'
report={}
for mode in ['morning','evening']:
    p=subprocess.run([str(h/f'scripts/da-{mode}.sh'),'--dry-run'],capture_output=True,text=True,timeout=100)
    report[mode]={'exit':p.returncode,'chars':len(p.stdout),'tree':bool('└─' in p.stdout or 'Tidak ada tugas aktif' in p.stdout),'stderr_empty':not p.stderr.strip()}
    assert p.returncode==0 and report[mode]['tree'] and len(p.stdout)<=1400,(mode,report[mode])
(b/'live_check.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
