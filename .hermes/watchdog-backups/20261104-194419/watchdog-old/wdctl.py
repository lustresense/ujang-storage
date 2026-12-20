#!/usr/bin/env python3
"""Single JSON line command surface; mutations fenced by epoch."""
import sys,json,argparse,time,os,sqlite3
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'lib'))
from wdlib import Store,GateError,encoded

def main():
 p=argparse.ArgumentParser();p.add_argument('--home');p.add_argument('--epoch',type=int);p.add_argument('--text',action='store_true');sub=p.add_subparsers(dest='cmd',required=True)
 sub.add_parser('init');sub.add_parser('probe-install')
 x=sub.add_parser('reconcile');x.add_argument('--session',required=True)
 x=sub.add_parser('status');x.add_argument('--brief',action='store_true')
 x=sub.add_parser('hold');x.add_argument('--note',default='PO hold')
 x=sub.add_parser('resume');x.add_argument('--by',choices=['PO'],required=True);x.add_argument('--note',required=True)
 x=sub.add_parser('task');ts=x.add_subparsers(dest='op',required=True);x=ts.add_parser('add');x.add_argument('--file',required=True)
 x=sub.add_parser('ready-set')
 x=sub.add_parser('lease');ls=x.add_subparsers(dest='op',required=True)
 for op in ('show','create'):
  x=ls.add_parser(op);x.add_argument('id')
 ls.add_parser('list')
 x=sub.add_parser('bind');x.add_argument('id');x.add_argument('subagent')
 for op in ('quiesce','integrate-check','release'):
  x=sub.add_parser(op);x.add_argument('id')
  if op=='integrate-check':x.add_argument('--target',required=True)
 x=sub.add_parser('quarantine');x.add_argument('id');x.add_argument('--reason',required=True)
 x=sub.add_parser('journal');x.add_argument('phase',choices=['intent','confirm','abort']);x.add_argument('key');x.add_argument('--type',required=True);x.add_argument('--lease');x.add_argument('--payload',default='{}')
 x=sub.add_parser('policy');x.add_argument('op',choices=['show','set-mode']);x.add_argument('rule',nargs='?');x.add_argument('mode',nargs='?',choices=['off','shadow','enforce'])
 sub.add_parser('cron-inventory');sub.add_parser('digest')
 x=sub.add_parser('verify');x.add_argument('id');x.add_argument('--request',required=True)
 x=sub.add_parser('incident');x.add_argument('op',choices=['show','ack']);x.add_argument('key');x.add_argument('--action',choices=['steer','stop','quarantine','ignore']);x.add_argument('--note')
 for op in ('verify-env','selftest'):sub.add_parser(op)
 x=sub.add_parser('record-meta');x.add_argument('key');x.add_argument('--json',required=True)
 x=sub.add_parser('meta');x.add_argument('key')
 x=sub.add_parser('record-stop');x.add_argument('id');x.add_argument('--receipt',required=True);x.add_argument('--listing',required=True)
 a=p.parse_args();s=Store(a.home)
 if a.cmd=='meta':
  with s.db(readonly=True) as c:return {'key':a.key,'value':s.get_meta(c,a.key)}
 if a.cmd=='record-meta':
  if not a.key.startswith(('verify.','pause.','test.','implementation_','native_binding.','external_inspection.','ram_')):raise GateError('reserved meta key')
  value=json.loads(a.json)
  with s.mutation(a.epoch) as c:
   s.set_meta(c,a.key,value);s._journal(c,a.epoch,'meta:'+str(time.time_ns()),'confirm','meta',payload={'key':a.key,'value':value})
  return {'recorded':a.key}
 if a.cmd=='record-stop':return s.record_stop(a.id,json.loads(Path(a.receipt).read_text()),json.loads(Path(a.listing).read_text()),a.epoch)

 if a.cmd=='init':return s.init()
 if a.cmd=='reconcile':return s.reconcile(a.session)
 if a.cmd in ('status','digest'):return s.status()
 if a.cmd=='hold':return s.hold(a.epoch,a.note)
 if a.cmd=='resume':
  with s.mutation(a.epoch) as c:
   s.set_meta(c,'hold',0);s.set_meta(c,'hold_reason','PO: '+a.note)
  return {'hold':0}
 if a.cmd=='task':return s.task_add(json.loads(Path(a.file).read_text()),a.epoch)
 if a.cmd=='lease':
  if a.op=='show':return s.lease(a.id)
  if a.op=='create':return s.lease_create(a.id,a.epoch)
  with s.db(readonly=True) as c:return {'leases':[dict(r) for r in c.execute('select * from leases')]}
 if a.cmd=='bind':return s.bind(a.id,a.subagent,a.epoch)
 if a.cmd=='ready-set':
  import yaml
  cfg=yaml.safe_load((Path.home()/'.hermes/config.yaml').read_text());limit=(cfg.get('delegation') or {}).get('max_concurrent_children',10)
  try:
   c=sqlite3.connect('file:'+str(Path.home()/'.hermes/state.db')+'?mode=ro',uri=True);c.execute('pragma query_only=on')
   active=c.execute("select count(*) from async_delegations where state in ('running','stalling','finalizing')").fetchone()[0];c.close()
  except sqlite3.Error:raise GateError('native child ledger unavailable',3)
  mem={k:int(v.split()[0]) for k,v in [line.split(':',1) for line in Path('/proc/meminfo').read_text().splitlines()]}
  with s.db(readonly=True) as c:ram=s.get_meta(c,'ram_per_worker_mb')
  return s.ready_set(limit,active,mem['MemAvailable']//1024,ram)
 if a.cmd=='probe-install':
  from wdremote import Remote
  r=Remote().install()
  if not r['ok']:raise GateError('probe install failed',3)
  return r
 if a.cmd=='journal':
  with s.mutation(a.epoch) as c:s._journal(c,a.epoch,a.key,a.phase,a.type,a.lease,json.loads(a.payload))
  return {'recorded':a.phase,'key':a.key}
 if a.cmd in ('release','quarantine'):
  with s.mutation(a.epoch) as c:
   lease=c.execute('select state from leases where lease_id=?',(a.id,)).fetchone()
   if not lease:raise GateError('unknown lease')
   if a.cmd=='release' and lease['state']!='QUIESCED':raise GateError('quiescence not certified')
   c.execute('update leases set state=? where lease_id=?',('RELEASED' if a.cmd=='release' else 'QUARANTINED',a.id))
   s._journal(c,a.epoch,a.cmd+':'+a.id+':'+str(time.time_ns()),'confirm',a.cmd,a.id,{'reason':getattr(a,'reason','')})
  return {'lease_id':a.id,'state':'RELEASED' if a.cmd=='release' else 'QUARANTINED','wip_preserved_in_place':True}
 if a.cmd=='integrate-check':
  from wdremote import Remote
  from wdevidence import integrate_gate
  l=s.lease(a.id);remote=Remote();i=remote.call('inspect',root=l['worktree'],base_sha=l['base_sha'])
  target=remote.call('target-ancestor',root=l['repo'],base_sha=l['base_sha'],target=a.target)
  i['target_ancestor']=bool(target.get('ok') and target.get('ancestor') is True)
  with s.db(readonly=True) as c:g=c.execute('select max(generation) from leases where task_id=?',(l['task_id'],)).fetchone()[0]
  r=integrate_gate(l,i,g)
  if not r['ok']:raise GateError(encoded(r))
  return r
 if a.cmd=='cron-inventory':
  jobs=json.loads((Path.home()/'.hermes/cron/jobs.json').read_text())['jobs']
  return {'jobs':[{k:j.get(k) for k in ('id','name','schedule','no_agent','deliver','attach_to_session','enabled','script','last_status','last_run_at')} for j in jobs]}
 if a.cmd=='policy':
  from wdpolicy import Policy
  policy=Policy(s.home)
  if a.op=='show':return policy.load()
  with s.mutation(a.epoch) as c:
   evidence=s.get_meta(c,'promotion.'+str(a.rule),{})
   try:result=policy.set_mode(a.rule,a.mode,evidence)
   except ValueError as ex:raise GateError(str(ex))
   s._journal(c,a.epoch,'policy:'+str(time.time_ns()),'confirm','policy',payload={'rule':a.rule,'mode':a.mode,'evidence':evidence})
  return result
 if a.cmd=='incident':
  with s.db(readonly=True) as c:r=c.execute('select * from incidents where incident_key=?',(a.key,)).fetchone()
  if not r:raise GateError('unknown incident')
  if a.op=='ack':
   if not a.action or not a.note:raise GateError('action and note required')
   with s.mutation(a.epoch) as c:
    c.execute("update incidents set state='ACKED',acked_at=? where incident_key=?",(time.time(),a.key));s._journal(c,a.epoch,'incident:'+a.key+':'+str(time.time_ns()),'confirm',a.action,r['lease_id'],{'note':a.note})
  return dict(r)
 if a.cmd=='quiesce':return s.quiesce(a.id,a.epoch)
 if a.cmd=='verify':return s.verify(a.id,json.loads(Path(a.request).read_text()),a.epoch)
 if a.cmd in ('verify-env','selftest'):
  import subprocess
  from acceptance import evaluate
  r=subprocess.run([sys.executable,'-m','unittest','discover','-s',str(Path.home()/'.hermes/cache/watchdog-v33'),'-p','test_*.py'],capture_output=True,text=True,timeout=180)
  acc=evaluate(s.home)
  result={'ok':r.returncode==0 and acc['ok'],'unit_ok':r.returncode==0,'acceptance':acc,'scope':'unit, remote, and L3/L4 acceptance harness','output':r.stderr[-1000:]}
  if not result['ok']:raise GateError(encoded(result),3)
  return result
 raise GateError('unsupported command')
if __name__=='__main__':
 try:print(encoded(main()))
 except GateError as e:print(encoded({'ok':False,'error':str(e)}));sys.exit(e.code)
 except Exception as e:print(encoded({'ok':False,'error':type(e).__name__+': '+str(e)[:200]}));sys.exit(3)
