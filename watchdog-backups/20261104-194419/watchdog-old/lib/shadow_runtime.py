"""Sandbox-use shadow storage; no shared connection across hook threads."""
import json, os, sqlite3
from pathlib import Path

def home():
    return Path(os.environ.get('WD_HOME',str(Path.home()/'.hermes/watchdog')))

def lookup(task,session):
    if not task and not session:return None
    db=home()/'watchdog.db'
    c=sqlite3.connect('file:'+str(db)+'?mode=ro',uri=True,timeout=.05);c.row_factory=sqlite3.Row
    try:
        row=c.execute("select lease_id,state,worktree,globs_json as write_globs,readonly_json as readonly_globs from leases where (? != '' and subagent_id=?) or (? != '' and child_session_id=?) limit 1",(task,task,session,session)).fetchone()
        return dict(row) if row else None
    finally:c.close()

def record(event):
    c=sqlite3.connect(str(home()/'watchdog.db'),timeout=.05)
    try:
        c.execute('insert into events(ts,lease_id,kind,tool,detail_json) values(?,?,?,?,?)',(event['ts'],event['lease_id'],event['kind'],event['tool'],json.dumps({'rule':event['rule'],'shadow':True})))
        c.commit()
    finally:c.close()
