import collections
import json
import time
from selenium.webdriver.common.by import By
from scraper import logger
import lxml.html.clean as clean

from scraper.products_extractor import ProductsExtractor


class SuryaProductExtractor(ProductsExtractor):
    def __init__(self, http_tools):
        self.http_tools = http_tools

    def run(self, url, page_html, json_cfg, website_name):
        self.url = url
        # self.page_html = page_html
        self.json_cfg = json_cfg
        self.website_name = website_name
        self.cleaner = clean.Cleaner(safe_attrs_only=True, style=False, page_structure=False, safe_attrs=frozenset())
        cur_webdriver = self.http_tools.dynamic_scraper.current_webdriver
        self.page_html = cur_webdriver.page_source
        self.tree = self.build_tree()
        base_product = self.create_product_object()

        # try:
        #     main_image = cur_webdriver.find_element_by_xpath("//div[@class='col-left']/div[1]/a/img").get_attribute('src')
        #     logger.log_to_console(logger.ERROR, 'PRODUCT_EXTRACTOR', -1, f'main image url: {main_image}', self.website_name)
        # except Exception as err:
        #     logger.log_to_console(logger.ERROR, 'PRODUCT_EXTRACTOR', -1, f'{err}', self.website_name)
        for variant in base_product.variants:
            for i in range(len(variant.images)):
                variant.images[i] = variant.images[i].replace('\\','/')
            logger.log_to_console(logger.ERROR, 'PRODUCT_EXTRACTOR', -1, f'variant images: {variant.images}', self.website_name)
        for add_ind in range(len(base_product.variants)):
            base_product.variants[add_ind].additional = base_product.variants[add_ind].additional.replace(r'\\', r'/')

        return base_product

if __name__ == '__main__':
    import scraper.http_tools

    url1 = 'https://surya.com/Accent-Furniture/Poufs/Frontier-(1)/POUF-150'
    url2 = 'https://surya.com/Rugs/Genesis/GNS-2301/'
    url3 = 'https://surya.com/Rugs/Anaheim/AHM-2301/'
    url1 = 'https://surya.com/Bedding/Rhythm/RTM-1000'
    ht = scraper.http_tools.HttpTools()
    ps, _, _ = ht.get_page_html(url1, use_selenium=True)

    xe = SuryaProductExtractor(ht)
    xe.run(url1, ps,
           {
               "variant_settings": {
                   "rules": "noHtml noNewLines strip", "xpath": "//table[@class='skusChart']//tr[position()>1]",
                   "product_code": "./td[1]/text()[2]"
               }, "product_selectors": {
               "name": {
                   "rules": "noHtml noNewLines strip", "xpath": "//div[@data-info='product']/h1/span/text()",
                   "kwargs": ""
               }, "category1": {
                   "rules": "noHtml noNewLines strip", "xpath": "//div[@class='breadcrumbs']//a[2]/text()", "kwargs": ""
               }, "category2": {
                   "rules": "noHtml noNewLines strip", "xpath": "//div[@class='breadcrumbs']//a[3]/text()", "kwargs": ""
               }, "description": {
                   "rules": "noHtml noNewLines strip cleanStyle cleanTables",
                   "xpath": "//div[@class='tab-info-container']/div/h1/following-sibling::*", "kwargs": {
                       "regex": "<img[^>]+."
                   }
               }, "image_file_name_1": {
                   "rules":"noHtml strip replaceSrc","xpath":"//div[@class='col-left']/div[1]/a/img/@src","kwargs":{"new":"/", "old":"\\" }
               }, "image_file_name_2": {
                   "rules": "noNewLines strip",
                   "xpath": "//div[@id='MainImageProduct']/following-sibling::div[1]//ul/a[2]/img/@src", "kwargs": ""
               }, "image_file_name_3": {
                   "rules": "noNewLines strip",
                   "xpath": "//div[@id='MainImageProduct']/following-sibling::div[1]//ul/a[3]/img/@src", "kwargs": ""
               }, "image_file_name_4": {
                   "rules": "noNewLines strip",
                   "xpath": "//div[@id='MainImageProduct']/following-sibling::div[1]//ul/a[4]/img/@src", "kwargs": ""
               }, "image_file_name_5": {
                   "rules": "noNewLines strip",
                   "xpath": "//div[@id='MainImageProduct']/following-sibling::div[1]//ul/a[5]/img/@src", "kwargs": ""
               }
           }, "additional_selectors": {
               "imageUrl6": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@id='MainImageProduct']/following-sibling::div[2]//ul/a[1]/img/@src"
               }, "imageUrl7": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@id='MainImageProduct']/following-sibling::div[2]//ul/a[2]/img/@src"
               }, "imageUrl8": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@id='MainImageProduct']/following-sibling::div[2]//ul/a[3]/img/@src"
               }, "imageUrl9": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@id='MainImageProduct']/following-sibling::div[2]//ul/a[4]/img/@src"
               }, "imageUrl10": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@id='MainImageProduct']/following-sibling::div[2]//ul/a[5]/img/@src"
               }, "quantity_in_stock": {
                   "index": "0", "rules": "noHtml noNewLines strip", "xpath": "./td[3]"
               }, "quantity_over_2_months": {
                   "index": "0", "rules": "noHtml noNewLines strip", "xpath": "./td[6]"
               }, "quantity_within_30_days": {
                   "index": "0", "rules": "noHtml noNewLines strip", "xpath": "./td[4]"
               }, "quantity_within_2_months": {
                   "index": "0", "rules": "noHtml noNewLines strip", "xpath": "./td[5]"
               }, "shipping_dimensions_weight": {
                   "index": "0", "rules": "noHtml noNewLines strip", "xpath": "./td[2]"
               }
           }
           }
           , 'test_site')