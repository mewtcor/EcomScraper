import unittest

from scraper.links_extractor import LinkExtractor
from scraper.products_extractor import ProductsExtractor


class OptionalConfigTests(unittest.TestCase):
    def test_blank_link_rules_are_ignored(self):
        links = LinkExtractor().run(
            'https://example.com/',
            '<a href="/keep">Keep</a><a href="/skip">Skip</a>',
            {'categories': {'xpaths': [''], 'regexps': []},
             'products': {'xpaths': ['', '//a/@href'],
                          'regexps': ['', '^https://example.com/keep$']}},
            1)
        self.assertEqual([link.url for link in links], ['https://example.com/keep'])

    def test_required_fields_work_with_blank_optional_selectors(self):
        product = ProductsExtractor().run(
            'https://example.com/item',
            '<body><span class="sku">A123</span><p class="category">Tools</p>'
            '<p class="subcategory">Power Tools</p><p class="subsubcategory">Drills</p></body>',
            {'variant_settings': {'xpath': '', 'product_code': './/span[@class="sku"]/text()'},
             'product_selectors': {'category1': {'xpath': '//p[@class="category"]/text()'},
                                   'category2': {'xpath': '//p[@class="subcategory"]/text()'},
                                   'category3': {'xpath': '//p[@class="subsubcategory"]/text()'},
                                   'image_file_name_1': {'xpath': ''}},
             'additional_selectors': {'price': {'xpath': ''}}},
            'test')
        self.assertEqual(product.category1, 'Tools')
        self.assertEqual(product.category2, 'Power Tools')
        self.assertEqual(product.category3, 'Drills')
        self.assertEqual(product.description, '')
        self.assertEqual(product.variants[0].product_code, 'A123')
        self.assertEqual(product.variants[0].images, [])
        self.assertIsNone(product.variants[0].additional)

    def test_image_can_be_the_only_important_field(self):
        product = ProductsExtractor().run(
            'https://example.com/item',
            '<body><span class="sku">A123</span><img src="/image.png"></body>',
            {'variant_settings': {'product_code': './/span[@class="sku"]/text()'},
             'product_selectors': {'image_file_name_1': {'xpath': '//img/@src'}}},
            'test')
        self.assertEqual(product.variants[0].images, ['https://example.com/image.png'])


if __name__ == '__main__':
    unittest.main()
