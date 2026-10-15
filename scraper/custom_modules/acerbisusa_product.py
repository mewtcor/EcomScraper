import collections
import json
import time
from scraper import logger
import lxml.html.clean as clean

from scraper.products_extractor import ProductsExtractor


class AcerbisusaProductExtractor(ProductsExtractor):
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

        #test
        # self.set_general_combination([3,0, 2])
        #
        # time.sleep(3)
        #
        # self.get_colors_and_sizes(base_product, cur_webdriver, url)

        #models
        general_divs = cur_webdriver.find_elements_by_xpath("//div[contains(@class, 'prod-make')]")
        if general_divs:
            self.log(f'Getting models')
            gen_variants = []
            general_div = general_divs[0]
            general_select_elements = general_div.find_elements_by_xpath(".//select/option")
            for gen_index, elem in enumerate(general_select_elements):
                if url == 'https://www.acerbisusa.com/p94753-fuel-tanks' and elem.text not in ['HONDA', 'KAWASAKI', 'HUSQVARNA']:
                    continue
                elem.click()
                time.sleep(3)
                model_div = cur_webdriver.find_elements_by_xpath("//div[contains(@class, 'prod-model')]")[0]# or contains(@class, 'prod-year')]")"
                model_select_elements = model_div.find_elements_by_xpath(".//select/option")[1:]
                for model_index, elem in enumerate(model_select_elements):
                    elem.click()
                    time.sleep(3)
                    year_div = cur_webdriver.find_elements_by_xpath("//div[contains(@class, 'prod-year')]")[0]
                    year_select_elements = year_div.find_elements_by_xpath(".//select/option")[1:]
                    for year_index, elem in enumerate(year_select_elements):
                        if 'SELECT' not in elem.text:
                            gen_variants.append([gen_index, model_index, year_index])

            self.log(f'Got model variants: {str(len(gen_variants))}')

            for gen_variant in gen_variants:
                self.set_general_combination(gen_variant)

                time.sleep(3)

                self.get_colors_and_sizes(base_product, cur_webdriver, url)

        else:
            #colors and sizes
            self.get_colors_and_sizes(base_product, cur_webdriver, url)

        cur_webdriver.delete_all_cookies()

        return base_product

    def log(self, message):
        logger.log_to_console(logger.ERROR, 'PRODUCT_EXTRACTOR', -1,
                              message,
                              self.website_name)

    def get_colors_and_sizes(self, base_product, cur_webdriver, url):
        self.log('Getting colors and sizes')
        option_divs = cur_webdriver.find_elements_by_xpath(
            "//div[(contains(@class, 'prod-color') or contains(@class, 'prod-size')) and not(contains(@style, 'display: none;'))]")

        #check option divs
        checked_option_divs = []
        for option_div in option_divs:
            option_select_elements = option_div.find_elements_by_xpath(
                ".//ul/li[not(contains(@class, 'hiddens')) and not(contains(@style, 'display: none;'))]")

            if option_select_elements:
                checked_option_divs.append(option_div)

        if len(checked_option_divs) == 1:
            self.log('Found only colors')
            colors_div = option_divs[0]
            if colors_div.is_displayed():
                option_select_elements = colors_div.find_elements_by_xpath(".//ul/li[not(contains(@class, 'hiddens'))]")
                for option_select_element in option_select_elements:
                    option_select_element.click()
                    time.sleep(3)

                    self.page_html = cur_webdriver.page_source
                    self.tree = self.build_tree()
                    variant_tree = self.__variant_selector(self.json_cfg['variant_settings']['xpath'])[0]

                    base_product.variants.append(self.get_variant_details(url, variant_tree))
        else:
            variants = []
            for option_div in checked_option_divs:
                option_select_elements = option_div.find_elements_by_xpath(".//ul/li[not(contains(@class, 'hiddens')) and not(contains(@style, 'display: none;'))]")
                options = []
                for index, _ in enumerate(option_select_elements):
                    options.append(index)
                variants.append(options)
            if variants:
                base_product.variants = []
                combinations = self.get_combinations(variants)
                for combination in combinations:
                    self.set_combination(combination)
                    time.sleep(3)

                    self.page_html = cur_webdriver.page_source
                    self.tree = self.build_tree()
                    variant_tree = self.__variant_selector(self.json_cfg['variant_settings']['xpath'])[0]

                    base_product.variants.append(self.get_variant_details(url, variant_tree))
            else:
                self.page_html = cur_webdriver.page_source
                self.tree = self.build_tree()
                variant_tree = self.__variant_selector(self.json_cfg['variant_settings']['xpath'])[0]

                base_product.variants.append(self.get_variant_details(url, variant_tree))

    def get_variant_details(self, link, variant_tree):
        variant_nt = collections.namedtuple('variants', 'option_type, product_code, additional, url, images, name')
        variant_nt.url = link
        variant_nt.option_type = 'S'  # This is not platform agnostic

        if self.json_cfg.get('variant_settings') and self.json_cfg.get('variant_settings').get('product_code'):
            rules = self.json_cfg['variant_settings']['rules']

            variant_nt.product_code = self.selector(self.json_cfg['variant_settings']['product_code'],
                                                    rules,
                                                    input_tree=variant_tree,
                                                    **self.json_cfg['variant_settings'].get('kwargs', {}) or {})
        else:
            variant_nt.product_code = None



        if variant_nt.product_code:
            pass

        # TODO: Proper formatting of json
        variant_nt_additional_fields = {}
        for additional_selector in self.json_cfg.get('additional_selectors', {}):
            variant_nt_additional_fields[additional_selector] = self.selector(
                self.json_cfg['additional_selectors'][additional_selector]['xpath'],
                self.json_cfg['additional_selectors'][additional_selector]['rules'],
                input_tree=variant_tree,
                index=self.json_cfg['additional_selectors'][additional_selector]['index'],
                **self.json_cfg['additional_selectors'][additional_selector].get('kwargs', {}) or {})

        if not variant_nt_additional_fields:
            variant_nt.additional = None
        else:
            variant_nt.additional = json.dumps(variant_nt_additional_fields)

        variant_nt.images = self.create_variant_images(link)

        # TODO: Implement variant name extracting.
        if not isinstance(variant_nt.name, str):
            variant_nt.name = ""

        self.log(f'Got product {variant_nt.product_code} {str(variant_nt.additional)}')

        return variant_nt

    def __variant_selector(self, sel):
        return self.tree.xpath(sel)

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

    def get_text_node(self, web_element):
        text = web_element.text.strip()
        childrens = web_element.find_elements_by_xpath('./*')
        for child in childrens:
            text = text.replace(child.text, "").strip()

        return text

    def set_combination(self, combination):
        cur_webdriver = self.http_tools.dynamic_scraper.current_webdriver
        variants_div = cur_webdriver.find_elements_by_xpath("//div[(contains(@class, 'prod-color') or contains(@class, 'prod-size')) and not(contains(@style, 'display: none;'))]")
        for variant_index, variant_div in enumerate(variants_div):
            option_select_elements = variant_div.find_elements_by_xpath("./ul/li[not(contains(@class, 'hiddens')) and not(contains(@style, 'display: none;'))]")
            for index, option_select in enumerate(option_select_elements):
                if index == combination[variant_index] and option_select.is_displayed():
                    option_name = option_select.text
                    option_select.click()

    def set_general_combination(self, combination):
        cur_webdriver = self.http_tools.dynamic_scraper.current_webdriver

        general_divs = cur_webdriver.find_elements_by_xpath("//div[contains(@class, 'prod-make')]")
        if general_divs:
            gen_variants = []
            general_div = general_divs[0]
            general_select_elements = general_div.find_elements_by_xpath(".//select/option")
            for gen_index, elem in enumerate(general_select_elements):
                if gen_index == combination[0]:
                    elem.click()
                    time.sleep(3)
                    model_div = cur_webdriver.find_elements_by_xpath("//div[contains(@class, 'prod-model')]")[
                        0]  # or contains(@class, 'prod-year')]")"
                    model_select_elements = model_div.find_elements_by_xpath(".//select/option")[1:]
                    for model_index, elem in enumerate(model_select_elements):
                        if model_index == combination[1]:
                            elem.click()
                            time.sleep(3)
                            year_div = cur_webdriver.find_elements_by_xpath("//div[contains(@class, 'prod-year')]")[0]
                            year_select_elements = year_div.find_elements_by_xpath(".//select/option")[1:]
                            for year_index, elem in enumerate(year_select_elements):
                                if year_index == combination[2]:
                                    elem.click()
                                    return

if __name__ == '__main__':
    import scraper.http_tools

    #url = 'https://www.acerbisusa.com/p133194-fuel-tank-mount'
    #url = 'https://www.acerbisusa.com/p329223-fuel-tank-filter-acerbis-tanks'
    url = 'https://www.acerbisusa.com/p94753-fuel-tanks'


    #url = 'https://www.acerbisusa.com/p214424-mx-track-pant'
    #url = 'https://www.acerbisusa.com/p27542-front-fender'
    #url = 'https://www.acerbisusa.com/p11090-impact-evo-3-0-knee-guards'
    ht = scraper.http_tools.HttpTools()
    ps, _, _ = ht.get_page_html(url, use_selenium=True)

    xe = AcerbisusaProductExtractor(ht)
    xe.run(url, ps,
           {
               "variant_settings": {
                   "rules": "noHtml noNewLines strip", "xpath": "//span[@class='category-sku']",
                   "product_code": "./text()"
               }, "product_selectors": {
               "name": {
                   "rules": "noHtml noNewLines strip", "xpath": "//form[@name='product']//h2/text()", "kwargs": ""
               }, "category1": {
                   "rules": "noHtml noNewLines strip", "xpath": "//ul[@class='breadcrumbs']/li[2]/a/text()",
                   "kwargs": ""
               }, "category2": {
                   "rules": "noHtml noNewLines strip", "xpath": "//ul[@class='breadcrumbs']/li[3]/a/text()",
                   "kwargs": ""
               }, "description": {
                   "rules": "noNewLines strip cleanStyle cleanTables",
                   "xpath": "//div[@class='custom descr hidden descr-open']", "kwargs": {
                       "multiline": True
                   }
               }, "image_file_name_1": {
                   "rules": "noNewLines strip",
                   "xpath": "//div[@class='image-view']/a/@href | //div[@class='image-view image_scale']/a/@href",
                   "kwargs": ""
               }
           }, "additional_selectors": {
               "make": {
                   "index": "0", "rules": "noHtml noNewLines strip", "xpath": "//select[@name='make']/option[@selected]/text()"
               }, "year": {
                   "index": "0", "rules": "noHtml noNewLines strip", "xpath": "//select[@name='year']/option[@selected]/text()"
               }, "model": {
                   "index": "0", "rules": "noHtml noNewLines strip", "xpath": "//select[@name='model']/option[@selected]/text()"
               }, "price": {
                   "index": "0", "rules": "noHtml noNewLines strip", "xpath": "//span[@class='price-active']/text()"
               }, "install_instructions": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//h3[text()='Install Instructions']/following-sibling::a/@href"
               }
           }
           }
           , 'test_site')
