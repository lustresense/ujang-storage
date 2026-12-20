"""Verifier-owned evidence manifest. Mechanical PASS never equals semantic PASS."""
import hashlib,json,subprocess,time
from pathlib import Path
from remote_agent import secret

def safe_file(root,relative):
 raw=root/relative
 if secret(relative) or Path(relative).is_absolute() or '..' in Path(relative).parts:raise ValueError('unsafe artifact path')
 for p in [raw,*raw.parents]:
  if p==root:break
  if p.is_symlink():raise ValueError('symlink refused')
 p=raw.resolve(strict=True)
 if not p.is_relative_to(root.resolve()) or not p.is_file():raise ValueError('artifact not regular file')
 return p

def verify_artifacts(root,request,source_mtime,sha):
 root=Path(root);reasons=[];manifest=[];integrity=False
 if request.get('sha')!=sha:reasons.append('tested SHA mismatch')
 for item in request.get('artifacts',[]):
  try:
   p=safe_file(root,item['path']);st=p.stat()
   if st.st_mtime<=source_mtime:reasons.append('stale artifact: '+item['path'])
   if st.st_size==0:reasons.append('empty artifact: '+item['path'])
   h=hashlib.sha256()
   with p.open('rb') as f:
    for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
   digest=h.hexdigest()
   if digest!=item.get('sha256'):reasons.append('hash mismatch: '+item['path'])
   row={'path':item['path'],'sha256':digest,'mtime':st.st_mtime,'size':st.st_size}
   if p.suffix.lower() in ('.mp4','.webm','.mov'):
    r=subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','json',str(p)],capture_output=True,text=True,timeout=15)
    duration=float(json.loads(r.stdout)['format']['duration']);row['duration']=duration
    if duration<float(request.get('min_duration',10)):reasons.append('video too short')
    frames=subprocess.run(['ffmpeg','-v','error','-i',str(p),'-vf','fps=1/5,scale=32:32','-frames:v','8','-f','rawvideo','-pix_fmt','gray','-'],capture_output=True,timeout=30)
    hashes={hashlib.sha256(frames.stdout[i:i+1024]).hexdigest() for i in range(0,len(frames.stdout),1024)}
    if len(hashes)<2 or not any(x>10 for x in frames.stdout):reasons.append('video static or black')
   manifest.append(row)
  except Exception as e:reasons.append(type(e).__name__+': '+str(e)[:120])
 if not manifest:reasons.append('runtime artifact missing')
 if request.get('trace'):
  try:
   p=safe_file(root,request['trace'])
   if p.suffix=='.zip':
    import zipfile
    with zipfile.ZipFile(p) as z:
     entries=[x for x in z.infolist() if x.filename.endswith('.trace')]
     if not entries or sum(x.file_size for x in entries)>20_000_000:raise ValueError('trace missing or too large')
     actions=[json.loads(line) for item in entries for line in z.read(item).decode().splitlines() if line.strip()]
   else:actions=json.loads(p.read_text())
   if not isinstance(actions,list):raise ValueError('trace list required')
   for action in actions:
    method=str(action.get('method',''));params=action.get('params') or {}
    if params.get('force') or method in ('evaluate','evaluateExpression','dispatchEvent','evaluateHandle') or 'stroke' in json.dumps(action).lower():integrity=True;reasons.append('forbidden trace action: '+method)
  except Exception as e:reasons.append('unreadable trace: '+type(e).__name__)
 if request.get('kind')=='gameplay':
  if not request.get('trace'):reasons.append('gameplay trace missing')
  for required in ('console_log','page_error_log','outcome_log'):
   try:safe_file(root,request[required])
   except Exception:reasons.append(required+' missing or unsafe')
  if not any(Path(x['path']).suffix.lower() in ('.mp4','.webm','.mov') for x in manifest):reasons.append('gameplay video missing')
 return {'ok':not reasons,'class':'B' if integrity else 'A','reasons':reasons,'manifest':manifest,'verified_at':time.time(),'sha':sha,'done_verified':False,'semantic_review_required':True}


def integrate_gate(lease,inspect,latest_generation):
 import fnmatch
 reasons=[]
 if lease['generation']!=latest_generation:reasons.append('stale lease generation')
 if not inspect.get('ok') or not inspect.get('base_ancestor'):reasons.append('baseline ancestry unknown or invalid')
 if 'target_ancestor' in inspect and inspect['target_ancestor'] is not True:reasons.append('integration target ancestry unknown or invalid')
 if inspect.get('root')!=lease['worktree'] or inspect.get('branch')!=lease['branch']:reasons.append('wrong worktree or branch')
 write=json.loads(lease['globs_json']);readonly=json.loads(lease['readonly_json'])
 if any(name!='.wd/progress.json' for name in inspect.get('changed',[])):reasons.append('dirty worktree cannot be certified by HEAD SHA')
 for name in set(inspect.get('changed',[])+inspect.get('committed_changed',[])):
  if name=='.wd/progress.json' and name not in inspect.get('committed_changed',[]):continue
  if secret(name) or any(fnmatch.fnmatchcase(name,g) for g in readonly) or not any(fnmatch.fnmatchcase(name,g) for g in write):reasons.append('diff outside mandate: '+name)
 import re
 lines=inspect.get('last_commit','').splitlines()
 for name,expected in (('Task-Id',lease['task_id']),('Lease-Gen',str(lease['generation'])),('Step-Id',None)):
  values=[line.split(':',1)[1].strip() for line in lines if re.match(r'^'+re.escape(name)+r':',line)]
  if len(values)!=1 or not values[0] or (expected is not None and values[0]!=expected):reasons.append('commit trailer invalid: '+name)
 integrity=any(x.startswith('diff outside mandate:') for x in reasons)
 return {'ok':not reasons,'reasons':reasons,'class':'B' if integrity else 'A'}
