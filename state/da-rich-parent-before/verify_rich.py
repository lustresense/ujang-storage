"""Independent acceptance: exercise actual delivery payload, no network."""
import sys,json,unittest,copy
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,'/home/agentops/.hermes/skills/productivity/daily-assistant/scripts')
import render_briefing as r
import da_run as d
class Response:
    headers={}
    def __enter__(self):return self
    def __exit__(self,*a):pass
    def read(self):return json.dumps({'ok':True,'result':{'message_id':1,'message_thread_id':6}}).encode()
def collect(text):
    payloads=[]
    def fake(req,**kw):
        payloads.append(json.loads(req.data));return Response()
    with patch('urllib.request.urlopen',side_effect=fake):
        status,ids=d.send_telegram_message('FAKE','-1',6,text,'http://invalid')
    assert status=='sent'
    return payloads
def extract(text,e):
    raw=text.encode('utf-16-le')
    return raw[e['offset']*2:(e['offset']+e['length'])*2].decode('utf-16-le')
class Acceptance(unittest.TestCase):
    def task(self,**kw):
        return dict(id='1',name='Laprak 😎 <CV> & _vision_',stack='Computer Vision',status='In progress',priority='1. High',deadline='2026-10-30',timeline_start='2026-10-29',timeline_end='',place='On Site')|kw
    def render(self):return r.render_briefing([self.task()],[],'2026-10-29')
    def test_actual_bold_payload(self):
        p=collect(self.render())[0];entities=p.get('entities',[])
        bold=[extract(p['text'],e) for e in entities if e['type']=='bold']
        self.assertTrue(any('Agenda' in s for s in bold))
        self.assertTrue(any('MENDEKATI' in s for s in bold))
        self.assertTrue(any('Laprak' in s for s in bold))
        self.assertNotIn('**',p['text']);self.assertNotIn('parse_mode',p)
    def test_utf16_literal_names(self):
        p=collect(self.render())[0]
        self.assertIn('<CV> & _vision_',p['text'])
        for e in p['entities']:self.assertTrue(extract(p['text'],e))
        names=[extract(p['text'],e) for e in p['entities'] if e['type']=='bold']
        self.assertIn(self.task()['name'],names)
    def test_meta_separate_lines(self):
        text=self.render()
        for line in text.splitlines():
            self.assertFalse('Prioritas' in line and 'Tenggat' in line)
            self.assertFalse('Tenggat' in line and 'Rencana' in line)
        self.assertTrue(any(e['type']=='italic' for e in collect(text)[0].get('entities',[])))
    def test_empty_and_unformatted_payload(self):
        p=collect('Plain synthetic text <x> & _y_')[0]
        self.assertFalse(p.get('entities'))
        empty=r.render_briefing([],[],'2026-10-29')
        self.assertTrue(collect(empty)[0].get('entities'))
    def test_utf16_bold_exact_with_emoji_prefix(self):
        text='😎 TEST\n\n'+self.render()
        p=collect(text)[0]
        bold=[extract(text,e) for e in p.get('entities',[]) if e['type']=='bold']
        self.assertIn(self.task()['name'],bold)
    def test_per_chunk_offsets(self):
        for p in collect((self.render()+'\n')*9):
            for e in p.get('entities',[]):
                self.assertLessEqual(e['offset']+e['length'],len(p['text'].encode('utf-16-le'))//2)
                self.assertTrue(extract(p['text'],e))
    def test_budget_and_ids(self):
        tasks=[self.task(id=str(i),name='Task '+str(i)) for i in range(9)]
        before=copy.deepcopy(tasks);text=r.render_briefing(tasks,[],'2026-10-29')
        self.assertLessEqual(len(text),1400);self.assertEqual(tasks,before)
        self.assertIn('+4 task lainnya',text)
if __name__=='__main__':unittest.main(verbosity=2)
