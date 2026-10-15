import json
from decimal import Decimal
from urllib.parse import quote, urlsplit

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait

from scraper.products_extractor import ProductsExtractor


class WebscraperProductExtractor(ProductsExtractor):
    def __init__(self, http_tools):
        self.http_tools = http_tools

    def create_variant_objects(self):
        browser = self.http_tools.dynamic_scraper if self.http_tools else None
        if browser is None or browser.current_webdriver is None:
            raise RuntimeError('Enable Dynamic for WebscraperProductExtractor.')
        target = urlsplit(self.url)
        if target.hostname != 'webscraper.io' or not target.path.startswith('/test-sites/product/'):
            raise ValueError('WebscraperProductExtractor only supports webscraper.io test products.')
        driver = browser.current_webdriver
        transmission = Select(driver.find_element(By.ID, 'transmission-select'))
        transmissions = [o.get_attribute('value') for o in transmission.options if o.is_enabled()]
        colors = [b for b in driver.find_elements(By.CSS_SELECTOR, '#color-swatches button.swatch')
                  if b.is_enabled() and b.is_displayed()]
        if not transmissions or not colors:
            raise RuntimeError('No selectable transmission/color options found.')

        variants = []
        for value in transmissions:
            transmission.select_by_value(value)
            for button in colors:
                color = button.get_attribute('value')
                button.click()
                # This site's handlers update price synchronously; equal prices are valid.
                WebDriverWait(driver, 10).until(lambda d: (
                    transmission.first_selected_option.get_attribute('value') == value
                    and 'active' in button.get_attribute('class').split()
                    and d.find_element(By.CSS_SELECTOR, 'h3.price .amount').text.strip()))
                self.page_html = driver.page_source
                self.tree = self.build_tree()
                current = super().create_variant_objects()
                if len(current) != 1 or not current[0].product_code:
                    raise RuntimeError('Configure one product context with a nonempty product code.')
                variant = current[0]
                additional = json.loads(variant.additional or '{}')
                price = Decimal(additional['price'])
                if not price.is_finite() or price < 0:
                    raise ValueError('Invalid displayed variant price.')
                additional.update(color=color, transmission=value)
                variant.additional = json.dumps(additional)
                variant.product_code += '--' + quote(value, safe='') + '--' + quote(color, safe='')
                variants.append(variant)
        return variants
