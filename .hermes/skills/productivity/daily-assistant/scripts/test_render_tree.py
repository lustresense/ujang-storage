"""Renderer tree invariants. Synthetic data only; all network calls forbidden."""
import copy
import unittest
from unittest.mock import patch
import render_briefing as rb


def task(i, **kw):
    base = {
        'id': str(i),
        'name': f'Task {i}',
        'status': 'To-do',
        'priority': '2. Medium',
        'stack': 'Computer Vision',
        'deadline': '',
        'timeline_start': '',
        'timeline_end': '',
        'place': 'Flexible',
    }
    base.update(kw)
    return base


class TestRenderTree(unittest.TestCase):
    def setUp(self):
        rb.MAX_ACTIVE_TASKS = 5
        rb.MAX_CHAR_BUDGET = 1400
        p = patch('urllib.request.urlopen', side_effect=AssertionError('Network forbidden'))
        p.start()
        self.addCleanup(p.stop)

    def test_tree_groups_order(self):
        """Tree groups appear in urgency order: late, today, upcoming<=3d, active/planned, old, future/backlog"""
        today = '2026-10-27'
        ts = [
            task(1, name='Future', deadline='2026-11-15', stack='Personal'),
            task(2, name='Late', deadline='2026-10-25', stack='Computer Vision'),
            task(3, name='Today', deadline='2026-10-27', stack='MPP Gen AI'),
            task(4, name='Upcoming', deadline='2026-10-29', stack='Research Team'),
            task(5, name='Active', timeline_start='2026-10-25', timeline_end='2026-10-31', stack='Fovene'),
            task(6, name='OldPlan', timeline_start='2026-09-20', timeline_end='2026-09-25', stack='Final Task'),
        ]
        s = rb._render_tree(ts, today, False)
        # Check group order by finding group headers
        idx_late = s.index('LEWAT TENGGAT')
        idx_today = s.index('AGENDA HARI INI')
        idx_upcoming = s.index('MENDEKATI')
        idx_active = s.index('SEDANG JALAN / RENCANA AKTIF')
        idx_old = s.index('RENCANA LAMA')
        later = rb._render_tree([ts[0]], today, False)
        self.assertIn('NANTI / TANPA TANGGAL', later)
        self.assertIn('+1 task lainnya', s)
        self.assertLess(idx_late, idx_today)
        self.assertLess(idx_today, idx_upcoming)
        self.assertLess(idx_upcoming, idx_active)
        self.assertLess(idx_active, idx_old)
        self.assertNotIn('└─ Future', s)

    def test_tree_branches_unicode(self):
        """Tree uses proper branch characters ├─/└─/│"""
        today = '2026-10-27'
        ts = [task(1, name='A', deadline='2026-10-27'), task(2, name='B', deadline='2026-10-27')]
        s = rb._render_tree(ts, today, False)
        self.assertIn('├─', s)
        self.assertIn('└─', s)
        # Vertical connector should exist for non-last items in group
        self.assertIn('│', s)

    def test_priority_within_group(self):
        """Within each group, tasks sorted by priority (High > Medium > Low)"""
        today = '2026-10-27'
        ts = [
            task(1, name='Low', priority='3. Low', deadline='2026-10-27'),
            task(2, name='High', priority='1. High', deadline='2026-10-27'),
            task(3, name='Medium', priority='2. Medium', deadline='2026-10-27'),
        ]
        s = rb._render_tree(ts, today, False)
        # High should appear before Medium, Medium before Low within Hari ini group
        idx_high = s.index('High')
        idx_med = s.index('Medium')
        idx_low = s.index('Low')
        self.assertLess(idx_high, idx_med)
        self.assertLess(idx_med, idx_low)

    def test_priority_labels_indonesian(self):
        """Priority shows Tinggi/Sedang/Rendah in Indonesian"""
        today = '2026-10-27'
        ts = [
            task(1, name='High', priority='1. High'),
            task(2, name='Med', priority='2. Medium'),
            task(3, name='Low', priority='3. Low'),
        ]
        s = rb._render_tree(ts, today, False)
        self.assertIn('Tinggi', s)
        self.assertIn('Sedang', s)
        self.assertIn('Rendah', s)

    def test_in_progress_shows_sedang_dikerjakan(self):
        """In progress tasks show 'Sedang dikerjakan'"""
        today = '2026-10-27'
        ts = [task(1, name='Working', status='In progress', priority='2. Medium')]
        s = rb._render_tree(ts, today, False)
        self.assertIn('Sedang dikerjakan', s)

    def test_deadline_relative_labels(self):
        """Deadline shows Hari ini/Besok/N hari lagi/Telat N hari"""
        today = '2026-10-27'
        ts = [
            task(1, name='Today', deadline='2026-10-27'),
            task(2, name='Tomorrow', deadline='2026-10-28'),
            task(3, name='TwoDays', deadline='2026-10-29'),
            task(4, name='Late', deadline='2026-10-25'),
        ]
        s = rb._render_tree(ts, today, False)
        self.assertIn('Hari ini', s)
        self.assertIn('Besok', s)
        self.assertIn('2 hari lagi', s)
        self.assertIn('Telat 2 hari', s)

    def test_timeline_shows_rencana_with_range(self):
        """Timeline shows as Rencana with date range when both start and end exist"""
        today = '2026-10-27'
        ts = [
            task(1, name='Range', timeline_start='2026-10-25', timeline_end='2026-10-30'),
            task(2, name='Single', timeline_start='2026-10-27'),
        ]
        s = rb._render_tree(ts, today, False)
        self.assertIn('Rencana 25 Okt – 30 Okt', s)
        self.assertIn('Rencana 27 Okt', s)

    def test_timestamp_shows_hhmm_wib(self):
        """Real timestamp (with time) shows HH:MM WIB"""
        today = '2026-10-27'
        ts = [task(1, name='WithTime', timeline_start='2026-10-27T14:30:00Z')]
        s = rb._render_tree(ts, today, False)
        # Should convert UTC 14:30 to WIB 21:30
        self.assertIn('21:30 WIB', s)

    def test_on_site_shows_di_lokasi(self):
        """Place 'On Site' shows as 'Di lokasi'"""
        today = '2026-10-27'
        ts = [task(1, name='OnSite', place='On Site')]
        s = rb._render_tree(ts, today, False)
        self.assertIn('Di lokasi', s)

    def test_flexible_not_infer_laptop(self):
        """Flexible place does not infer laptop/device"""
        today = '2026-10-27'
        ts = [task(1, name='Flex', place='Flexible')]
        s = rb._render_tree(ts, today, False)
        self.assertNotIn('Di lokasi', s)
        self.assertNotIn('laptop', s.lower())

    def test_deadline_only_not_appointment(self):
        """Deadline only does not claim scheduled appointment"""
        today = '2026-10-27'
        ts = [task(1, name='OnlyDeadline', deadline='2026-10-28', timeline_start='')]
        s = rb._render_tree(ts, today, False)
        # Should show Tenggat (deadline) not Rencana (scheduled)
        self.assertIn('Tenggat', s)
        self.assertNotIn('Rencana', s)

    def test_max5_tasks_plus_overflow(self):
        """Max 5 tasks visible, overflow count accurate"""
        today = '2026-10-27'
        ts = [task(i, name=f'Task{i}', deadline='2026-10-27') for i in range(12)]
        s = rb._render_tree(ts, today, False)
        # Count tree task lines (├─/└─)
        task_lines = [l for l in s.split('\n') if '─ Task' in l]
        self.assertEqual(len(task_lines), 5)
        self.assertIn('+7 task lainnya', s)
        self.assertLessEqual(len(s), 1400)

    def test_done_hidden(self):
        """Historical Done tasks hidden"""
        today = '2026-10-27'
        ts = [task(1, name='DoneTask', status='Done')]
        s = rb._render_tree(ts, today, False)
        self.assertNotIn('DoneTask', s)
        self.assertIn('0 belum selesai', s)

    def test_unknown_stack_retained(self):
        """Unknown stack retained in display"""
        today = '2026-10-27'
        ts = [task(1, name='UnknownStack', stack='NewUnknownStack')]
        s = rb._render_tree(ts, today, False)
        self.assertIn('NewUnknownStack', s)

    def test_deterministic_output(self):
        """Same input produces same output"""
        today = '2026-10-27'
        ts = [task(i, name=f'Task{i}', deadline='2026-10-27') for i in range(3)]
        s1 = rb._render_tree(ts, today, False)
        s2 = rb._render_tree(list(reversed(ts)), today, False)
        self.assertEqual(s1, s2)

    def test_format_task_line_preserved(self):
        """format_task_line signature preserved for backward compatibility"""
        t = task(1, name='Test', stack='CV', deadline='2026-10-30', timeline_start='2026-10-25')
        line = rb.format_task_line(t)
        self.assertIn('• Test', line)
        self.assertIn('CV', line)
        self.assertIn('Tenggat 30 Okt', line)
        self.assertIn('Rencana 25 Okt', line)

    def test_render_mobile_signature_unchanged(self):
        """_render_mobile signature and behavior unchanged for old tests"""
        ts = [task(1)]
        s = rb._render_mobile(ts, '2026-10-27', False)
        self.assertIn('Agenda · Selasa, 27 Okt 2026', s)
        self.assertIn('└─ Task 1', s)


if __name__ == '__main__':
    unittest.main()