import unittest
from unittest.mock import patch, MagicMock


class HttpRuntimeTests(unittest.TestCase):
    def test_static_scrape_does_not_start_browser(self):
        from scraper.http_tools import HttpTools
        with patch('scraper.http_tools.DynamicScraper') as browser:
            HttpTools()
            browser.assert_not_called()

    def test_utf8_html_without_http_charset(self):
        import requests
        from scraper.http_tools import HttpTools
        response = requests.Response()
        response.status_code = 200
        response._content = '<html><meta charset="utf-8"><p>£52.29</p></html>'.encode('utf-8')
        response.encoding = 'ISO-8859-1'
        with patch('scraper.http_tools.requests.get', return_value=response):
            html, _, _ = HttpTools().get_page_html('https://example.com')
        self.assertIn('£52.29', html)
        self.assertNotIn('Â', html)

    def test_failed_merge_does_not_finish_run(self):
        from scraper import dispatcher
        cursor = MagicMock()
        cursor.fetchall.side_effect = [[], [], [dict(run_id=1, website_id=1,
                                                   website_name='demo', scrape_interval=0)]]
        with patch.object(dispatcher, 'db_init'), \
             patch.object(dispatcher, 'cur', cursor, create=True), \
             patch.object(dispatcher, 'conn', MagicMock(), create=True), \
             patch.object(dispatcher, 'aconn', MagicMock(), create=True), \
             patch.object(dispatcher, 'wait_select'), \
             patch.object(dispatcher, 'fill_links_and_scrape_result', return_value=False), \
             patch.object(dispatcher, 'set_run_finished') as finished:
            with self.assertRaises(RuntimeError):
                dispatcher.run_dispatcher(None, 1)
            finished.assert_not_called()


if __name__ == '__main__':
    unittest.main()
