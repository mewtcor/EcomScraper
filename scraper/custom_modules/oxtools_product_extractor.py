from scraper.products_extractor import ProductsExtractor
import lxml.html.clean as clean
import collections
import json
import time


class OxtoolsProductExtractor(ProductsExtractor):
    def __init__(self, http_tools):
        self.http_tools = http_tools

    def run(self, url, page_html, json_cfg, website_name):
        self.url = url
        self.page_html = page_html
        self.json_cfg = json_cfg
        self.website_name = website_name
        self.tree = self.build_tree()
        self.cleaner = clean.Cleaner(safe_attrs_only=True, style=False, page_structure=False, safe_attrs=frozenset())

        products = []

        cur_webdriver = self.http_tools.dynamic_scraper.current_webdriver

        time.sleep(3)
        option_div = cur_webdriver.find_elements_by_xpath("//div[@id='product-options-wrapper']")
        if option_div:
            option_name = cur_webdriver. \
                find_elements_by_xpath("//div[@id='product-options-wrapper']/div/div/label/span")[0].text
            option_elements = cur_webdriver. \
                                  find_elements_by_xpath(
                "//div[@id='product-options-wrapper']/div/div/div/select/option")[1:]
            options = []
            for option_element in option_elements:
                options.append(option_element.text)

            base_product = self.create_product_object()
            base_product.variants = []
            for option in options:
                sku = ''.join(e for e in f'{base_product.name}{option}' if e.isalnum())
                additional = {option_name: option}
                base_product.variants.append(self.get_variant_details(url, sku, additional))
            return base_product
        else:
            return self.create_product_object()

    def get_variant_details(self, link, sku, additional):
        variant_nt = collections.namedtuple('variants', 'option_type, product_code, additional, url, images, name')
        variant_nt.url = link
        variant_nt.option_type = 'S'  # This is not platform agnostic
        variant_nt.product_code = sku
        variant_nt.additional = json.dumps(additional)

        variant_nt.images = self.create_variant_images(link)

        # TODO: Implement variant name extracting.
        if not isinstance(variant_nt.name, str):
            variant_nt.name = ""

        return variant_nt