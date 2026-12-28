"""Bounded watchdog callbacks. No network/subprocess; threads cannot be killed.
Callbacks must be pure decision producers. Apply writes only on host after call
returns. At capacity, do not enqueue; critical guards deny, observers fail open.
"""
import threading
import time
from queue import Queue, Empty

CRITICAL = frozenset(('revoked-lease', 'hold_dispatch_block', 'second_orch_block'))

class DeadlineGuard:
    def __init__(self, timeout=2.0, max_running=4, record=None):
        self.timeout = max(.001, min(float(timeout), 2.0))
        self._slots = threading.BoundedSemaphore(max_running)
        self._lock = threading.Lock()
        self._running = 0
        self.record = record
        self._records = Queue(maxsize=128)
        self.dropped_records = 0
        if record:
            threading.Thread(target=self._record_loop, name='watchdog-hook-events', daemon=True).start()

    def _record_loop(self):
        while True:
            item = self._records.get()
            try:
                self.record(item)
            except Exception:
                self.dropped_records += 1
            finally:
                self._records.task_done()

    def flush(self, timeout=.5):
        until = time.monotonic() + timeout
        while self._records.unfinished_tasks and time.monotonic() < until:
            time.sleep(.001)
        return not self._records.unfinished_tasks

    @property
    def running(self):
        with self._lock:
            return self._running

    def _record(self, kind, **detail):
        if self.record:
            try:
                self._records.put_nowait(dict(kind=kind, **detail))
            except Exception:
                pass

    def _expired(self, rule, reason):
        self._record('hook_deadline', rule=rule, reason=reason, timeout=self.timeout)
        if rule in CRITICAL:
            return {'action': 'block', 'message': 'Watchdog deadline: %s, fail-closed' % rule}
        return None

    def call(self, fn, critical_rule=None):
        if not self._slots.acquire(blocking=False):
            return self._expired(critical_rule, 'capacity')
        box = Queue(maxsize=1)
        def work():
            try:
                try:
                    value = (True, fn())
                except BaseException as exc:
                    value = (False, type(exc).__name__)
                box.put_nowait(value)
            finally:
                with self._lock:
                    self._running -= 1
                self._slots.release()
        with self._lock:
            self._running += 1
        worker = threading.Thread(target=work, name='watchdog-bounded-hook', daemon=True)
        try:
            worker.start()
        except Exception:
            with self._lock:
                self._running -= 1
            self._slots.release()
            return self._expired(critical_rule, 'thread_start')
        try:
            ok, value = box.get(timeout=self.timeout)
        except Empty:
            return self._expired(critical_rule, 'timeout')
        if not ok:
            self._record('hook_error', error=value, rule=critical_rule)
            return None
        return value
