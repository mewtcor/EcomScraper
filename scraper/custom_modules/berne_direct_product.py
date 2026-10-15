import collections
import json
import time

import lxml.html.clean as clean
import re

from scraper.products_extractor import ProductsExtractor


class BerneProductExtractor(ProductsExtractor):
    def __init__(self, http_tools):
        self.http_tools = http_tools

    def run(self, url, page_html, json_cfg, website_name):
        self.url = url
        self.page_html = page_html
        self.json_cfg = json_cfg
        self.website_name = website_name
        self.tree = self.build_tree()
        self.cleaner = clean.Cleaner(safe_attrs_only=True, style=False, page_structure=False, safe_attrs=frozenset())

        cur_webdriver = self.http_tools.dynamic_scraper.current_webdriver
        base_product = self.create_product_object()

        try:
            color_options = cur_webdriver.find_element_by_xpath("//label[@class='single-option-radio__label' and contains(., 'Color')]")
        except:
            return base_product

        clrs_len = len(cur_webdriver.find_elements_by_xpath("//label[@class='swatch-label--color']"))
        variant_images = {}
        for i in range(clrs_len):
            label_obj = cur_webdriver.find_element_by_xpath(f"(//label[@class='swatch-label--color'])[{i+1}]")
            try:
                label_obj.click()
            except:
                continue
            time.sleep(1)
            variant_images[label_obj.get_attribute('title')] = cur_webdriver.find_element_by_xpath("//div/div[@aria-selected='true']/div/a").get_attribute('href')

        for variant in base_product.variants:
            variant_additional = json.loads(variant.additional)
            color_name = variant_additional['variant_color']
            if color_name in variant_images.keys():
                if variant_images[color_name] in variant.images:
                    variant.images.remove(variant_images[color_name])
                    # variant.images.insert(0, variant_images[color_name])
                    variant.images = [variant_images[color_name]] + variant.images
                url_re = re.search("(http:|https:)*(.*)", variant_images[color_name])
                if url_re.group(2) in variant_additional.values():
                    for key, value in variant_additional.items():
                        if value == url_re.group(2):
                            variant_additional[key] = variant.images[0]
                            del variant.images[0]
                            break
                    # variant.images.insert(0, variant_images[color_name])
                    variant.images = [variant_images[color_name]] + variant.images
                    variant.additional = json.dumps(variant_additional)
                    print()

        return base_product

    def set_variant_image(self, variant_additional, variant_image):
        pass

    def get_variant_details(self, link, sku, additional, image_url):
        variant_nt = collections.namedtuple('variants', 'option_type, product_code, additional, url, images, name')
        variant_nt.url = link
        variant_nt.option_type = 'S'  # This is not platform agnostic
        variant_nt.product_code = sku
        variant_nt.additional = json.dumps(additional)

        variant_nt.images = [image_url]

        # TODO: Implement variant name extracting.
        if not isinstance(variant_nt.name, str):
            variant_nt.name = ""

        return variant_nt


if __name__ == '__main__':
    import scraper.http_tools

    url1 = 'https://bernedirect.com/collections/outerwear-best-sellers/products/wb515?variant=51766760262'
    url1 = 'https://bernedirect.com/collections/mens-shirts/products/bsm13'

    ht = scraper.http_tools.HttpTools()
    ps, _, _ = ht.get_page_html(url1, use_selenium=True)

    xe = BerneProductExtractor(ht)
    xe.run(url1, ps,
           {
               "variant_settings": {
                   "rules": "noHtml noNewLines strip",
                   "xpath": "//select[@id='ProductSelect-product-template']/option/@value/parent::option",
                   "product_code": "./@data-sku"
               }, "product_selectors": {
               "name": {
                   "rules": "noHtml noNewLines strip", "xpath": "//h1[@itemprop='name']/text()", "kwargs": ""
               }, "category1": {
                   "rules": "noHtml noNewLines strip", "xpath": "//nav[@class='breadcrumb']/a[2]/text()", "kwargs": ""
               }, "category2": {
                   "rules": "noHtml noNewLines strip", "xpath": "", "kwargs": ""
               }, "description": {
                   "rules": "noHtml noNewLines strip cleanStyle cleanTables", "xpath": "//div[@itemprop='description']",
                   "kwargs": {
                       "regex": "<iframe[^>]+></iframe>"
                   }
               }, "image_file_name_1": {
                   "rules": "noNewLines strip", "xpath": "//meta[@property='og:image'][1]/@content", "kwargs": ""
               }, "image_file_name_2": {
                   "rules": "noNewLines strip",
                   "xpath": "//div[@class='images-container']//div[@id='ProductThumbsSlider-product-template']/div/div/div[2]/a/@href",
                   "kwargs": ""
               }, "image_file_name_3": {
                   "rules": "noNewLines strip",
                   "xpath": "//div[@class='images-container']//div[@id='ProductThumbsSlider-product-template']/div/div/div[3]/a/@href",
                   "kwargs": ""
               }, "image_file_name_4": {
                   "rules": "noNewLines strip",
                   "xpath": "//div[@class='images-container']//div[@id='ProductThumbsSlider-product-template']/div/div/div[4]/a/@href",
                   "kwargs": ""
               }, "image_file_name_5": {
                   "rules": "noNewLines strip",
                   "xpath": "//div[@class='images-container']//div[@id='ProductThumbsSlider-product-template']/div/div/div[5]/a/@href",
                   "kwargs": ""
               }
           }, "additional_selectors": {
               "imageUrl6": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@class='images-container']//div[@id='ProductThumbsSlider-product-template']/div/div/div[6]/a/@href"
               }, "imageUrl7": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@class='images-container']//div[@id='ProductThumbsSlider-product-template']/div/div/div[7]/a/@href"
               }, "imageUrl8": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@class='images-container']//div[@id='ProductThumbsSlider-product-template']/div/div/div[8]/a/@href"
               }, "imageUrl9": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@class='images-container']//div[@id='ProductThumbsSlider-product-template']/div/div/div[9]/a/@href"
               }, "imageUrl10": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@class='images-container']//div[@id='ProductThumbsSlider-product-template']/div/div/div[10]/a/@href"
               }, "imageUrl11": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@class='images-container']//div[@id='ProductThumbsSlider-product-template']/div/div/div[11]/a/@href"
               }, "imageUrl12": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@class='images-container']//div[@id='ProductThumbsSlider-product-template']/div/div/div[12]/a/@href"
               }, "product_name": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "concat(//h1[@itemprop='name']/text(), ' - ', ./@data-sku)"
               }, "variant_size": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "substring-after(substring-before(substring-after(./text(),'/'),'-'),'/')"
               }, "variant_color": {
                   "index": "0", "rules": "noHtml noNewLines strip", "xpath": "substring-before(./text(),'/')"
               }, "variant_prize": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "substring-after(substring-before(./text(),'USD'),'-')"
               }, "variant_length": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "substring-before(substring-after(./text(),'/'),'/')"
               }
           }
           }
           , 'test_site')
