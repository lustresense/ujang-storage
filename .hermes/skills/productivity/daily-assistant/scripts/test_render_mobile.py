"""Renderer invariants. Synthetic data only; all network calls forbidden."""
import copy
import re
import unittest
from unittest.mock import patch
import render_briefing as rb


def task(i, **kw):
    return dict(id=str(i), name=f'Task {i}', status='To-do', priority='2. Medium', stack='Computer Vision', deadline='', timeline_start='', timeline_end='', **{}) | kw


class TestRenderMobile(unittest.TestCase):
    def setUp(self):
        rb.MAX_ACTIVE_TASKS = 5
        rb.MAX_CHAR_BUDGET = 1400
        p = patch('urllib.request.urlopen', side_effect=AssertionError('Network forbidden'))
        p.start()
        self.addCleanup(p.stop)

    def test_indonesian_heading(self):
        s = rb.render_briefing([task(1)], [], '2026-10-27')
        self.assertIn('Agenda · Selasa, 27 Okt 2026', s)

    def test_done_hidden_both(self):
        d = task(1, name='Historical Done name', status='Done')
        for s in [rb.render_briefing([d], [], '2026-10-27'), rb.render_evening_review([d], [], [], '2026-10-27')]:
            self.assertNotIn(d['name'], s)
            self.assertIn('0 belum selesai', s)
            self.assertNotIn('Tidak ada aktivitas hari ini', s)

    def test_overflow_both(self):
        ts = [task(i) for i in range(60)]
        for s in [rb.render_briefing(ts, [], '2026-10-27'), rb.render_evening_review([], [], ts, '2026-10-27')]:
            self.assertEqual(len(re.findall(r'[├└]─ Task ', s)), 5)
            self.assertIn('+55 task lainnya', s)
            self.assertIn('60 belum selesai', s)
            self.assertLessEqual(len(s), 1400)

    def test_long_fields_and_whitespace(self):
        t = task(1, name=('Long\n\t' * 80), stack='Stack\n' * 90)
        s = rb.format_task_line(t)
        lines = s.splitlines()
        self.assertEqual(len(lines), 2)
        self.assertLessEqual(len(lines[0][2:]), 100)
        self.assertLessEqual(len(lines[1].strip()), 35)
        for mode in [False, True]:
            self.assertLessEqual(len(rb._render_mobile([t | {'id': str(i)} for i in range(100)], '2026-10-27', mode)), 1400)

    def test_deadline_plan_distinct_localized(self):
        s = rb.format_task_line(task(1, deadline='2026-10-30', timeline_start='2026-10-25'))
        self.assertIn('Tenggat 30 Okt', s)
        self.assertIn('Rencana 25 Okt', s)
        self.assertNotIn('2026-10-', s)

    def test_evening_asks_tomorrow_plan_and_time(self):
        s = rb.render_evening_review([], [], [task(1)], '2026-10-27')
        self.assertIn('Besok mau ngerjain apa?', s)
        self.assertIn('jam rencana', s)
        self.assertIn('deadline kalau ada', s)

    def test_old_plan_not_hard_deadline(self):
        s = rb.render_evening_review([], [], [task(1, timeline_start='2026-09-29')], '2026-10-27')
        self.assertIn('1 task memakai rencana lama', s)
        self.assertNotIn('melewati tenggat', s)
        self.assertNotIn('To-Do Today', s)

    def test_active_plan_range_not_stale(self):
        t = task(1, timeline_start='2026-10-01', timeline_end='2026-10-30')
        self.assertNotIn('rencana lama', rb.render_briefing([t], [], '2026-10-27'))

    def test_hard_deadline_late(self):
        s = rb.render_briefing([task(1, deadline='2026-10-26')], [], '2026-10-27')
        self.assertIn('1 task melewati tenggat', s)

    def test_dedup_with_and_without_ids(self):
        t = task(1)
        u = task('', name='No ID')
        s = rb.render_briefing([t, u], [t.copy(), u.copy()], '2026-10-27')
        self.assertEqual(len(re.findall(r'[├└]─ (?:Task 1|No ID)', s)), 2)
        self.assertIn('2 belum selesai', s)

    def test_order_priority_then_dates_then_name(self):
        ts = [task(1, name='Low', priority='3. Low'), task(2, name='High', priority='1. High', stack='ZZZ'), task(3, name='Medium')]
        s = rb.render_briefing(ts, [], '2026-10-27')
        self.assertLess(s.index('─ High'), s.index('─ Medium'))
        self.assertLess(s.index('─ Medium'), s.index('─ Low'))
        self.assertEqual(s, rb.render_briefing(list(reversed(ts)), [], '2026-10-27'))

    def test_full_ids_unchanged_when_truncated(self):
        ts = [task(i) for i in range(30)]
        with patch.object(rb, 'run_morning_query', return_value=(ts, [ts[0]])):
            text, ids = rb.build_message('morning', '2026-10-27', 'Selasa', 'fake', 'fake')
        self.assertEqual(ids, [str(i) for i in range(30)])
        self.assertEqual(len(re.findall(r'[├└]─ Task ', text)), 5)
        done = task('done', status='Done')
        with patch.object(rb, 'run_evening_query', return_value=([done], [], ts)):
            text, ids = rb.build_message('evening', '2026-10-27', 'Selasa', 'fake', 'fake')
        self.assertEqual(len(ids), 31)
        self.assertNotIn('• Task done', text)

    def test_inputs_immutable(self):
        ts = [task(i) for i in range(8)]
        old = copy.deepcopy(ts)
        rb.render_briefing(ts, ts, '2026-10-27')
        rb.render_evening_review([], ts, ts, '2026-10-27')
        self.assertEqual(ts, old)

    def test_timestamp_wib(self):
        t = task(1, timeline_start='2026-10-26T20:00:00Z')
        s = rb.render_briefing([t], [], '2026-10-27')
        self.assertIn('Rencana 27 Okt', s)
        self.assertNotIn('rencana lama', s)
        self.assertEqual(rb.get_wib_today('2026-10-26'), ('2026-10-26', 'Senin'))

    def test_unknown_stack_and_empty(self):
        s = rb.render_evening_review([], [], [task(1, stack='New Stack')], '2026-10-27')
        self.assertIn('New Stack', s)
        self.assertIn('Gimana progresnya hari ini?', s)
        self.assertIn('Tidak ada tugas aktif', rb.render_evening_review([], [], [], '2026-10-27'))

    def test_running_count_and_duplicate(self):
        t = task(1, status='In progress')
        s = rb.render_evening_review([], [t], [t, task(2)], '2026-10-27')
        self.assertIn('2 belum selesai · 1 sedang dikerjakan', s)

    def test_future_plan_not_stale(self):
        s = rb.render_briefing([task(1, timeline_start='2026-12-01')], [], '2026-10-27')
        self.assertNotIn('rencana lama', s)


if __name__ == '__main__':
    unittest.main()
