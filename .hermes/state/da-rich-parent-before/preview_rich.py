"""Correct existing dummy preview 23, verify returned Telegram formatting."""
import json,sys,urllib.request
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,'/home/agentops/.hermes/skills/productivity/daily-assistant/scripts')
import render_briefing as r
import da_run as d
b=Path('/home/agentops/.hermes/state/da-rich-parent-before')
notion_token=r.get_notion_token()
rows=r.query_data_source_paginated(r.DEFAULT_DATA_SOURCE_ID,notion_token,filter_payload={'property':'Status','status':{'does_not_equal':'Done'}})
tasks=[r.parse_task(p) for p in rows]
keep=[t for t in tasks if t['stack']=='Computer Vision' and (t.get('timeline_start','')[:10]=='2026-10-30' or t.get('deadline','')[:10]=='2026-10-30')]
text=('SIMULASI PAGI · Jumat, 30 Okt 2026\nSkenario: task non-Comvis Done. Notion BELUM diubah.\n\n'+r.render_briefing(keep,[],'2026-10-30')).rstrip()
class Response:
 headers={}
 def __enter__(self):return self
 def __exit__(self,*a):pass
 def read(self):return json.dumps({'ok':True,'result':{'message_id':23,'message_thread_id':6}}).encode()
payloads=[]
def fake(req,**kw):payloads.append(json.loads(req.data));return Response()
with patch('urllib.request.urlopen',side_effect=fake):
 status,ids=d.send_telegram_message('FAKE',d.DEFAULT_CHAT_ID,6,text,'http://invalid')
assert status=='sent' and len(payloads)==1
payload=payloads[0];assert any(e['type']=='bold' for e in payload.get('entities',[]))
print(json.dumps({'chars':len(text),'entities':len(payload['entities']),'types':sorted({e['type'] for e in payload['entities']})}))
if '--apply' not in sys.argv:sys.exit(0)
receipt=b/'preview-rich-receipt.json'
if receipt.exists() and '--reconcile-edit' not in sys.argv:
 print('Receipt exists, no automatic repeat:',receipt.read_text());sys.exit(0)
token=d.get_telegram_token()
def api(method,data):
 req=urllib.request.Request('https://api.telegram.org/bot'+token+'/'+method,data=json.dumps(data).encode(),headers={'Content-Type':'application/json'})
 try:
  with urllib.request.urlopen(req,timeout=25) as response:res=json.load(response)
 except Exception as e:raise RuntimeError('Telegram operation failed: '+type(e).__name__) from None
 assert res.get('ok'),'Telegram operation rejected'
 return res['result']
chat=api('getChat',{'chat_id':d.DEFAULT_CHAT_ID})
assert chat['id']==-1004421355449 and chat.get('is_forum')
assert api('getChatMemberCount',{'chat_id':d.DEFAULT_CHAT_ID})==2,'Audience changed'
assert api('getChatMember',{'chat_id':d.DEFAULT_CHAT_ID,'user_id':d.DEFAULT_OWNER_USER_ID})['status'] in ['creator','administrator','member']
if not receipt.exists():
 with receipt.open('x') as f:json.dump({'status':'ambiguous','message_id':23,'topic':6},f)
receipt.chmod(0o600)
edit={k:v for k,v in payload.items() if k not in ['message_thread_id','disable_web_page_preview']}
edit['message_id']=23
res=api('editMessageText',edit)
assert res['message_id']==23 and res['message_thread_id']==6 and res['text']==text
assert {e['type'] for e in res.get('entities',[])} >= {'bold','italic'}
def entity_key(e):return (e['type'],e['offset'],e['length'])
assert sorted(map(entity_key,res['entities'])) == sorted(map(entity_key,payload['entities'])),'Returned formatting differs'
result={'status':'edited_verified','message_id':23,'topic':6,'chars':len(res['text']),'entity_count':len(res['entities']),'types':sorted({e['type'] for e in res['entities']})}
receipt.write_text(json.dumps(result,indent=2));print(json.dumps(result))
