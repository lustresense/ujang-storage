"""Scoped VM->WSL transport, keys referenced as paths, never read."""
import base64,json,subprocess,os
from pathlib import Path
class Remote:
 def __init__(self):
  self.args=['ssh','-i',str(Path.home()/'.ssh/id_ed25519_ujang_wsl'),'-o','BatchMode=yes','-o','IdentitiesOnly=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=8','-o','ControlMaster=auto','-o','ControlPersist=60','-o','ControlPath='+str(Path.home()/'.hermes/cache/watchdog-v33/ssh-%C'),'-p','2222','user_06@10.252.173.211']
 def call(self,op,**kw):
  payload=base64.b64encode(json.dumps(dict(op=op,**kw)).encode()).decode()
  try:
   r=subprocess.run([*self.args,'python3 - '+payload],input=Path(__file__).with_name('remote_agent.py').read_text(),capture_output=True,text=True,timeout=20)
   if r.returncode:return {'ok':False,'unknown':True,'error':'SSH/process failure','exit_code':r.returncode}
   return json.loads(r.stdout)
  except (subprocess.TimeoutExpired,ValueError,OSError):return {'ok':False,'unknown':True,'error':'probe unavailable'}
 def install(self):
  # Fixed destination only; never execute arbitrary install path from repo/log.
  command='python3 -c '+"'import pathlib,sys;p=pathlib.Path.home()/\"wd\";p.mkdir(exist_ok=True);f=p/\"probe.py\";f.write_text(sys.stdin.read());f.chmod(0o700);print(str(f))'"
  r=subprocess.run([*self.args,command],input=Path(__file__).with_name('remote_agent.py').read_text(),capture_output=True,text=True,timeout=20)
  return {'ok':r.returncode==0,'installed':'/home/user_06/wd/probe.py'}
