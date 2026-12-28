"""Policy file, atomic writes. Promotion evidence must come from host ledger."""
import os,time,json
from pathlib import Path
import yaml

class Policy:
 def __init__(self,home):self.home=Path(home);self.path=self.home/'policy.yaml'
 def init(self):
  self.home.mkdir(parents=True,exist_ok=True)
  if not self.path.exists():self.path.write_text(Path(__file__).with_name('default-policy.yaml').read_text())
  return self.load()
 def load(self):
  p=yaml.safe_load(self.path.read_text())
  if not isinstance(p,dict) or not isinstance(p.get('modes'),dict):raise ValueError('invalid policy')
  if any(v not in ('off','shadow','enforce') for v in p['modes'].values()):raise ValueError('invalid mode')
  return p
 def set_mode(self,rule,mode,evidence):
  p=self.load()
  if rule not in p['modes'] or mode not in ('off','shadow','enforce'):raise ValueError('unknown rule/mode')
  if rule=='hold_dispatch_block' and mode!='enforce':raise ValueError('mandatory HOLD safeguard')
  if mode=='enforce' and rule not in ('hold_dispatch_block','revoked-lease'):
   e=evidence or {}
   if any(type(e.get(k)) is not int for k in ('real_calls','recent_passes','false_positives')):raise ValueError('promotion evidence counts must be integers')
   if not isinstance(e.get('age_hours'),(int,float)) or not __import__('math').isfinite(e['age_hours']) or e.get('age_hours',0)<72 or e.get('real_calls',0)<50 or e.get('false_positives',1)!=0 or e.get('review_complete') is not True or e.get('recent_passes',0)<3 or not 0<=time.time()-e.get('tested_at',0)<=86400:
    raise ValueError('promotion gate: 72h,50 real worker calls,zero reviewed FP,recent3/3 L1-L3 required')
  p['modes'][rule]=mode
  tmp=self.path.with_suffix('.yaml.tmp');tmp.write_text(yaml.safe_dump(p,sort_keys=False));os.replace(tmp,self.path)
  return p
