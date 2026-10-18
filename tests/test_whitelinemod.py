import json
from pathlib import Path
import unittest
from unittest import mock

from scraper.products_extractor import start_extract
from scraper.links_extractor import get_links_from_page


class WhitelineTests(unittest.TestCase):
    def setUp(self):
        self.config = json.loads((Path(__file__).parents[1] / 'configs/whitelinemod.json').read_text(encoding='utf-8'))
        self.fixtures = Path(__file__).parent / 'fixtures/whitelinemod'
        self.url = 'https://whitelinemod.com/shop/balance-sofa-bed-1214'
        self.info = json.loads((self.fixtures / 'combination-info.json').read_text(encoding='utf-8'))
        patcher = mock.patch('scraper.custom_modules.whitelinemod_product.WhitelineModProductExtractor.combination_info',
                             lambda extractor, template_id, variant_id, condition=None:
                             self.info[f'{variant_id}:{condition}' if condition else variant_id])
        patcher.start()
        self.addCleanup(patcher.stop)

    def extract(self, content, url=None):
        return start_extract(url or self.url, content, self.config['products'], 'test')

    def sofa(self):
        return self.extract((self.fixtures / 'balance-sofa-bed.html').read_text(encoding='utf-8'))

    def rocca(self):
        return self.extract((self.fixtures / 'rocca-wall-art.html').read_text(encoding='utf-8'),
                            'https://whitelinemod.com/shop/aw1280-rocca-acrylic-wall-art-156')

    def test_saved_pages_reach_and_extract_a_product(self):
        listing = get_links_from_page(self.config['initial_url'],
                                      (self.fixtures / 'shop.html').read_text(encoding='utf-8'),
                                      self.config['links'], 1, website_name='test')
        links = {(link.link_type, link.url) for link in listing}
        self.assertIn((0, 'https://whitelinemod.com/shop/page/2'), links)
        self.assertIn((1, 'https://whitelinemod.com/shop/so2049f-bei-cloud-sofa-197'), links)
        self.assertEqual(len({url for kind, url in links if kind == 1}), 20)

        product = self.extract((self.fixtures / 'balance-sofa-bed.html').read_text(encoding='utf-8'))
        self.assertEqual(product.name, 'Balance Sofa Bed')
        self.assertEqual(product.description, 'Balance Sofa Bed, Upholestered in Light Gray Genuine Leather BMA-B625, '
                                              'With a Thermowelded Sleeper Mechanism, and Black Metal Legs.')

    def test_product_links_on_later_listing_pages_keep_working(self):
        page = ('<html><body><a class="oe_product_image_link" href="/shop/aw1848-maia-canvas-210?page=2">x</a>'
                '<a class="page-link" href="/shop/page/3">3</a></body></html>')
        links = get_links_from_page('https://whitelinemod.com/shop/page/2', page, self.config['links'], 1,
                                    website_name='test')
        self.assertEqual({(link.link_type, link.url) for link in links},
                         {(1, 'https://whitelinemod.com/shop/aw1848-maia-canvas-210?page=2'),
                          (0, 'https://whitelinemod.com/shop/page/3')})
        product = self.extract((self.fixtures / 'balance-sofa-bed.html').read_text(encoding='utf-8'),
                               self.url + '?page=2')
        self.assertEqual((product.url, product.variants[0].url), (self.url, self.url))

    def test_variants_come_from_the_embedded_sku_list(self):
        product = self.sofa()
        # Variant 1537 has an empty SKU and is skipped.
        self.assertEqual([v.product_code for v in product.variants],
                         ['SO2052F-LGRY', 'SO2052L-LGRN', 'SO2052L-LGRY', 'SO2052L-WHT'])
        self.assertEqual({v.name for v in product.variants}, {'Color / Material'})
        self.assertEqual(len({v.product_code for v in product.variants}), 4)
        self.assertEqual(len(product.variants[1].images), 5)
        self.assertTrue(product.variants[1].images[0].startswith(
            'https://whitelinemod.com/web/image/product.product/1428/image_1024/'))

    def test_variant_details_follow_the_page_layout(self):
        green = json.loads(self.sofa().variants[1].additional)
        self.assertEqual(green['variant_option'], 'Light Green, Leather')
        self.assertEqual(green['short_description'][:30], 'Experience the perfect blend o')
        self.assertTrue(green['stock'].startswith('In stock'))
        self.assertEqual((green['stock_quantity'], green['badge']), (28, 'Sale'))
        # Specifications are the HTML of the specs panel, limited to this variant's tables.
        self.assertIn('<th class="fw-normal text-muted">Width</th>', green['specifications'])
        self.assertIn('Seating Details', green['specifications'])
        self.assertNotIn('d-none', green['specifications'])

    def test_each_condition_offer_is_its_own_variant(self):
        product = self.rocca()
        self.assertEqual(product.description, 'Rocca 47 x 24 each piece triptych acrylic color painting')
        new, open_box = product.variants
        self.assertEqual((new.product_code, new.name, open_box.product_code, open_box.name),
                         ('AW1280', 'Condition', 'AW1280-NOP', 'Condition'))
        new_details, open_box_details = json.loads(new.additional), json.loads(open_box.additional)
        self.assertEqual((new_details['variant_option'], new_details['stock'], new_details['stock_quantity']),
                         ('New', 'Out of Stock', 0))
        self.assertEqual(open_box_details['variant_option'], 'Open Box, 1 available $329.20')
        self.assertEqual((open_box_details['stock'], open_box_details['stock_quantity']),
                         ('Open Box: 1 available, ready to ship in 1 day(s)', 1))
        self.assertEqual(new_details['short_description'], 'Rocca 47 x 24 each piece triptych acrylic color painting')
        self.assertIn('Multicolored', new_details['specifications'])
        self.assertEqual(new.images, open_box.images)

    def test_variants_without_a_sku_are_skipped(self):
        content = ('<html><body><h1 itemprop="name">Pair</h1><input class="product_template_id" value="5">'
                   '<p class="o_wl_pdp_sku" data-wl-skus=\'{"5": "P1", "6": ""}\'></p></body></html>')
        self.info['5'] = {'display_name': 'Pair', 'free_qty': 0}
        self.assertEqual([v.product_code for v in self.extract(content).variants], ['P1'])

    def test_categories_follow_the_menu_tree(self):
        product = self.sofa()
        self.assertEqual((product.category1, product.category2, product.category3), ('Living', 'Sofas', ''))

        menu = ('<a href="/shop/category/129">PEBL Outdoor</a>'
                '<a href="/shop/category/outdoor-69">Outdoor</a>'
                '<a href="/shop/category/pebl-outdoor-lounge-collections-137">Lounge Collections</a>'
                '<a href="/shop/category/pebl-outdoor-lounge-collections-haven-collection-139">Haven Collection</a>')
        self.info['9'] = {'display_name': 'Haven Chair', 'free_qty': 1}
        content = ('<html><body><h1 itemprop="name">Haven Chair</h1><input class="product_category_id" value="139">'
                   '<input class="product_template_id" value="9"><p class="o_wl_pdp_sku" data-wl-skus=\'{"9": "HV1"}\'></p>'
                   + menu + '</body></html>')
        product = self.extract(content)
        self.assertEqual((product.category1, product.category2, product.category3),
                         ('PEBL Outdoor', 'Lounge Collections', 'Haven Collection'))

    def test_product_without_skus_is_refused(self):
        content = '<html><body><h1 itemprop="name">Ghost</h1><p class="o_wl_pdp_sku" data-wl-skus=\'{"7": ""}\'></p></body></html>'
        with self.assertRaises(RuntimeError):
            self.extract(content)


if __name__ == '__main__':
    unittest.main()
