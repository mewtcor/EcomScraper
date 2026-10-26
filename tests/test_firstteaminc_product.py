import json
import re
import unittest
from pathlib import Path

from scraper.custom_modules.firstteaminc_product import FirstTeamIncProductExtractor
from scraper.links_extractor import get_links_from_page

CONFIG = json.loads((Path(__file__).parents[1] / 'configs/firstteaminc.json').read_text())
ASSET = 'https://console.firstteaminc.com/assets/'


def page(url, title, cards='', stock='In Stock', canonical=None):
    return f'''<html><head><link rel="canonical" href="{canonical or url}"></head><body>
        <header><a href="/basketball-equipment">Basketball</a><a href="/basketball-equipment/backboards">Backboards</a></header>
        <main><h1>{title}</h1>
        <nav class="breadcrumbs"><ol><li><a href="/">home</a></li>
            <li><a href="/basketball-equipment">Basketball Equipment &amp; Accessories</a></li>
            <li><a href="/basketball-equipment/backboards">Backboards</a></li>
            <li><a href="/basketball-equipment/backboards/glass">Glass Backboards</a></li><li><span>{title}</span></li></ol></nav>
        <button class="product-image-container"><img src="{ASSET}aaa?key=product-photo"></button>
        <button class="gallery-thumb-btn"><img src="{ASSET}bbb?format=auto&amp;width=125"></button>
        <div id="features"><span>Features</span><ul><li>Tempered glass</li></ul></div>
        <div id="overview"><span class="badge">Detailed Overview</span><br><p class="lead">Competition backboard.</p><p>Built for play.</p><ul><li>Overview benefit</li></ul><span>Overview note</span></div>
        <div role="alert" class="alert alert-success"><strong>{stock}</strong> - Ready to ship!</div>
        <div role="complementary"><h2>Product Documents</h2><a href="{ASSET}doc1"><span>Written Specifications</span></a>
            <a href="{ASSET}assembly"><span>Assembly Instructions</span></a>
            <a href="{ASSET}assembly-bp"><span>Assembly Instructions BP</span></a>
            <a href="{ASSET}general"><span>General Submittal</span></a>
            <a href="{ASSET}general-dual"><span>General Submittal Dual</span></a>
            <a href="{ASSET}general-bp"><span>General Submittal BP</span></a></div>
        <div class="video-card-horizontal"><img src="https://img.youtube.com/vi/abc123/mqdefault.jpg"></div>
        {cards}</main></body></html>'''


def card(name, spec):
    return f'''<div class="card-body"><h4 class="option-title">{name}</h4><img src="{ASSET}{name[:3]}?width=300">
        <div class="features-badge"><p>Includes: a post</p></div>
        <div class="actions-column"><a href="{ASSET}{spec}"><span>Submittal</span></a></div></div>'''


def extract(url, html):
    return FirstTeamIncProductExtractor().run(url, html, CONFIG['products'], 'First Team')


class FirstTeamIncProductTests(unittest.TestCase):
    def test_catalog_grid_cards_are_categories(self):
        catalog = '''<html><body><header><a href="/basketball-equipment/backboards">Backboards</a><a href="/about-us">About</a></header>
            <a class="category-card" href="/basketball-equipment/backboards/tempered-glass-backboards">
                <div class="card product-card"><h2>Tempered Glass Backboards</h2></div>
            </a></body></html>'''
        found = get_links_from_page('https://www.firstteaminc.com/basketball-equipment/backboards', catalog,
                                    CONFIG['links'], 0)
        self.assertEqual({(item.link_type, item.url) for item in found}, {
            (0, 'https://www.firstteaminc.com/basketball-equipment/backboards'),
            (0, 'https://www.firstteaminc.com/basketball-equipment/backboards/tempered-glass-backboards'),
        })

    def test_listing_cards_with_view_product_buttons_are_products(self):
        listing = '''<html><body>
            <a class="text-decoration-none" href="/basketball-equipment/backboards/tempered-glass-backboards/ft236">
                <div class="card product-card-compact"><button><span> View Product </span></button></div>
            </a>
            <a class="text-decoration-none" href="/basketball-equipment/backboards/tempered-glass-backboards/ft240">
                <div class="card product-card-compact"><button>View Product Details</button></div>
            </a></body></html>'''
        found = get_links_from_page(
            'https://www.firstteaminc.com/basketball-equipment/backboards/tempered-glass-backboards',
            listing, CONFIG['links'], 0)
        self.assertEqual({(item.link_type, item.url) for item in found}, {
            (1, 'https://www.firstteaminc.com/basketball-equipment/backboards/tempered-glass-backboards/ft236'),
        })

    def test_code_from_title_and_menu_categories(self):
        url = 'https://www.firstteaminc.com/basketball-equipment/backboards/glass/ft236'
        product = extract(url, page(url, 'FT236 Competition Glass Backboard'))
        self.assertEqual([v.product_code for v in product.variants], ['FT236'])
        self.assertEqual((product.category1, product.category2, product.category3),
                         ('Basketball', 'Backboards', 'Glass Backboards'))
        self.assertEqual(product.description, '<p> Competition backboard. </p><p> Built for play. </p><ul><li> Overview benefit </li></ul>Overview note')
        self.assertEqual(product.images, [ASSET + 'aaa?key=product-photo', ASSET + 'bbb?key=product-photo'])
        self.assertEqual(product.additional, {
            'written_specifications': ASSET + 'doc1',
            'assembly_instructions': ASSET + 'assembly', 'assembly_instructions_bp': ASSET + 'assembly-bp',
            'general_submittal': ASSET + 'general', 'general_submittal_dual': ASSET + 'general-dual',
            'general_submittal_bp': ASSET + 'general-bp'})
        self.assertEqual(product.variants[0].images, [])
        self.assertEqual(json.loads(product.variants[0].additional), {
            'features': '<ul><li> Tempered glass </li></ul>', 'stock': 'In Stock - Ready to ship!',
            'video1': 'https://www.youtube.com/watch?v=abc123'})

    def test_products_without_a_code_get_increasing_temporary_codes(self):
        url = 'https://www.firstteaminc.com/soccer-equipment/portable-soccer-goals/freekick'
        first = extract(url, page(url, 'FreeKick™ Backyard Goal')).variants[0].product_code
        second = extract(url, page(url, 'Other Goal')).variants[0].product_code
        numbers = [int(re.fullmatch(r'tmppcode(\d+)', code).group(1)) for code in (first, second)]
        self.assertEqual(numbers[1], numbers[0] + 1)

    def test_package_cards_are_variants_and_a_codeless_family_has_no_parent_variant(self):
        url = 'https://www.firstteaminc.com/basketball-equipment/basketball-goals/in-ground/champ'
        cards = ('<div class="container"><span id="package-options"></span>'
                 + card('Champ II', 's1') + card('FAN2-1FP-9', 's2') + '</div>')
        product = extract(url, page(url, 'Champ™ In Ground Goal', cards))
        self.assertEqual([v.name for v in product.variants], ['Champ II', 'FAN2-1FP-9'])
        self.assertRegex(product.variants[0].product_code, r'^tmppcode\d+$')
        self.assertEqual(product.variants[1].product_code, 'FAN2-1FP-9')
        details = json.loads(product.variants[0].additional)
        self.assertEqual((details['submittal'], details['variant_name']), (ASSET + 's1', 'Champ II'))
        self.assertEqual(details['variant_image1'], ASSET + 'Cha?key=product-photo')
        self.assertEqual(product.additional['assembly_instructions'], ASSET + 'assembly')
        self.assertEqual(product.variants[0].images, [])

    def test_coded_product_with_packages_keeps_its_own_variant(self):
        url = 'https://www.firstteaminc.com/volleyball-equipment/competition/ft5002'
        cards = '<div class="container"><span id="package-options"></span>' + card('FT5002-CL', 's1') + '</div>'
        product = extract(url, page(url, 'FT5002 Kevlar Net', cards))
        self.assertEqual([v.product_code for v in product.variants], ['FT5002', 'FT5002-CL'])
        self.assertEqual(product.description, '<p> Competition backboard. </p><p> Built for play. </p><ul><li> Overview benefit </li></ul>Overview note')
        for variant in product.variants:
            self.assertEqual(json.loads(variant.additional)['features'], '<ul><li> Tempered glass </li></ul>')

    def test_same_code_twice_on_a_page_is_saved_for_neither(self):
        url = 'https://www.firstteaminc.com/volleyball-equipment/competition/ft5002'
        cards = '<div class="container"><span id="package-options"></span>' + card('FT5002', 's1') + '</div>'
        self.assertEqual(extract(url, page(url, 'FT5002 Kevlar Net', cards)).variants, [])

    def test_alias_page_of_another_category_is_skipped(self):
        url = 'https://www.firstteaminc.com/soccer-equipment/portable-soccer-goals/freekick'
        canonical = 'https://www.firstteaminc.com/soccer-equipment/residential-soccer-goals/freekick'
        self.assertEqual(extract(url, page(url, 'FreeKick Goal', canonical=canonical)), [])


if __name__ == '__main__':
    unittest.main()
