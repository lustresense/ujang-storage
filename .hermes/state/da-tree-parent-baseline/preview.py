"""One explicitly authorized UI sample, isolated receipt, no routine ledger mutation."""
import json,sys,urllib.request,os
from pathlib import Path
sys.path.insert(0,'/home/agentops/.hermes/skills/productivity/daily-assistant/scripts')
import render_briefing as r
import da_run as d
b=Path('/home/agentops/.hermes/state/da-tree-parent-baseline')
ts=json.loads((b/'dummy.json').read_text())
text='SIMULASI UI TREE · DATA DUMMY\n\n'+r.render_briefing(ts,[],'2026-10-29')
assert '└─' in text and len(text)<1600 and 'DONE HISTORIS' not in text
(b/'preview.txt').write_text(text)
print(text)
if '--send' in sys.argv:
    receipt=b/'telegram-receipt.json'
    if receipt.exists():
        print('Receipt already exists; no resend:',receipt.read_text());sys.exit(0)
    token=d.get_telegram_token()
    def api(method,payload):
        req=urllib.request.Request('https://api.telegram.org/bot'+token+'/'+method,data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
        result=json.load(urllib.request.urlopen(req,timeout=25))
        assert result.get('ok'),method+' failed'
        return result['result']
    chat=api('getChat',{'chat_id':d.DEFAULT_CHAT_ID})
    assert chat['id']==-1004421355449 and chat.get('is_forum') and chat.get('title')=='Ujang Daily'
    assert api('getChatMemberCount',{'chat_id':d.DEFAULT_CHAT_ID})==2,'Audience changed'
    assert api('getChatMember',{'chat_id':d.DEFAULT_CHAT_ID,'user_id':d.DEFAULT_OWNER_USER_ID})['status'] in ['creator','administrator','member']
    with receipt.open('x') as f:json.dump({'status':'ambiguous','topic':6},f)
    receipt.chmod(0o600)
    status,ids=d.send_telegram_message(token,d.DEFAULT_CHAT_ID,6,text,d.DEFAULT_TELEGRAM_API_BASE)
    receipt.write_text(json.dumps({'status':status,'topic':6,'message_ids':ids}))
    assert status=='sent','Delivery uncertain; do not retry'
    print('DELIVERY',receipt.read_text())
