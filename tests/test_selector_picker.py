import socket
import json
import unittest
from unittest.mock import MagicMock, patch
from tornado.testing import AsyncHTTPTestCase

from scraper.selector_picker import preview_xpath, validate_page_url
from scraper.products_extractor import start_extract
from scraper.links_extractor import get_links_from_page
from scraper.http_tools import HttpTools
from main import EcomScraperApplication


class SelectorPickerTests(unittest.TestCase):
    def test_preview_returns_xpath_node_values(self):
        page = '<html><body><a class="product" href="/one">One</a><a class="product" href="/two">Two</a></body></html>'
        result = preview_xpath(page, '//a[@class="product"]/@href')
        self.assertEqual(result, {'count': 2, 'samples': ['/one', '/two']})
        self.assertEqual(preview_xpath(page, '//a/text()')['samples'], ['One', 'Two'])
        with self.assertRaisesRegex(ValueError, 'must select'):
            preview_xpath(page, 'string(//a[1])')
        with self.assertRaisesRegex(ValueError, 'Invalid XPath'):
            preview_xpath(page, '//a[')

    def test_url_rejects_non_http_and_private_addresses(self):
        with patch('scraper.selector_picker.socket.getaddrinfo', return_value=[
            (socket.AF_INET, socket.SOCK_STREAM, 6, '', ('127.0.0.1', 80))]):
            with self.assertRaisesRegex(ValueError, 'public address'):
                validate_page_url('http://example.com/')
        with self.assertRaisesRegex(ValueError, 'HTTP or HTTPS'):
            validate_page_url('file:///etc/passwd')
        with patch('scraper.selector_picker.socket.getaddrinfo', return_value=[
            (socket.AF_INET, socket.SOCK_STREAM, 6, '', ('93.184.215.14', 443))]):
            self.assertEqual(validate_page_url('https://example.com/product'), 'https://example.com/product')

    def test_generated_xpath_shapes_work_with_scraper_extractors(self):
        page = '<html><body><h1 id="title">Widget</h1><span id="sku">A-123</span><a id="product" href="/p">Product</a></body></html>'
        name_xpath = "//h1[@id='title']/descendant-or-self::text()[normalize-space()][1]"
        code_xpath = "//span[@id='sku']/descendant-or-self::text()[normalize-space()][1]"
        config = {'product_selectors': {'name': {'xpath': name_xpath, 'rules': ''},
                                        'description': {'xpath': '', 'rules': ''},
                                        'category1': {'xpath': '', 'rules': ''}},
                  'variant_settings': {'product_code': code_xpath, 'rules': ''}}
        product = start_extract('https://example.com/', page, config, 'test')
        self.assertEqual(product.name, 'Widget')
        self.assertEqual(product.variants[0].product_code, 'A-123')
        links = get_links_from_page('https://example.com/', page, {
            'categories': {'xpaths': [], 'regexps': []},
            'products': {'xpaths': ["//a[@id='product']/@href"], 'regexps': []}}, 0)
        self.assertEqual([link.url for link in links], ['https://example.com/p'])

    def test_bounded_fetch_closes_response_when_too_large(self):
        response = MagicMock(status_code=200)
        response.iter_content.return_value = [b'1234', b'5678']
        with patch('scraper.http_tools.requests.get', return_value=response) as request:
            with self.assertRaisesRegex(ValueError, 'too large'):
                HttpTools().get_page_html('https://example.com/', max_get_url_attempts=1, max_page_bytes=6)
        self.assertFalse(request.call_args.kwargs['allow_redirects'])
        response.close.assert_called_once()


class SelectorPickerApiTests(AsyncHTTPTestCase):
    def get_app(self):
        return EcomScraperApplication()

    def headers(self):
        home = self.fetch('/')
        cookies = [item.split(';', 1)[0] for item in home.headers.get_list('Set-Cookie')]
        token = next(item.split('=', 1)[1] for item in cookies if item.startswith('_xsrf='))
        return {'Cookie': '; '.join(cookies), 'X-XSRFToken': token}

    def test_fetch_and_validate_snapshot(self):
        page = '<html><body><h1>Widget</h1></body></html>'
        with patch('handlers.validate_page_url', return_value='https://example.com/p'), \
             patch('handlers.HttpTools') as http_tools:
            http_tools.return_value.get_page_html.return_value = (page, '', 200)
            fetched = self.fetch('/api/v1/selector-picker/', method='POST', headers=self.headers(),
                                 body=json.dumps({'action': 'fetch', 'url': 'https://example.com/p',
                                                  'dynamic_content': False}))
            self.assertEqual(fetched.code, 200, fetched.body)
            self.assertEqual(json.loads(fetched.body)['data']['html'], page)
            http_tools.return_value.get_page_html.assert_called_once_with(
                'https://example.com/p', use_selenium=False, max_get_url_attempts=1,
                max_page_bytes=2 * 1024 * 1024)
        checked = self.fetch('/api/v1/selector-picker/', method='POST', headers=self.headers(),
                             body=json.dumps({'action': 'validate', 'html': page, 'xpath': '//h1/text()'}))
        self.assertEqual(json.loads(checked.body)['data'], {'count': 1, 'samples': ['Widget']})

    def test_rejects_oversize_page_and_bad_protocol(self):
        headers = self.headers()
        huge = self.fetch('/api/v1/selector-picker/', method='POST', headers=headers,
                          body=json.dumps({'action': 'validate', 'html': 'x' * (2 * 1024 * 1024 + 1),
                                           'xpath': '//h1'}))
        self.assertEqual(huge.code, 400)
        bad_url = self.fetch('/api/v1/selector-picker/', method='POST', headers=headers,
                             body=json.dumps({'action': 'fetch', 'url': 'file:///etc/passwd'}))
        self.assertEqual(bad_url.code, 400)
