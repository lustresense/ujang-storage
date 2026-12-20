"""Independent parent tree UI acceptance; synthetic only, no network."""
import copy
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,'/home/agentops/.hermes/skills/productivity/daily-assistant/scripts')
import render_briefing as r

def task(i,**extra):
    return dict(id=str(i),name='Task '+str(i),status='To-do',priority='2. Medium',stack='Comvis',deadline='',timeline_start='',timeline_end='',place='')|extra

class Acceptance(unittest.TestCase):
    def setUp(self):
        p=patch('urllib.request.urlopen',side_effect=AssertionError('Unexpected network'));p.start();self.addCleanup(p.stop)
    def render(self,ts):
        return r.render_briefing(ts,[],'2026-10-29')
    def test_tree_hierarchy(self):
        s=self.render([task(1),task(2)])
        self.assertIn('└─',s);self.assertIn('├─',s);self.assertIn('Comvis',s)
    def test_urgency_beats_priority(self):
        s=self.render([task(1,name='UrgentLow',priority='3. Low',deadline='2026-10-28'),task(2,name='FutureHigh',priority='1. High',deadline='2026-11-10')])
        self.assertLess(s.index('UrgentLow'),s.index('FutureHigh'))
    def test_due_today_tomorrow_near(self):
        s=self.render([task(1,deadline='2026-10-29'),task(2,deadline='2026-10-30'),task(3,deadline='2026-10-31')])
        self.assertIn('Hari ini',s);self.assertIn('Besok',s);self.assertIn('2 hari',s)
    def test_old_plan_not_overdue(self):
        s=self.render([task(1,timeline_start='2026-09-29')])
        self.assertNotIn('Telat',s)
        self.assertNotIn('LEWAT TENGGAT',s)
        self.assertIn('Rencana',s)
    def test_priority_status(self):
        s=self.render([task(1,priority='1. High',status='In progress')])
        self.assertIn('Tinggi',s);self.assertIn('Sedang dikerjakan',s)
    def test_local_time_and_place(self):
        s=self.render([task(1,deadline='2026-10-29T02:00:00Z',place='On Site')])
        self.assertIn('09:00',s);self.assertIn('WIB',s);self.assertIn('Di lokasi',s)
        self.assertNotIn('Laptop',self.render([task(1,place='Flexible')]))
    def test_range_active_not_stale(self):
        s=self.render([task(1,timeline_start='2026-10-28',timeline_end='2026-10-31')])
        self.assertIn('28',s);self.assertIn('31',s);self.assertNotIn('rencana lama',s)
    def test_hide_historical_done(self):
        s=self.render([task(1,status='Done',name='old_done')])
        self.assertNotIn('old_done',s);self.assertNotIn('selesai hari ini',s)
    def test_limits_duplicate_deterministic(self):
        ts=[task(i,name=f'title-{i:02d}') for i in range(60)]
        s=self.render(ts+ts);self.assertIn('60 belum selesai',s);self.assertIn('+55 task lainnya',s)
        self.assertLessEqual(len(s),1400);self.assertEqual(s,self.render(list(reversed(ts))))
    def test_immutable_and_all_ids(self):
        ts=[task(i) for i in range(30)];old=copy.deepcopy(ts)
        with patch.object(r,'run_morning_query',return_value=(ts,ts)):
            text,ids=r.build_message('morning','2026-10-29','Kamis','fake','fake')
        self.assertEqual(len(ids),30);self.assertEqual(ts,old)
    def test_no_false_dependency_or_completion(self):
        s=self.render([task(1)])
        self.assertNotIn('Nunggu konfirmasi',s);self.assertNotIn('selesai hari ini',s)
    def test_adversarial_fields_budget(self):
        ts=[task(i,name='name\n'*500,stack='stack\n'*500,place='site\n'*1000,deadline='invalid') for i in range(20)]
        s=self.render(ts)
        self.assertLessEqual(len(s),1400)
        self.assertNotIn('name\nname',s)
    def test_past_year_explicit(self):
        s=self.render([task(1,deadline='2025-12-31')])
        self.assertIn('2025',s)
    def test_invalid_date_graceful(self):
        s=r.render_briefing([task(1,deadline='2026-10-30')],[],'invalid')
        self.assertIn('tanggal perlu diperiksa',s)
    def test_empty_evening(self):
        s=r.render_evening_review([],[],[],'2026-10-29')
        self.assertIn('Tidak ada',s);self.assertLessEqual(len(s),1400)

if __name__=='__main__':unittest.main(verbosity=2)
