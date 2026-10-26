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

    def session_headers(self):
        home = self.fetch('/')
        self.assertEqual(home.code, 200)
        cookies = [item.split(';', 1)[0] for item in home.headers.get_list('Set-Cookie')]
        xsrf = next(item.split('=', 1)[1] for item in cookies if item.startswith('_xsrf='))
        return {'Cookie': '; '.join(cookies), 'X-XSRFToken': xsrf}

    def request(self, path):
        response = self.fetch(path, headers=self.session_headers())
        self.assertEqual(response.code, 200, response.body)
        return response

    def data(self, path):
        return json.loads(self.request(path).body)['data']

    def test_supplier_and_configuration(self):
        suppliers = self.data('/api/v1/suppliers/')
        site = suppliers['Books to Scrape']['websites'][0]['website_id']
        configuration = self.data(f'/api/v1/config/{site}')
        self.assertIn('config_products', configuration[0])

    def test_local_security_boundaries(self):
        home = self.fetch('/')
        cookies = home.headers.get_list('Set-Cookie')
        self.assertTrue(any(item.startswith('_xsrf=') for item in cookies))
        self.assertTrue(any(item.startswith('user=') and 'httponly' in item.lower()
                            and 'samesite=strict' in item.lower() for item in cookies))
        self.assertEqual(self.fetch('/api/v1/suppliers/', headers={'Host': 'attacker.example'}).code, 404)
        self.assertEqual(self.fetch('/debug?debug_pause=1').code, 404)
        self.assertEqual(self.fetch('/restart').code, 404)
        headers = self.session_headers()
        self.assertNotIn('Access-Control-Allow-Origin', self.fetch('/api/v1/suppliers/', headers=headers).headers)
        headers.pop('X-XSRFToken')
        self.assertEqual(self.fetch('/api/v1/config/1', method='POST', headers=headers,
                                    body='{}').code, 403)

    def test_config_save_requires_product_code_and_one_important_field(self):
        headers = self.session_headers()
        links = {'categories': {'xpaths': [], 'regexps': []},
                 'products': {'xpaths': ['', '//a/@href'], 'regexps': ['', '/product/']}}
        products = {'product_selectors': {'name': {'xpath': ''},
                                         'category1': {'xpath': '//p[@class="category"]'},
                                         'description': {'xpath': ''},
                                         'image_file_name_1': {'xpath': ''}},
                    'variant_settings': {'xpath': '', 'product_code': '//span[@class="sku"]/text()'},
                    'additional_selectors': {'price': {'xpath': ''}}}

        def post(link_config, product_config):
            body = json.dumps({'initial_url': 'https://example.com',
                               'config_links': json.dumps(json.dumps(link_config)),
                               'config_products': json.dumps(json.dumps(product_config)),
                               'dynamic_content': False})
            return self.fetch('/api/v1/config/1', method='POST',
                              headers=headers, body=body)

        async def execute(sql, params):
            return MagicMock()

        with patch.object(self._app.db, 'execute', side_effect=execute) as save:
            self.assertEqual(post(links, products).code, 200)
            for field in ('name', 'category2', 'category3', 'description', 'image_file_name_1'):
                alternative = json.loads(json.dumps(products))
                alternative['product_selectors']['category1']['xpath'] = ''
                alternative['product_selectors'].setdefault(field, {})['xpath'] = '//p'
                self.assertEqual(post(links, alternative).code, 200)
            self.assertEqual(save.call_count, 6)

            missing_code = json.loads(json.dumps(products))
            missing_code['variant_settings']['product_code'] = '  '
            self.assertEqual(post(links, missing_code).code, 400)

            no_important_field = json.loads(json.dumps(products))
            no_important_field['product_selectors']['category1']['xpath'] = ''
            self.assertEqual(post(links, no_important_field).code, 400)

            no_product_url = json.loads(json.dumps(links))
            no_product_url['products']['xpaths'] = ['', '  ']
            self.assertEqual(post(no_product_url, products).code, 400)
            self.assertEqual(save.call_count, 6)

    def test_permanent_products(self):
        records = self.data('/api/v1/data/1')
        self.assertEqual(len(records), 20)
        self.assertTrue(all(row['product_code'] for row in records))
        self.assertTrue(all('category3' in row for row in records))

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
        self.assertIn('activity', summary)
        self.assertLessEqual(len(summary['activity']), 6)
        self.assertNotIn('links', summary)

    def test_project_name_and_removed_integration_routes(self):
        home = self.fetch('/')
        self.assertEqual(home.code, 200)
        self.assertIn(b'<title>ecomscraper</title>', home.body)
        self.assertIn(b'/ui-static/app.js', home.body)
        self.assertEqual(self.fetch('/ui-static/app.js').code, 200)
        cookie = home.headers['Set-Cookie'].split(';', 1)[0]
        for route in ('keys', 'sync', 'cancel_sync'):
            response = self.fetch(f'/api/v1/{route}/1', headers={'Cookie': cookie})
            self.assertEqual(response.code, 404)

    def test_csv_export(self):
        response = self.request('/api/v1/csv/1')
        records = list(csv.DictReader(io.StringIO(response.body.decode('utf-8'))))
        self.assertEqual(len(records), 20)
        self.assertIn('\u00a3', response.body.decode('utf-8'))
        images_by_code = {row['product_code']: row['images'] for row in self.data('/api/v1/data/1')}
        self.assertTrue(any(images_by_code.values()))
        for row in records:
            self.assertEqual(row['imagefileurl1'], (images_by_code[row['suppliercode']] or [''])[0])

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

        target = self.data('/api/v1/data/3')[0]
        filters = {'q': target['product_code'], 'category1': target['category1'],
                   'category2': target['category2']}
        response = self.request('/api/v1/csv/3?' + urlencode(filters))
        rows = list(csv.DictReader(io.StringIO(response.body.decode('utf-8'))))
        self.assertEqual([row['suppliercode'] for row in rows], [target['product_code']])
        filters['category3'] = 'Missing category'
        response = self.request('/api/v1/csv/3?' + urlencode(filters))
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
               'productcategory2': 'Beds', 'productcategory3': 'Platform Beds',
               'moreinfolinkdescription': 'Supplier',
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
        self.assertEqual(exported['productcategory3'], 'Platform Beds')
        self.assertEqual(exported['price'], '422.1')
        self.assertEqual(exported['stock'], '0')
        self.assertEqual(json.loads(exported['attributes']), {'color': 'white'})

    def test_process_uses_dynamic_browser_and_closes_it(self):
        headers = self.session_headers()
        cfg = {'product_selectors': {}, 'custom_module': 'WebscraperProductExtractor'}
        product = MagicMock(name='product')
        product.name = 'Car'
        product.description = 'Description'
        product.url = 'https://webscraper.io/test-sites/product/car-c001'
        product.category1 = 'Make'
        product.category2 = 'Saloon'
        product.category3 = 'Classics'
        product.images = ['https://example.com/car.jpg']
        product.additional = {'assembly_instructions': 'https://example.com/assembly.pdf'}
        variant = MagicMock()
        variant.product_code = 'C001'
        variant.additional = '{"variant_image1": "https://example.com/option.jpg"}'
        product.variants = [variant]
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
                                  headers=headers, body=json.dumps(payload))
        self.assertEqual(response.code, 200, response.body)
        preview = json.loads(response.body)['data'][0]
        self.assertEqual(preview['products'][0]['category_3'], 'Classics')
        self.assertEqual(preview['products'][0]['images'], ['https://example.com/car.jpg'])
        self.assertEqual(preview['products'][0]['additional']['assembly_instructions'],
                         'https://example.com/assembly.pdf')
        self.assertNotIn('images', preview['variants'][0])
        tools.get_page_html.assert_called_once()
        self.assertTrue(tools.get_page_html.call_args.kwargs['use_selenium'])
        self.assertIs(extract.call_args.kwargs['http_tools'], tools)
        tools.close.assert_called_once()

    def test_first_team_preview_puts_gallery_and_documents_on_product(self):
        from tests.test_firstteaminc_product import CONFIG, card, page

        url = 'https://www.firstteaminc.com/basketball-equipment/backboards/glass/ft236'
        cards = '<div class="container"><span id="package-options"></span>' + card('FT236-1', 'sub') + '</div>'
        tools = MagicMock()
        tools.get_page_html.return_value = (page(url, 'FT236 Competition Glass Backboard', cards), '', 200)
        payload = {'current_url': url, 'dynamic_content': False,
                   'config_links': json.dumps(CONFIG['links']), 'config_products': json.dumps(CONFIG['products'])}
        with patch('handlers.HttpTools', return_value=tools), \
             patch('handlers.get_links_from_page', return_value=[]):
            response = self.fetch('/api/v1/process/', method='POST',
                                  headers=self.session_headers(), body=json.dumps(payload))
        self.assertEqual(response.code, 200, response.body)
        preview = json.loads(response.body)['data'][0]
        self.assertEqual(preview['products'][0]['images'],
                         ['https://console.firstteaminc.com/assets/aaa?key=product-photo',
                          'https://console.firstteaminc.com/assets/bbb?key=product-photo'])
        self.assertIn('general_submittal_bp', preview['products'][0]['additional'])
        self.assertNotIn('images', preview['variants'][0])
        self.assertIn('variant_image1', json.loads(preview['variants'][1]['additional']))
