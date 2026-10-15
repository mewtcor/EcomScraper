import html
import json
from pathlib import Path
import unittest

from scraper.products_extractor import start_extract
from scraper.links_extractor import get_links_from_page


class WhitelineTests(unittest.TestCase):
    def setUp(self):
        self.cfg = json.loads((Path(__file__).parents[1] / 'configs/whitelinemod.json').read_text())['products']

    def extract(self, content):
        return start_extract('https://www.whitelinemod.com/shop/chair/', content, self.cfg, 'test')

    def test_variants_keep_their_own_sku_stock_price_and_images(self):
        data = [
            {'sku': 'CH2009F-DGRY', 'variation_id': 1, 'attributes': {'attribute_pa_color': 'dark-grey'},
             'display_price': 440.1, 'display_regular_price': 489, 'is_in_stock': True,
             'max_qty': 6, 'image': {'full_src': 'https://example.com/grey.jpg'},
             'variation_gallery_images': [{'data': {'images': {'full': 'https://example.com/grey-back.jpg'}}},
                                          {'full_src': 'https://example.com/grey-side.jpg'}]},
            {'sku': 'CH2009F-WHT', 'variation_id': 2, 'attributes': {'attribute_pa_color': 'white'},
             'display_price': 450, 'display_regular_price': 489, 'is_in_stock': False,
             'max_qty': 0, 'image': {'full_src': 'https://example.com/white.jpg'}}]
        content = '<html><body><h1 class="product_title">Chair</h1><form data-product_variations="' + html.escape(json.dumps(data), quote=True) + '"><select name="attribute_pa_color"><option value="dark-grey">Dark Grey</option><option value="white">White</option></select></form></body></html>'
        variants = self.extract(content).variants
        self.assertEqual([v.product_code for v in variants], ['CH2009F-DGRY', 'CH2009F-WHT'])
        self.assertEqual([v.name for v in variants], ['Dark Grey', 'White'])
        self.assertEqual([json.loads(v.additional)['price'] for v in variants], [440.1, 450])
        self.assertEqual([json.loads(v.additional)['stock_quantity'] for v in variants], [6, 0])
        self.assertFalse(json.loads(variants[1].additional)['is_in_stock'])
        self.assertEqual(variants[0].images, ['https://example.com/grey.jpg', 'https://example.com/grey-back.jpg',
                                            'https://example.com/grey-side.jpg'])
        self.assertEqual(variants[1].images, ['https://example.com/white.jpg'])
        self.assertIn('attribute_pa_color=white', variants[1].url)

    def test_skips_malformed_variation_form_when_another_form_is_valid(self):
        data = [{'sku': 'BAS1695-BLK-NOP', 'variation_id': 22763,
                 'attributes': {'attribute_pa_color': 'black'}, 'display_price': 100,
                 'display_regular_price': 200, 'is_in_stock': True, 'image': {}}]
        content = ('<html><body><h1 class="product_title">Base</h1>'
                   '<form data-product_variations="&quot;[{broken&quot;"></form>'
                   '<form data-product_variations="' + html.escape(json.dumps(data), quote=True) + '"></form>'
                   '</body></html>')
        self.assertEqual(self.extract(content).variants[0].product_code, 'BAS1695-BLK-NOP')

    def test_ignores_empty_list_shaped_gallery_images(self):
        data = [{'sku': 'SB1439-WHT', 'variation_id': 8382,
                 'attributes': {'attribute_pa_color': 'white'}, 'display_price': 100,
                 'display_regular_price': 200, 'is_in_stock': True,
                 'image': {'full_src': 'https://example.com/main.jpg'},
                 'variation_gallery_images': [
                     {'data': {'images': {'full': 'https://example.com/side.jpg'}}},
                     {'data': {'images': [{'full': ''}]}}]}]
        content = ('<html><body><h1 class="product_title">Buffet</h1><form data-product_variations="'
                   + html.escape(json.dumps(data), quote=True) + '"></form></body></html>')
        self.assertEqual(self.extract(content).variants[0].images,
                         ['https://example.com/main.jpg', 'https://example.com/side.jpg'])

    def test_simple_product_uses_base_extractor(self):
        product = self.extract('<html><body><h1 class="product_title">Lamp</h1><span class="sku">L100</span></body></html>')
        self.assertEqual(len(product.variants), 1)
        self.assertEqual(product.variants[0].product_code, 'L100')

    def test_description_keeps_complete_html_content(self):
        product = self.extract('''<html><body><h1 class="product_title">Bed</h1><span class="sku">B100</span>
            <div id="tab-description"><p>A <strong>quilted</strong> bed.</p>
            <ul><li>Faux leather</li><li>Chrome legs</li></ul>
            <ol><li>Assembly required</li></ol><table><tr><td>42.5 inches</td></tr></table></div>
            <p>Unrelated recommended product</p></body></html>''')
        for markup in ['<strong>quilted</strong>', '<ul>', '<li>Chrome legs</li>', '<ol>', '<table>']:
            self.assertIn(markup, product.description)
        self.assertNotIn('Unrelated recommended product', product.description)

    def test_unavailable_or_invalid_variant_data_fails(self):
        for value in ['false', '[]', 'broken']:
            with self.subTest(value=value), self.assertRaises((ValueError, RuntimeError)):
                self.extract('<html><body><form data-product_variations="' + value + '"></form></body></html>')

    def test_legacy_text_skus_still_work(self):
        self.cfg['variant_settings']['xpath'] = '//li/text()'
        product = self.extract('<html><body><li>OLD-1</li><li>OLD-2</li></body></html>')
        self.assertEqual([v.product_code for v in product.variants], ['OLD-1', 'OLD-2'])

    def test_category_pagination_and_product_links_exclude_unrelated_urls(self):
        cfg = json.loads((Path(__file__).parents[1] / 'configs/whitelinemod.json').read_text())
        content = '''<html><a href="/product-category/bedroom/">Bedroom</a>
            <a class="page-numbers" href="/product-category/bedroom/page/2/">2</a>
            <a class="woocommerce-loop-product__link" href="/shop/bedroom/bed/">Bed</a>
            <a class="woocommerce-loop-product__link" href="https://other.example/shop/bed/">Other</a>
            <a href="/my-account/">Login</a></html>'''
        links = get_links_from_page(cfg['initial_url'], content, cfg['links'], 1, website_name='test')
        self.assertEqual({(x.link_type, x.url) for x in links}, {
            (0, 'https://www.whitelinemod.com/product-category/bedroom/'),
            (0, 'https://www.whitelinemod.com/product-category/bedroom/page/2/'),
            (1, 'https://www.whitelinemod.com/shop/bedroom/bed/')})


if __name__ == '__main__':
    unittest.main()
