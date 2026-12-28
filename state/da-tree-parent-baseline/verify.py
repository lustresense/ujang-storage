import ast, hashlib, json
from pathlib import Path
h=Path('/home/agentops/.hermes');b=h/'state/da-tree-parent-baseline'
base=json.loads((b/'protected.json').read_text())
checks={p:hashlib.sha256((h/p).read_bytes()).hexdigest()==sha for p,sha in base['files'].items()}
module=ast.parse((h/'skills/productivity/daily-assistant/scripts/render_briefing.py').read_text())
functions={n.name:ast.dump(n,include_attributes=False) for n in module.body if isinstance(n,ast.FunctionDef)}
checks.update({name:functions.get(name)==s for name,s in base['functions'].items()})
runtime={'next_run_at','last_run_at','last_status','last_error','last_delivery_error','failure_streak','fire_claim','repeat','monitor_state'}
cron=[{k:v for k,v in x.items() if k not in runtime} for x in json.loads((h/'cron/jobs.json').read_text())['jobs']]
checks['cron_definition_unchanged']=cron==base['cron']
print(json.dumps(checks,indent=2));assert all(checks.values()),'Protected surface changed'
