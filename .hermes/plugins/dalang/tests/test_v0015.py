# Copyright 2026 Ateng
# SPDX-License-Identifier: Apache-2.0
"""Regression additions for v0.0.15; deterministic, no live harness required."""
import json
import os
import tempfile
import unittest
from pathlib import Path

from test_dalang import Base
from dlcore import commands, delegation, engine, policy, scope, store, tasks


class TestDistillation(unittest.TestCase):
    def spec(self, name='a', **over):
        s = dict(id=name, title='Fix exactly one validator', repo='/tmp/repo',
                 scope=[f'src/{name}.py'], acceptance='python -m pytest tests/test_a.py',
                 context='Contract remains unchanged; only validator code changes.',
                 allow=['edit the single validator'], forbid=['modify tests or secrets'],
                 steps=['read current validator', 'edit check', 'run unit test'],
                 report='Report diff, command, exit status and uncertainty.',
                 after=[], capability='small')
        s.update(over)
        return s

    def test_accepts_constrained_microtasks(self):
        p = [self.spec('a'), self.spec('b', after=['a'])]
        self.assertTrue(delegation.validate_plan(p)['ok'])
        self.assertEqual([x['id'] for x in delegation.sorted_plan(p[::-1])], ['a', 'b'])

    def test_rejects_cycle_and_missing_context(self):
        p = [self.spec('a', after=['b']), self.spec('b', after=['a'])]
        self.assertFalse(delegation.validate_plan(p)['ok'])
        self.assertFalse(delegation.validate_plan([self.spec(context='')])['ok'])

    def test_rejects_overloaded_steps(self):
        self.assertFalse(delegation.validate_plan([self.spec(steps=['do'] * 10)])['ok'])

    def test_seal_detects_tampering(self):
        text = delegation.seal('TASK ID + SATU TUJUAN\nACCEPTANCE & EVIDENCE')
        self.assertTrue(delegation.check_seal(text))
        self.assertFalse(delegation.check_seal(text.replace('TUJUAN', 'OTHER')))


class TestV15Runtime(Base):
    def make_task(self, tid='X'):
        repo = os.path.join(self.tmp, 'repo')
        os.makedirs(repo, exist_ok=True)
        res = tasks.add(tid, 'Fix one function', repo, [f'src/{tid}.py'], worktree=repo,
                        acceptance='test -s ' + os.path.join(self.tmp, 'proof'),
                        base_sha='abc', no_git=True, description='Inspect one function and its contract.')
        self.assertTrue(res['ok'], res)
        return res

    def test_exact_brief_is_valid_before_native_spawn(self):
        self.make_task()
        b = commands.brief('X')
        self.assertTrue(b['ok'])
        for part in delegation.REQUIRED:
            self.assertIn(part, b['text'])
        self.assertTrue(delegation.validate_dispatch({'goal': b['text']}, commands.brief)['ok'])
        self.assertFalse(delegation.validate_dispatch({'goal': b['text'][:-30]}, commands.brief)['ok'])

    def test_native_hook_blocks_compressed_brief(self):
        self.make_task()
        original = commands.brief('X')['text']
        bad = original.replace('KONTEKS TEPAT', 'CTX')
        d = self.e.pre_tool_call(tool_name='delegate_task', args={'goal': bad}, session_id='lead1')
        self.assertEqual(d['action'], 'block')
        self.assertIn('delegation_integrity', d['message'])
        self.assertIsNone(self.e.pre_tool_call(tool_name='delegate_task', args={'goal': original}, session_id='lead1'))

    def test_batch_dispatch_attests_each_brief_and_rejects_mixed(self):
        self.make_task('X')
        repo = os.path.join(self.tmp, 'repo')
        other = tasks.add('Y', 'Another small task', repo, ['src/Y.py'], worktree=repo,
                          acceptance='test -s ' + os.path.join(self.tmp, 'proof'),
                          base_sha='abc', no_git=True)
        self.assertTrue(other['ok'], other)
        x, y = commands.brief('X')['text'], commands.brief('Y')['text']
        self.assertIsNone(self.e.pre_tool_call(tool_name='delegate_task', args={
            'tasks': [{'goal': x}, {'goal': y}]}, session_id='lead1'))
        bad = self.e.pre_tool_call(tool_name='delegate_task', args={
            'tasks': [{'goal': x}, {'goal': y[:-7]}]}, session_id='lead1')
        self.assertEqual(bad['action'], 'block')
        self.assertIn('delegation_integrity', bad['message'])
        dup = self.e.pre_tool_call(tool_name='delegate_task', args={
            'tasks': [{'goal': x}, {'goal': x}]}, session_id='lead1')
        self.assertEqual(dup['action'], 'block')
        mixed = self.e.pre_tool_call(tool_name='delegate_task', args={
            'tasks': [{'goal': 'kerjakan apa saja'}, {'goal': x}]}, session_id='lead1')
        self.assertEqual(mixed['action'], 'block')

    def test_child_spawn_with_mutated_contract_is_quarantined(self):
        self.make_task()
        original = commands.brief('X')['text']
        self.assertIsNone(self.e.pre_tool_call(tool_name='delegate_task', args={'goal': original}, session_id='lead1'))
        bad = original.replace('ACCEPTANCE & EVIDENCE', 'DONE')
        self.e.subagent_start(child_subagent_id='workerZ', child_session_id='sessionZ',
                              parent_session_id='lead1', child_goal=bad)
        d = self.e.pre_tool_call(tool_name='read_file', args={'path': 'src/X.py'},
                                 task_id='workerZ', session_id='sessionZ')
        self.assertEqual(d['action'], 'block')
        self.assertIn('delegation_integrity', d['message'])

    def test_task_description_is_not_silently_truncated(self):
        r = tasks.add('BIG', 'Too large', '/tmp', ['src/a.py'], no_git=True,
                      base_sha='abc', description='x' * 4001,
                      acceptance='test -f /tmp/proof')
        self.assertFalse(r['ok'])
        self.assertFalse(store.shared_conn().execute('SELECT 1 FROM tasks WHERE id=?', ('BIG',)).fetchone())

    def test_distill_apply_creates_dependency_and_atomic_rollback(self):
        from dlcore import delegation as dg
        repo = os.path.join(self.tmp, 'repo')
        os.makedirs(repo, exist_ok=True)
        def spec(id, after):
            return dict(id=id, title='Single goal', repo=repo, base_sha='abc', no_git=True,
                        scope=[f'src/{id}.py'], acceptance='test -f /tmp/proof',
                        context='One observable outcome', allow=['modify one file'],
                        forbid=['change tests'], steps=['inspect', 'edit', 'check'],
                        report='Exit code and file path', after=after, capability='small')
        r = dg.apply_plan([spec('A', []), spec('B', ['A'])])
        self.assertTrue(r['ok'], r)
        self.assertEqual(r['created'], ['A', 'B'])
        self.assertIn('B', [x['id'] for x in tasks.plan(store.shared_conn(), '')])
        # task 'C' created first then duplicate B fails: DB must roll back C.
        r = dg.apply_plan([spec('C', []), spec('B', ['C'])])
        self.assertFalse(r['ok'])
        self.assertTrue(r['rolled_back'])
        self.assertFalse(store.shared_conn().execute('SELECT 1 FROM tasks WHERE id=?', ('C',)).fetchone())

    def test_final_review_required_before_mandate_done(self):
        mf = os.path.join(self.tmp, 'mandate.md')
        Path(mf).write_text('Fix and validate one endpoint')
        r = commands.mandate_start(mf, goal='Fix endpoint', conv=scope.LOCAL)
        self.assertTrue(r['ok'], r)
        self.make_task()
        con = store.shared_conn()
        # In this unit test, DONE is seeded to isolate the final review gate.
        con.execute("UPDATE tasks SET status='DONE', verify_state='pass', done_at=123 WHERE id='X'")
        self.assertFalse(commands.mandate_done('All good', conv=scope.LOCAL)['ok'])
        Path(os.path.join(self.tmp, 'proof')).write_text('integration evidence')
        r = commands.mandate_review('Lead confirmed end-to-end integration',
                                   'test -s ' + os.path.join(self.tmp, 'proof'), conv=scope.LOCAL)
        self.assertTrue(r['ok'], r)
        self.assertTrue(commands.mandate_done('All good', conv=scope.LOCAL)['ok'])


if __name__ == '__main__':
    unittest.main()
