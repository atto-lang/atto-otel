"""Host-only acceptance model for optional diagnostic probes, not a runtime/exporter."""
from dataclasses import dataclass, replace
from itertools import product
import unittest


@dataclass(frozen=True)
class State:
    enabled: bool = False
    next_id: int = 1
    live: tuple = ()
    queue: tuple = ()
    dropped: int = 0


CAP = 2
MAX_ID = 3
MAX_DROPS = 3


def step(s, action):
    """Single-owner abstract transitions; IDs never recycle within an instance."""
    op, arg = action
    if op == 'policy':
        return replace(s, enabled=bool(arg))
    if op == 'begin':
        if not s.enabled:
            return s
        if len(s.live) == CAP or s.next_id > MAX_ID:
            return replace(s, dropped=min(MAX_DROPS, s.dropped + 1))
        return replace(s, next_id=s.next_id + 1,
                       live=s.live + (s.next_id,))
    if op in ('finish', 'cancel'):
        if arg not in s.live:
            return s
        closed = replace(s, live=tuple(i for i in s.live if i != arg))
        if len(s.queue) == CAP:
            return replace(closed, dropped=min(MAX_DROPS, s.dropped + 1))
        return replace(closed, queue=s.queue + ((arg, op),))
    if op == 'drain':
        return replace(s, queue=s.queue[1:])
    raise ValueError('unknown action')


ACTIONS = (('policy', 0), ('policy', 1), ('begin', 0), ('drain', 0)) + tuple(
    (op, i) for op, i in product(('finish', 'cancel'), range(1, MAX_ID + 1)))


class OptionalTraceLifecycle(unittest.TestCase):
    def test_policy_snapshot(self):
        s = step(step(State(), ('policy', 1)), ('begin', 0))
        s = step(s, ('policy', 0))
        self.assertEqual(step(s, ('begin', 0)), s)
        s = step(s, ('cancel', 1))
        self.assertEqual(s.queue, ((1, 'cancel'),))
        self.assertEqual(step(s, ('finish', 1)), s)

    def test_full_queue_closes_optional_span(self):
        s = step(State(), ('policy', 1))
        for i in (1, 2):
            s = step(step(s, ('begin', 0)), ('finish', i))
        s = step(s, ('begin', 0))
        s = step(s, ('finish', 3))
        self.assertEqual((s.live, s.queue, s.dropped),
                         ((), ((1, 'finish'), (2, 'finish')), 1))
        self.assertEqual(step(s, ('cancel', 3)), s)
        for _ in range(10):
            s = step(s, ('begin', 0))
        self.assertEqual(s.dropped, MAX_DROPS)
        self.assertEqual(s.next_id, MAX_ID + 1)

    def test_reachable_state_closure(self):
        seen = {State()}
        frontier = [State()]
        edges = 0
        while frontier:
            s = frontier.pop()
            for action in ACTIONS:
                t = step(s, action)
                edges += 1
                self.assertLessEqual(len(t.live), CAP)
                self.assertLessEqual(len(t.queue), CAP)
                self.assertTrue(s.next_id <= t.next_id <= MAX_ID + 1)
                self.assertTrue(s.dropped <= t.dropped <= MAX_DROPS)
                ids = t.live + tuple(i for i, _ in t.queue)
                self.assertEqual(len(ids), len(set(ids)))
                self.assertTrue(all(1 <= i < t.next_id for i in ids))
                op, arg = action
                if op in ('finish', 'cancel') and arg in s.live:
                    self.assertNotIn(arg, t.live)
                    self.assertEqual(step(t, action), t)
                    if len(s.queue) == CAP:
                        self.assertEqual(t.queue, s.queue)
                        self.assertEqual(t.dropped, min(MAX_DROPS, s.dropped + 1))
                    else:
                        self.assertEqual(t.queue, s.queue + ((arg, op),))
                if op in ('finish', 'cancel') and arg not in s.live:
                    self.assertEqual(t, s)
                if op == 'begin' and not s.enabled:
                    self.assertEqual(t, s)
                if op == 'policy':
                    self.assertEqual(t, replace(s, enabled=bool(arg)))
                if t not in seen:
                    seen.add(t)
                    frontier.append(t)
        print(f'reachable states={len(seen)} transitions={edges}')
        self.assertGreater(len(seen), 100)


if __name__ == '__main__':
    unittest.main()
