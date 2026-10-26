import os
import json
import runpy
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch, MagicMock


class HttpRuntimeTests(unittest.TestCase):
    def test_dispatcher_interval_uses_environment_and_validates_it(self):
        config_path = Path(__file__).parents[1] / 'scraper/config.py'
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(runpy.run_path(str(config_path))['DISPATCHER_RUN_INTERVAL'], 10)
        with patch.dict(os.environ, {'DISPATCHER_RUN_INTERVAL': '30'}):
            self.assertEqual(runpy.run_path(str(config_path))['DISPATCHER_RUN_INTERVAL'], 30)
        with patch.dict(os.environ, {'DISPATCHER_RUN_INTERVAL': '0'}):
            self.assertEqual(runpy.run_path(str(config_path))['DISPATCHER_RUN_INTERVAL'], 0)
        with patch.dict(os.environ, {'DISPATCHER_RUN_INTERVAL': 'invalid'}):
            with self.assertRaisesRegex(ValueError, 'DISPATCHER_RUN_INTERVAL'):
                runpy.run_path(str(config_path))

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

    def test_response_log_does_not_include_set_cookie(self):
        import requests
        from scraper.http_tools import HttpTools
        response = requests.Response()
        response.status_code = 200
        response._content = b'<html></html>'
        response.headers['Set-Cookie'] = 'session=private'
        response.headers['Content-Type'] = 'text/html'
        with patch('scraper.http_tools.requests.get', return_value=response):
            _, response_info, _ = HttpTools().get_page_html('https://example.com')
        self.assertIn('Content-Type', response_info)
        self.assertNotIn('private', response_info)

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

    def test_dispatcher_stores_existing_variant_images_on_product(self):
        from scraper import dispatcher
        variant = SimpleNamespace(option_type='S', product_code='SKU-1', additional='{}',
                                  name='', images=['https://example.com/one.jpg', 'https://example.com/two.jpg'])
        another = SimpleNamespace(option_type='S', product_code='SKU-2', additional='{}',
                                  name='', images=['https://example.com/one.jpg'])
        product = SimpleNamespace(name='Example', description='', category1='A', category2='',
                                  category3='', supplier_name='Supplier', url='https://example.com/item',
                                  variants=[variant, another], additional={'manual': 'https://example.com/manual.pdf'})
        cursor = MagicMock()
        cursor.fetchone.side_effect = [{'product_work_id': 1}, {'product_variant_work_id': 2},
                                       {'product_variant_work_id': 3}]
        with patch.object(dispatcher, 'cur', cursor, create=True):
            dispatcher.add_product_database(product, 1, 1, 'Supplier')
        args = cursor.execute.call_args_list[0].args[1]
        self.assertEqual(json.loads(args[7]), variant.images)
        self.assertEqual(json.loads(args[8]), product.additional)
        self.assertFalse(any('t_variant_images_work' in call.args[0]
                             for call in cursor.execute.call_args_list))


if __name__ == '__main__':
    unittest.main()
