import json
import unittest
from pathlib import Path

from scraper.links_extractor import get_links_from_page
from scraper.products_extractor import start_extract


class CueAndCaseProductTests(unittest.TestCase):
    def test_only_cues_and_cases_and_collection_pagination(self):
        config = json.loads((Path(__file__).parents[1] / 'configs/cueandcase.json').read_text())
        page = '''<html><body>
            <details id="Details-HeaderMenu-1"><a href="/collections/pool-cues">Cues</a></details>
            <details id="Details-HeaderMenu-2"><a href="/collections/cue-cases">Cases</a></details>
            <details id="Details-HeaderMenu-3"><a href="/collections/accessories">Accessories</a></details>
            <ul id="product-grid"><li><h3><a href="/products/cue">Cue</a></h3></li></ul>
            <nav class="pagination"><a href="/collections/pool-cues?page=2">2</a></nav>
            <a href="/products/unrelated">Related product</a>
        </body></html>'''
        found = get_links_from_page('https://www.cueandcase.com/collections/pool-cues',
                                    page, config['links'], 0)
        self.assertEqual({(item.link_type, item.url) for item in found}, {
            (0, 'https://www.cueandcase.com/collections/pool-cues'),
            (0, 'https://www.cueandcase.com/collections/cue-cases'),
            (0, 'https://www.cueandcase.com/collections/pool-cues?page=2'),
            (1, 'https://www.cueandcase.com/products/cue'),
        })

    def test_case_variants_and_full_gallery(self):
        variants = [
            {'id': 101, 'sku': 'CASE-BLK', 'title': 'Black', 'price': 15995,
             'compare_at_price': 17995, 'available': True},
            {'id': 102, 'sku': 'CASE-BLU', 'title': 'Blue', 'price': 15995,
             'compare_at_price': None, 'available': False},
        ]
        images = ''.join(
            f'<li class="product__media-item"><div class="product__media">'
            f'<img src="//cdn.example.com/image-{i}.jpg"></div></li>'
            for i in range(7)
        )
        html = (
            '<h1>Sample Case</h1><div id="description">Description</div>'
            '<script id="elevar-product-view" type="application/json">'
            '{"items":[{"category":"Cue Cases","brand":"Acme"}]}</script>'
            '<variant-selects><script type="application/json">'
            + json.dumps(variants) + '</script></variant-selects>'
            '<ul id="Slider-Gallery-1">' + images + images + '</ul>'
        )
        product = start_extract(
            'https://www.cueandcase.com/products/sample-case', html,
            {'custom_module': 'CueAndCaseProductExtractor',
             'product_selectors': {'name': {'xpath': '//h1/text()'},
                                   'description': {'xpath': '//div[@id="description"]/text()'}}},
            'Cue and Case',
        )

        self.assertEqual((product.name, product.category1, product.category2, product.category3),
                         ('Sample Case', 'Cue Cases', 'Cue Cases', 'Acme'))
        self.assertEqual([v.product_code for v in product.variants], ['CASE-BLK', 'CASE-BLU'])
        self.assertEqual([v.name for v in product.variants], ['Black', 'Blue'])
        self.assertEqual(product.variants[0].url,
                         'https://www.cueandcase.com/products/sample-case?variant=101')
        self.assertEqual(json.loads(product.variants[0].additional),
                         {'price': '159.95', 'compare_at_price': '179.95', 'available': True})
        self.assertEqual(json.loads(product.variants[1].additional),
                         {'price': '159.95', 'available': False})
        self.assertEqual(len(product.variants[0].images), 7)
        self.assertEqual(product.variants[0].images[0], 'https://cdn.example.com/image-0.jpg')
        self.assertEqual(product.variants[1].images, product.variants[0].images)

    def test_missing_variant_data_fails(self):
        with self.assertRaises(ValueError):
            start_extract('https://www.cueandcase.com/products/missing', '<h1>Missing</h1>',
                          {'custom_module': 'CueAndCaseProductExtractor',
                           'product_selectors': {'name': {'xpath': '//h1/text()'}}}, 'Cue and Case')

    def test_cue_category(self):
        html = ('<h1>Break Cue</h1><script id="elevar-product-view" type="application/json">'
                '{"items":[{"category":"Jump/Break Cue","brand":"Acme"}]}</script>'
                '<variant-selects><script type="application/json">'
                '[{"id":42,"sku":"CUE-42","title":"Default Title","price":19900}]'
                '</script></variant-selects>'
                '<ul id="Slider-Gallery-1"><li class="product__media-item">'
                '<div class="product__media"><img src="//cdn.example.com/cue.jpg"></div></li></ul>')
        product = start_extract(
            'https://www.cueandcase.com/products/break-cue', html,
            {'custom_module': 'CueAndCaseProductExtractor',
             'product_selectors': {'name': {'xpath': '//h1/text()'}}}, 'Cue and Case')
        self.assertEqual((product.category1, product.category2, product.category3),
                         ('Cues', 'Jump/Break Cue', 'Acme'))

    def test_single_default_variant(self):
        html = ('<h1>One Piece Cue</h1><script id="elevar-product-view" type="application/json">'
                '{"items":[{"category":"One-Piece Cues","brand":"Dufferin"}]}</script>'
                '<script id="product__variant-picker-single" type="application/json">'
                '{"id":7,"sku":"DF-C18","title":"Default Title","price":8000,"available":true}'
                '</script><ul id="Slider-Gallery-1"><li class="product__media-item">'
                '<div class="product__media"><img src="//cdn.example.com/cue.jpg"></div></li></ul>')
        product = start_extract(
            'https://www.cueandcase.com/products/one-piece-cue', html,
            {'custom_module': 'CueAndCaseProductExtractor',
             'product_selectors': {'name': {'xpath': '//h1/text()'}}}, 'Cue & Case')
        self.assertEqual(len(product.variants), 1)
        self.assertEqual(product.variants[0].product_code, 'DF-C18')
        self.assertEqual(product.variants[0].additional, '{"price": "80.00", "available": true}')
