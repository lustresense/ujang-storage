"""WSL JSON operations. No shell interpolation; never read a secret file."""
import os,sys,json,hashlib,subprocess,time,base64,fnmatch,stat
from pathlib import Path

def secret(p):
 return any(s.lower().startswith('.env') or any(x in s.lower() for x in ('token','secret','credential','private','id_ed25519','id_rsa')) or s.lower().endswith(('.pem','.key','.p12')) for s in Path(p).parts)
def path(s):
 p=Path(s)
 if not p.is_absolute() or secret(p):raise ValueError('unsafe path')
 return p.resolve(strict=True)
def git(root,*args):
 p=subprocess.run(['git','-C',str(root),*args],capture_output=True,timeout=10,env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1'))
 if p.returncode:raise ValueError('git operation failed: '+args[0])
 return p.stdout.decode(errors='replace').strip()
def files(root):
 out=[]
 for base,dirs,names in os.walk(root,followlinks=False):
  dirs[:]=[d for d in dirs if d not in ('.git','node_modules','.next','.wd') and not secret(d) and not (Path(base)/d).is_symlink()]
  for name in names:
   p=Path(base)/name
   if secret(name) or p.is_symlink() or not p.is_file():continue
   st=p.stat();out.append((str(p.relative_to(root)),st.st_mtime_ns,st.st_size))
 return sorted(out)
def safe_diff(root):
 names=git(root,'ls-files','-z').split('\0')
 # Diff contents of explicit allowlisted non-secret regular tracked files only.
 safe=[n for n in names if n and not secret(n) and (root/n).is_file() and not (root/n).is_symlink()]
 h=hashlib.sha256()
 for i in range(0,len(safe),100):
  p=subprocess.run(['git','--no-pager','-C',str(root),'diff','--no-ext-diff','--no-textconv','--binary','HEAD','--',*safe[i:i+100]],capture_output=True,timeout=10)
  if p.returncode:raise ValueError('safe diff failed')
  h.update(p.stdout)
 return h.hexdigest()
def probe(root):
 found=[];denied=0
 for p in Path('/proc').iterdir():
  if not p.name.isdigit() or int(p.name)==os.getpid():continue
  hits=0
  try:
   if p.stat().st_uid!=os.getuid():continue
   links=[p/'cwd',*list((p/'fd').iterdir())]
  except PermissionError:
   denied+=1
   continue
  except OSError:continue
  for link in links:
   try:
    target=link.resolve(strict=True)
    if target==root or root in target.parents:hits+=1
   except PermissionError:denied+=1
   except OSError:pass
  if hits:
   try:
    row=(p/'stat').read_text().rsplit(')',1)[1].split();ticks=int(row[11])+int(row[12]);start=int(row[19])
   except OSError:ticks=None;start=None
   found.append({'pid':int(p.name),'handles':hits,'cpu_ticks':ticks,'started':start})
 manifest=files(root);progress=root/'.wd/progress.json'
 gd=Path(git(root,'rev-parse','--absolute-git-dir'))
 return {'ok':True,'ts':time.time(),'root':str(root),'head':git(root,'rev-parse','HEAD'),'procs':found,'cpu_ticks':sum(p['cpu_ticks'] or 0 for p in found),'permission_denied':denied,'visibility':'same-uid-only','visibility_complete':denied==0,'newest_mtime':max([x[1]/1e9 for x in manifest] or [0]),'tree_hash':hashlib.sha256(json.dumps(manifest).encode()).hexdigest(),'diff_hash':safe_diff(root),'index_lock':(gd/'index.lock').exists(),'progress_hash':hashlib.sha256(progress.read_bytes()).hexdigest() if progress.is_file() and not progress.is_symlink() else None}
def main(q):
 op=q['op']
 if op=='preflight':
  root=path(q['repo']);top=path(git(root,'rev-parse','--show-toplevel'));head=git(root,'rev-parse','HEAD')
  if top!=root:raise ValueError('not repository root')
  if head!=q['base_sha']:raise ValueError('baseline mismatch')
  dirty=git(root,'status','--porcelain')
  if dirty:raise ValueError('dirty repository; no overwrite')
  return {'ok':True,'head':head,'root':str(root),'dirty':False}
 if op=='create':
  f=main(dict(op='preflight',repo=q['repo'],base_sha=q['base_sha']));root=Path(f['root'])
  task=q['task_id'];gen=int(q['generation'])
  import re
  if not re.fullmatch('[A-Za-z0-9_-]{1,80}',task) or gen<1:raise ValueError('invalid task/generation')
  # Sibling worktree avoids dirtying canonical repo with untracked outputs.
  out=root.parent/(root.name+'-wd-worktrees')/(task+'-g'+str(gen));out.parent.mkdir(exist_ok=True)
  if out.exists():raise ValueError('worktree already exists; reconcile journal first')
  branch='wd/'+task+'-g'+str(gen);git(root,'worktree','add','-b',branch,str(out),q['base_sha'])
  (out/'.wd').mkdir()
  # Do not mutate shared git/info/exclude; .wd is handled explicitly by verifier.
  return {'ok':True,'worktree':str(out),'branch':branch,'head':git(out,'rev-parse','HEAD')}
 root=path(q['root'])
 if op=='probe':
  result=probe(root);ports=set(int(x) for x in q.get('ports',[]));listeners=set()
  try:
   for net in ('tcp','tcp6'):
    for line in (Path('/proc/net')/net).read_text().splitlines()[1:]:
     fields=line.split()
     if fields[3]=='0A':listeners.add(int(fields[1].split(':')[1],16))
   result['ports_clear']=not bool(ports & listeners);result['listening_reserved_ports']=sorted(ports & listeners)
  except OSError:result['ports_clear']=False
  tracked=git(root,'ls-files','-z').split('\0')
  times=[]
  for name in tracked:
   p=root/name
   if name and not secret(name) and p.is_file() and not p.is_symlink():times.append(p.stat().st_mtime)
  result['source_mtime']=max(times or [0])
  return result
 if op=='same-output':
  a=path(q['a']);b=path(q['b'])
  if not a.is_dir() or not b.is_dir():raise ValueError('output path is not directory')
  return {'ok':True,'same':os.path.samefile(a,b),'a':str(a),'b':str(b)}
 if op=='target-ancestor':
  import re
  target=q['target'];base=q['base_sha']
  if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._/-]{0,200}',target) or '..' in target:raise ValueError('unsafe target')
  if not re.fullmatch(r'[a-f0-9]{40,64}',base):raise ValueError('invalid base')
  resolved=git(root,'rev-parse','--verify',target+'^{commit}')
  result=subprocess.run(['git','-C',str(root),'merge-base','--is-ancestor',base,resolved],capture_output=True,timeout=5)
  if result.returncode not in (0,1):raise ValueError('ancestry unknown')
  return {'ok':True,'ancestor':result.returncode==0,'target_sha':resolved}
 if op=='inspect':
  tracked=git(root,'ls-files','-z').split('\0');changed=git(root,'diff','--name-only','HEAD','-z').split('\0');untracked=git(root,'ls-files','--others','--exclude-standard','-z').split('\0')
  return {'ok':True,'root':str(root),'head':git(root,'rev-parse','HEAD'),'branch':git(root,'branch','--show-current'),'changed':[x for x in changed+untracked if x], 'committed_changed':[x for x in git(root,'diff','--name-only',q['base_sha'],'HEAD','-z').split('\0') if x], 'secret_paths_present':any(secret(x) for x in tracked if x),'last_commit':git(root,'log','-1','--format=%B'),'base_ancestor':subprocess.run(['git','-C',str(root),'merge-base','--is-ancestor',q['base_sha'],'HEAD'],capture_output=True,timeout=5).returncode==0}
 if op=='external':
  remotes=git(root,'remote').splitlines();snapshots=[]
  for name in remotes:
   # No URL is printed; forbid URLs embedding credentials before network lookup.
   url=git(root,'remote','get-url',name)
   from urllib.parse import urlsplit
   if '://' in url and (urlsplit(url).username or urlsplit(url).password):raise ValueError('credential-bearing remote refused')
   r=subprocess.run(['git','-C',str(root),'ls-remote',name],capture_output=True,text=True,timeout=10,env=dict(os.environ,GIT_TERMINAL_PROMPT='0'))
   if r.returncode:raise ValueError('remote inspection unavailable')
   snapshots.append({'name':name,'refs_hash':hashlib.sha256(r.stdout.encode()).hexdigest()})
  return {'ok':True,'git_effects_known':True,'remotes':snapshots,'head':git(root,'rev-parse','HEAD'),'trailers':git(root,'log','-5','--format=%H%n%B')}
 if op=='read':
  rel=q['relative'];raw=root/rel
  if Path(rel).is_absolute() or '..' in Path(rel).parts or secret(rel):raise ValueError('unsafe artifact')
  for part in [raw,*raw.parents]:
   if part==root:break
   if part.is_symlink():raise ValueError('symlink artifact refused')
  p=raw.resolve(strict=True)
  if not p.is_relative_to(root) or secret(p) or not p.is_file():raise ValueError('unsafe artifact')
  fd=os.open(raw,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
  try:
   st=os.fstat(fd)
   if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1:raise ValueError('non-regular or hardlinked artifact')
   if st.st_size>min(int(q.get('max_bytes',200000)),20_000_000):raise ValueError('artifact too large')
   with os.fdopen(fd,'rb',closefd=False) as stream:data=stream.read(st.st_size+1)
   if len(data)!=st.st_size:raise ValueError('artifact changed during read')
   return {'ok':True,'content':base64.b64encode(data).decode(),'mtime':st.st_mtime,'size':st.st_size}
  finally:os.close(fd)
 raise ValueError('unsupported operation')
if __name__=='__main__':
 try:print(json.dumps(main(json.loads(base64.b64decode(sys.argv[1])))))
 except Exception as e:print(json.dumps({'ok':False,'error':str(e)[:180]}))
