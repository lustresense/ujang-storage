"""Preserve native settings; append only explicit spec deny patterns."""
from copy import deepcopy
DENY=['git push*','git * push*','git reset --hard*','git clean*','git * --force*','rm -rf /*','sudo *','cat *.env*','*curl*|*sh*','*wget*|*sh*']
def hardened(config):
 result=deepcopy(config)
 a=result.setdefault('approvals',{})
 a['deny']=list(dict.fromkeys([*a.get('deny',[]),*DENY]))
 return result

def install(config_path,backup_path):
 import os,shutil,yaml
 from pathlib import Path
 p=Path(config_path);b=Path(backup_path)
 if b.exists():raise ValueError('backup already exists')
 shutil.copy2(p,b);os.chmod(b,0o600)
 # Keep unrelated YAML text, comments and provider declarations unchanged.
 import re
 original=p.read_text();data=yaml.safe_load(original);result=hardened(data)
 section=yaml.safe_dump({'approvals':result['approvals']},sort_keys=False)
 match=re.search(r'^approvals:\s*(?:#.*)?$',original,re.M)
 if match:
  end=re.search(r'^\S[^\n]*:',original[match.end():],re.M)
  stop=match.end()+end.start() if end else len(original)
  updated=original[:match.start()]+section+'\n'+original[stop:]
 elif 'approvals' not in data:updated=original.rstrip()+'\n\n'+section
 else:raise ValueError('non-block approvals mapping; manual scoped edit required')
 parsed=yaml.safe_load(updated)
 if parsed!=result:raise ValueError('config preservation check failed')
 tmp=p.with_suffix('.yaml.watchdog-tmp');tmp.write_text(updated);os.chmod(tmp,0o600);os.replace(tmp,p)
 return {'backup':str(b),'added_deny':len(set(result['approvals']['deny'])-set(data.get('approvals',{}).get('deny',[])))}

if __name__=='__main__':
 import sys,json
 print(json.dumps(install(*sys.argv[1:])))
