from pathlib import Path
import ast,json,hashlib
h=Path.home()/'.hermes';b=h/'state/da-rich-parent-before';base=json.loads((b/'baseline.json').read_text());checks={}
for p,sha in base['hashes'].items():
 if p.endswith(('render_briefing.py','da_run.py')):continue
 checks[p]=hashlib.sha256((h/p).read_bytes()).hexdigest()==sha
for f,funcs in base['functions'].items():
 tree=ast.parse((h/'skills/productivity/daily-assistant/scripts'/f).read_text());current={n.name:ast.dump(n,include_attributes=False) for n in tree.body if isinstance(n,ast.FunctionDef)}
 for name,old in funcs.items():checks[f+':'+name]=current.get(name)==old
print(json.dumps(checks,indent=2));assert all(checks.values())
