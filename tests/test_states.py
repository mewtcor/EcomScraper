import unittest
from rest_api.methods import run_state, link_state


class StateTests(unittest.TestCase):
    def test_run_state(self):
        run = lambda finished, failure: run_state({'finished': finished, 'failure': failure})
        self.assertEqual(run(None, None)['state'], 'running')
        self.assertEqual(run(None, 'Too many failures')['state'], 'needs_attention')
        self.assertEqual(run('2026-01-01', None)['state'], 'finished')
        self.assertEqual(run('2026-01-01', 'canceled')['state'], 'finished')
        self.assertTrue(run(None, None)['can_cancel'])
        self.assertFalse(run('2026-01-01', None)['can_cancel'])

    def test_link_state(self):
        link = lambda retrieved, failures: link_state({'retrieved': retrieved, 'failures': failures})['state']
        self.assertEqual(link(None, 0), 'queued')
        self.assertEqual(link('t', 0), 'processed')
        self.assertEqual(link('t', 2), 'failed')
        self.assertEqual(link(None, 1), 'failed')


if __name__ == '__main__':
    unittest.main()
