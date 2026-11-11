import unittest
from rest_api.methods import run_state, link_state


class StateTests(unittest.TestCase):
    def test_run_state_reads_stored_status(self):
        run = lambda status, finished: run_state({'status': status, 'finished': finished})
        for status in ('running', 'failed', 'finished', 'canceled'):
            self.assertEqual(run(status, None)['state'], status)

    def test_can_cancel_until_closed(self):
        self.assertTrue(run_state({'status': 'running', 'finished': None})['can_cancel'])
        self.assertTrue(run_state({'status': 'failed', 'finished': None})['can_cancel'])
        self.assertFalse(run_state({'status': 'canceled', 'finished': '2026-01-01'})['can_cancel'])

    def test_link_state(self):
        link = lambda retrieved, failures: link_state({'retrieved': retrieved, 'failures': failures})['state']
        self.assertEqual(link(None, 0), 'queued')
        self.assertEqual(link('t', 0), 'processed')
        self.assertEqual(link('t', 2), 'failed')
        self.assertEqual(link(None, 1), 'failed')


if __name__ == '__main__':
    unittest.main()
