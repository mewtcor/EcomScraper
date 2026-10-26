import json
import logging
import unittest

from tornado.testing import AsyncHTTPTestCase

from main import EcomScraperApplication
from scraper.logger import RecentLogHandler


class TerminalLogsTests(AsyncHTTPTestCase):
    def get_app(self):
        return EcomScraperApplication()

    def test_authenticated_view_shows_bounded_terminal_output(self):
        home = self.fetch('/')
        cookie = '; '.join(item.split(';', 1)[0] for item in home.headers.get_list('Set-Cookie'))
        logging.warning('terminal-log-api-check')
        response = self.fetch('/api/v1/terminal-logs/', headers={'Cookie': cookie})
        self.assertEqual(response.code, 200)
        lines = json.loads(response.body)['data']
        self.assertTrue(any('terminal-log-api-check' in line for line in lines))
        self.assertLessEqual(len(lines), 200)

class RecentLogHandlerTests(unittest.TestCase):
    def test_handler_keeps_only_recent_lines(self):
        handler = RecentLogHandler()
        for index in range(501):
            handler.handle(logging.LogRecord('test', logging.INFO, __file__, 1, 'line %s', (index,), None))
        self.assertEqual(len(handler.lines), 500)
        self.assertIn('line 1', handler.lines[0])
        self.assertIn('line 500', handler.lines[-1])
