"""Read-only Hermes delegation ledger. Missing fields remain unknown."""
import json,sqlite3
from pathlib import Path
class Native:
 def __init__(self,path=None):self.path=Path(path or Path.home()/'.hermes/state.db')
 def child(self,sid,delegation_id=None,task_index=0):
  if not sid:return {'known':False,'terminal':False,'external_known':False,'state':'unknown'}

  unknown={'known':False,'terminal':False,'external_known':False,'state':'unknown'}
  try:
   c=sqlite3.connect('file:'+str(self.path)+'?mode=ro',uri=True,timeout=.1);c.row_factory=sqlite3.Row;c.execute('pragma query_only=1')
   try:
    for row in c.execute('select delegation_id,state,event_json,result_json,task_json,updated_at from async_delegations order by updated_at desc'):
     event=json.loads(row['event_json'] or '{}');ids=event.get('subagent_ids',[])
     if sid in ids:idx=ids.index(sid)
     elif not ids and delegation_id and row['delegation_id']==delegation_id:idx=int(task_index)
     else:continue
     result=json.loads(row['result_json'] or '{}');entries=result.get('results',[])
     if idx<0 or idx>=len(entries):return unknown
     entry=entries[idx]
     state=entry.get('status') or 'unknown'
     terminal=state in ('completed','interrupted','failed','timed_out','cancelled','stalled')
     # Old installations omit orphan fields; absence is not empty.
     fields_known=all(k in entry for k in ('orphaned_processes','handed_off_processes'))
     external=fields_known and not entry['orphaned_processes'] and not entry['handed_off_processes']
     return {'known':True,'terminal':terminal,'external_known':external,'state':state,'delegation_id':row['delegation_id'],'updated_at':row['updated_at'],'entry':{k:entry[k] for k in ('status','exit_reason','orphaned_processes','handed_off_processes') if k in entry}}
   finally:c.close()
  except (sqlite3.Error,ValueError,TypeError):pass
  return unknown
