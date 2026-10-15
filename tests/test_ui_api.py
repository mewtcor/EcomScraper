import csv
import io
import json
import unittest
from urllib.parse import urlencode
from unittest.mock import MagicMock, patch
from tornado.testing import AsyncHTTPTestCase
from scraper import config
from main import EcomScraperApplication
from rest_api.database import Database


@unittest.skipUnless(config.DATABASE_URL, 'Configure PostgreSQL before UI integration checks')
class UIApiTests(AsyncHTTPTestCase):
    def get_app(self):
        app = EcomScraperApplication()
        app.db = Database(config.DATABASE_URL)
        return app

    def tearDown(self):
        self._app.db.close()
        super().tearDown()

    def request(self, path):
        home = self.fetch('/')
        self.assertEqual(home.code, 200)
        cookie = home.headers['Set-Cookie'].split(';', 1)[0]
        response = self.fetch(path, headers={'Cookie': cookie})
        self.assertEqual(response.code, 200, response.body)
        return response

    def data(self, path):
        return json.loads(self.request(path).body)['data']

    def test_supplier_and_configuration(self):
        suppliers = self.data('/api/v1/suppliers/')
        site = suppliers['Books to Scrape']['websites'][0]['website_id']
        configuration = self.data(f'/api/v1/config/{site}')
        self.assertIn('config_products', configuration[0])

    def test_permanent_products(self):
        records = self.data('/api/v1/data/1')
        self.assertEqual(len(records), 20)
        self.assertTrue(all(row['product_code'] for row in records))

    def test_run_history_and_details(self):
        runs = [run for run in self.data('/api/v1/runs?status=finished')
                if run['website_name'] == 'Books to Scrape demo']
        self.assertTrue(runs)
        run_id = runs[-1]['run_id']
        self.assertTrue(self.data(f'/api/v1/logs/{run_id}'))
        self.assertEqual(len(self.data(f'/api/v1/links/{run_id}')), 21)

    def test_status(self):
        self.assertIn('scrape_enabled', self.data('/api/v1/status/1'))

    def test_run_monitor_summary(self):
        runs = [run for run in self.data('/api/v1/runs?status=finished')
                if run['website_name'] == 'Books to Scrape demo']
        summary = self.data(f"/api/v1/runs/{runs[-1]['run_id']}?summary=1")
        self.assertEqual(summary['run'][0]['products_collected'], 20)
        self.assertIn('errors', summary)
        self.assertLessEqual(len(summary['errors']), 3)
        self.assertNotIn('links', summary)

    def test_project_name_and_removed_integration_routes(self):
        home = self.fetch('/')
        self.assertEqual(home.code, 200)
        self.assertIn(b'<title>ecomscraper</title>', home.body)
        cookie = home.headers['Set-Cookie'].split(';', 1)[0]
        for route in ('keys', 'sync', 'cancel_sync'):
            response = self.fetch(f'/api/v1/{route}/1', headers={'Cookie': cookie})
            self.assertEqual(response.code, 404)

    def test_csv_export(self):
        response = self.request('/api/v1/csv/1')
        records = list(csv.DictReader(io.StringIO(response.body.decode('utf-8'))))
        self.assertEqual(len(records), 20)
        self.assertIn('\u00a3', response.body.decode('utf-8'))

    def test_csv_export_matches_search_and_category_filters(self):
        products = self.data('/api/v1/data/1')
        target = products[0]
        filters = {'q': target['product_code'].lower(), 'category': target['category1'] or ''}
        response = self.request('/api/v1/csv/1?' + urlencode(filters))
        rows = list(csv.DictReader(io.StringIO(response.body.decode('utf-8'))))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['suppliercode'], target['product_code'])
        response = self.request('/api/v1/csv/1?' + urlencode({'q': '%_'}))
        self.assertEqual(list(csv.DictReader(io.StringIO(response.body.decode('utf-8')))), [])

    def test_csv_export_handles_numeric_and_nested_attributes(self):
        products = self.data('/api/v1/data/3')
        target = products[0]
        response = self.request('/api/v1/csv/3?' + urlencode({'q': target['product_code']}))
        rows = list(csv.DictReader(io.StringIO(response.body.decode('utf-8'))))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['suppliercode'], target['product_code'])

    def test_csv_export_preserves_html_and_structured_values(self):
        description = '<p>A &amp; B;</p><ul><li>Quilted</li></ul>'
        row = {'productname': 'Bed', 'productdescription': description, 'productcategory1': 'Bedroom',
               'productcategory2': 'Beds', 'moreinfolinkdescription': 'Supplier',
               'moreinfolink': 'https://example.com/bed', 'suppliercode': 'B100',
               'customattributes': {'price': 422.1, 'stock': 0, 'attributes': {'color': 'white'}}}
        row.update({f'imagefileurl{index}': None for index in range(1, 6)})
        async def execute(sql, params):
            cursor = MagicMock()
            cursor.fetchone.return_value = {'count': 1}
            cursor.fetchall.return_value = [row]
            return cursor
        with patch.object(self._app.db, 'execute', side_effect=execute):
            response = self.request('/api/v1/csv/1')
        exported = list(csv.DictReader(io.StringIO(response.body.decode('utf-8'))))[0]
        self.assertEqual(exported['productdescription'], description)
        self.assertEqual(exported['price'], '422.1')
        self.assertEqual(exported['stock'], '0')
        self.assertEqual(json.loads(exported['attributes']), {'color': 'white'})

    def test_process_uses_dynamic_browser_and_closes_it(self):
        home = self.fetch('/')
        cookie = home.headers['Set-Cookie'].split(';', 1)[0]
        cfg = {'product_selectors': {}, 'custom_module': 'WebscraperProductExtractor'}
        product = MagicMock(name='product')
        product.name = 'Car'
        product.description = 'Description'
        product.url = 'https://webscraper.io/test-sites/product/car-c001'
        product.category1 = 'Make'
        product.category2 = 'Saloon'
        product.variants = []
        tools = MagicMock()
        tools.get_page_html.return_value = ('<html></html>', '', 200)
        payload = {'current_url': product.url, 'dynamic_content': True,
                   'config_links': json.dumps({'products': {'regexps': ['/product/']}, 'categories': {}}),
                   'config_products': json.dumps(cfg)}
        with patch('handlers.HttpTools', return_value=tools), \
             patch('handlers.get_webpage_html', return_value=('<html></html>', 200)), \
             patch('handlers.get_links_from_page', return_value=[]), \
             patch('handlers.start_extract', return_value=product) as extract:
            response = self.fetch('/api/v1/process/', method='POST',
                                  headers={'Cookie': cookie}, body=json.dumps(payload))
        self.assertEqual(response.code, 200, response.body)
        tools.get_page_html.assert_called_once()
        self.assertTrue(tools.get_page_html.call_args.kwargs['use_selenium'])
        self.assertIs(extract.call_args.kwargs['http_tools'], tools)
        tools.close.assert_called_once()
