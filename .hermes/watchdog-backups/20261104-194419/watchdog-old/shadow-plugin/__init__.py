"""Experimental shadow-only callbacks. Not installed in production."""
import time
from shadow_rules import evaluate

def make_pre(lookup,record):
 def callback(tool_name='',args=None,task_id='',session_id='',**kw):
  try:
   lease=lookup(task_id,session_id)
   if not lease:return None
   verdict=evaluate(tool_name,args or {},lease)
   if verdict:record({'kind':'tool_blocked','lease_id':lease['lease_id'],'tool':tool_name,'rule':verdict['rule'],'shadow':True,'ts':time.time()})
  except Exception:
   return None
  return None
 return callback

def register(ctx):
 from shadow_runtime import lookup,record
 ctx.register_hook('pre_tool_call',make_pre(lookup,record))
