import json
from pathlib import Path
import unittest
from unittest.mock import MagicMock, PropertyMock, patch

from scraper.products_extractor import start_extract


class WebscraperVariantTests(unittest.TestCase):
    def test_each_combination_gets_live_price_image_and_unique_code(self):
        from scraper.custom_modules.webscraper_product import WebscraperProductExtractor
        cfg = json.loads((Path(__file__).parents[1] / 'configs/webscraper-pagination.json').read_text())['products']
        state = {'transmission': 'Manual', 'color': 'Red'}
        driver = MagicMock()
        select = MagicMock()
        options = []
        for name in ('Manual', 'Automatic'):
            option = MagicMock()
            option.is_enabled.return_value = True
            option.get_attribute.return_value = name
            options.append(option)
        select.options = options
        select.select_by_value.side_effect = lambda value: state.update(transmission=value)
        select.first_selected_option.get_attribute.side_effect = lambda key: state['transmission']
        buttons = []
        for name in ('Red', 'Black'):
            button = MagicMock()
            button.is_enabled.return_value = True
            button.is_displayed.return_value = True
            button.get_attribute.side_effect = lambda key, color=name: (
                color if key == 'value' else 'swatch active' if state['color'] == color else 'swatch')
            button.click.side_effect = lambda color=name: state.update(color=color)
            buttons.append(button)
        driver.find_elements.return_value = buttons

        def html():
            price = 100 + (400 if state['transmission'] == 'Automatic' else 0) + (20 if state['color'] == 'Black' else 0)
            return f'''<html><head><link rel="canonical" href="https://webscraper.io/test-sites/product/car-c001"></head>
                <body><main><h2 itemprop="name">Car</h2><p itemprop="description">Description</p>
                <h3 class="price"><span class="amount" data-price="100">{price}</span><meta itemprop="priceCurrency" content="USD"></h3>
                <div class="availability">Available: 1</div>
                <img id="main-product-image" src="/images/{state['color']}.jpg">
                <table><tr><td class="make">Make</td><td class="body-style">Saloon</td>
                <td class="model">Model</td><td class="year">1955</td><td class="mileage">10 km</td>
                <td class="condition">Restored</td><td class="country">UK</td></tr></table>
                <select id="transmission-select"><option>Manual</option><option>Automatic</option></select>
                <div id="color-swatches"><button>Red</button><button>Black</button></div></main></body></html>'''

        type(driver).page_source = PropertyMock(side_effect=html)
        driver.find_element.return_value.text = '100'
        tools = MagicMock()
        tools.dynamic_scraper.current_webdriver = driver
        with patch('scraper.custom_modules.webscraper_product.Select', return_value=select):
            product = start_extract('https://webscraper.io/test-sites/product/car-c001', html(),
                                    cfg, 'test', http_tools=tools)
        self.assertIsInstance(WebscraperProductExtractor(tools), WebscraperProductExtractor)
        self.assertEqual(len(product.variants), 4)
        self.assertEqual(len({v.product_code for v in product.variants}), 4)
        self.assertEqual([json.loads(v.additional)['price'] for v in product.variants], ['100', '120', '500', '520'])
        self.assertEqual([json.loads(v.additional)['color'] for v in product.variants], ['Red', 'Black', 'Red', 'Black'])
        self.assertTrue(product.variants[1].images[0].endswith('/images/Black.jpg'))
        self.assertEqual(sum(b.click.call_count for b in buttons), 4)

    def test_requires_dynamic_browser_instead_of_silently_returning_base_price(self):
        from scraper.custom_modules.webscraper_product import WebscraperProductExtractor
        extractor = WebscraperProductExtractor(None)
        with self.assertRaisesRegex(RuntimeError, 'Dynamic'):
            extractor.create_variant_objects()


if __name__ == '__main__':
    unittest.main()
