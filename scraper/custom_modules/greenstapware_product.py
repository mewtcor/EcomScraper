from scraper.products_extractor import ProductsExtractor
import lxml.html.clean as clean
import collections
import json
import time


class GreenstapwareProductExtractor(ProductsExtractor):
    def __init__(self, http_tools):
        self.http_tools = http_tools

    def run(self, url, page_html, json_cfg, website_name):
        self.url = url
        self.page_html = page_html
        self.json_cfg = json_cfg
        self.website_name = website_name
        self.tree = self.build_tree()
        self.cleaner = clean.Cleaner(safe_attrs_only=True, style=False, page_structure=False, safe_attrs=frozenset())

        base_product = self.create_product_object()

        cur_webdriver = self.http_tools.dynamic_scraper.current_webdriver
        option_trs = cur_webdriver.find_elements_by_xpath("//table[@class='variations']//tr")
        variants = []
        for option_tr in option_trs:
            option_select_elements = option_tr.find_elements_by_xpath("./td[@class='value']/select/option")[1:]
            options = []
            for index, _ in enumerate(option_select_elements):
                options.append(index)
            variants.append(options)

        if variants:
            base_product.variants = []
            combinations = self.get_combinations(variants)
            for combination in combinations:

                additional = self.set_combination(combination)
                time.sleep(3)
                sku = cur_webdriver.find_element_by_xpath("//span[@class='sku']").text
                image_url = cur_webdriver. \
                    find_element_by_xpath("//figure[@class='woocommerce-product-gallery__wrapper']/div[1]/a/img"). \
                    get_attribute('src')
                base_product.variants.append(self.get_variant_details(url, sku, additional, image_url))

        return base_product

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

    def get_combinations(self, option_set_rows: list, combinations=[], row_index=0, combination_row=[]):
        option_set_row = option_set_rows[row_index]
        for i in range(len(option_set_row)):
            combination_row.append(option_set_row[i])
            if row_index < len(option_set_rows) - 1:
                self.get_combinations(option_set_rows, combinations, row_index + 1, combination_row)
            else:
                combinations.append(combination_row.copy())
            combination_row.pop()
        return combinations

    def set_combination(self, combination):
        advanced = {}
        cur_webdriver = self.http_tools.dynamic_scraper.current_webdriver
        variants_div = cur_webdriver.find_elements_by_xpath("//table[@class='variations']/tbody/tr")
        for variant_index, variant_div in enumerate(variants_div):
            variant_name = variant_div.find_element_by_xpath("./td[@class='label']").text
            option_select_elements = variant_div.find_elements_by_xpath("./td[@class='value']/select/option")[1:]
            for index, option_select in enumerate(option_select_elements):
                if index == combination[variant_index]:
                    option_name = option_select.get_attribute('value')
                    option_select.click()
                    advanced[self.clean_additional_name(variant_name)] = option_name

        return advanced


if __name__ == '__main__':
    import scraper.http_tools

    url = 'https://greenstapware.com/shop/basin-wastes/pop-up-basin-waste-brushed-nickel/'
    ht = scraper.http_tools.HttpTools()
    ps, _,_ = ht.get_page_html(url, use_selenium=True)

    xe = GreenstapwareProductExtractor(ht)
    xe.run(url, ps,
           {
               "variant_settings": {
                   "rules": "noHtml noNewLines strip", "xpath": "//span[@class='sku']", "product_code": "./text()"
               }, "product_selectors": {
               "name": {
                   "rules": "noHtml noNewLines strip", "xpath": "//h1[@class='product_title entry-title']/text()",
                   "kwargs": ""
               }, "category1": {
                   "rules": "noHtml noNewLines strip", "xpath": "//span[contains(text(),'Category:')]/a/text()",
                   "kwargs": ""
               }, "category2": {
                   "rules": "noHtml noNewLines strip", "xpath": "", "kwargs": ""
               }, "description": {
                   "rules": "noHtml noNewLines strip cleanStyle cleanTables",
                   "xpath": "//h2[contains(text(),'Description')]/following-sibling::p", "kwargs": {
                       "multiline": True
                   }
               }, "image_file_name_1": {
                   "rules": "noNewLines strip", "xpath": "//img[@class='zoomImg']/@src", "kwargs": ""
               }
           }, "additional_selectors": {
               "room": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//span[contains(text(),'Room:')]/a/text()"
               }, "range": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//span[contains(text(),'Range:')]/a/text()"
               }, "finish": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//td[@class='value']/select/option/@value"
               }
           }
           }
    , 'test_site')
