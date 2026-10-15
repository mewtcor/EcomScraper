from scraper.products_extractor import ProductsExtractor
import lxml.html.clean as clean
import collections
import json
import time


class LaurajanelleProductExtractor(ProductsExtractor):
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
        time.sleep(3)
        option_divs = cur_webdriver.find_elements_by_xpath("//table[@class='variations']/tbody/tr")
        variants = []
        for option_div in option_divs:
            option_name = option_div.find_elements_by_xpath("./td[@class='label']")[0].text
            option_div_elements = option_div.find_elements_by_xpath("./td[@class='value']/div/div")
            options = []
            for index, _ in enumerate(option_div_elements):
                options.append(index)
            if not options:
                option_select_elements = option_div.find_elements_by_xpath("./td[@class='value']/select/option")
                for index, _ in enumerate(option_select_elements):
                    options.append(index)

            variants.append(options)

        if variants:
            base_product.variants = []
            combinations = self.get_combinations(variants)
            for combination in combinations:
                print(f'Use combination {combination}')
                additional = self.set_combination(combination, cur_webdriver)
                time.sleep(5)
                sku = cur_webdriver.find_element_by_xpath("//span[@class='sku']").text
                image_url = cur_webdriver.\
                    find_element_by_xpath("//figure[@class='woocommerce-product-gallery__wrapper']/div[1]//img").\
                    get_attribute('src')
                base_product.variants.append(self.get_variant_details(url, sku, additional, image_url))

        return base_product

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

    def set_combination(self, combination, cur_webdriver):
        details_elems = cur_webdriver.find_elements_by_xpath("//div[@class='product-detail-list' and position()=3]")
        features_elems = cur_webdriver.find_elements_by_xpath("//div[@class='product-detail-list' and position()=2]")
        materials_elems = cur_webdriver.find_elements_by_xpath("//div[@class='product-detail-list' and position()=1]")

        advanced = {
            'price': cur_webdriver.find_element_by_xpath("//p[@class='price']/span").text,
            'features': features_elems[0].text if features_elems else '',
            'materials': materials_elems[0].text if materials_elems else '',
            'details': details_elems[0].text if details_elems else '',
        }
        variants_div = cur_webdriver.find_elements_by_xpath("//table[@class='variations']/tbody/tr")
        for variant_index, variant_div in enumerate(variants_div):
            variant_name = variant_div.find_elements_by_xpath("./td[@class='label']")[0].text.lower()
            option_div_elements = variant_div.find_elements_by_xpath("./td[@class='value']/div/div")
            if option_div_elements:
                for index, option_div in enumerate(option_div_elements):
                    if index == combination[variant_index]:
                        option_name = option_div.get_attribute('data-value')
                        if 'selected' not in option_div.get_attribute('class'):
                            option_div.click()
                        advanced[variant_name] = option_name
            else:
                option_select_elements = variant_div.find_elements_by_xpath("./td[@class='value']/select/option")
                for index, option_select in enumerate(option_select_elements):
                    if index == combination[variant_index]:
                        option_name = option_select.get_attribute('value')
                        option_select.click()
                        advanced[variant_name] = option_name

        return advanced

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

    url = 'https://laurajanelle.com/shop/apparel/asymmetric-tunic/'
    http_tools = scraper.http_tools.HttpTools()

    l = LaurajanelleProductExtractor(http_tools)
    config = {'variant_settings': {'rules': 'noHtml noNewLines strip', 'xpath': "//span[@class='sku']", 'product_code': './text()'}, 'product_selectors': {'name': {'rules': 'noHtml noNewLines strip', 'xpath': "//h1[@class='product_title entry-title']/text()", 'kwargs': ''}, 'category1': {'rules': 'noHtml noNewLines strip', 'xpath': "//nav[@class='woocommerce-breadcrumb']/a[2]/text()", 'kwargs': ''}, 'category2': {'rules': 'noHtml noNewLines strip', 'xpath': "//nav[@class='woocommerce-breadcrumb']/a[3]/text()", 'kwargs': ''}, 'description': {'rules': 'noHtml noNewLines strip cleanStyle cleanTables', 'xpath': "//div[@class='woocommerce-product-details__short-description']", 'kwargs': {'multiline': True}}, 'image_file_name_1': {'rules': 'noNewLines strip', 'xpath': "//figure[@class='woocommerce-product-gallery__wrapper']/div[1]//img/@src", 'kwargs': ''}, 'image_file_name_2': {'rules': 'noNewLines strip', 'xpath': "//figure[@class='woocommerce-product-gallery__wrapper']/div[2]/a/img/@src", 'kwargs': ''}, 'image_file_name_3': {'rules': 'noNewLines strip', 'xpath': "//figure[@class='woocommerce-product-gallery__wrapper']/div[3]/a/img/@src", 'kwargs': ''}, 'image_file_name_4': {'rules': 'noNewLines strip', 'xpath': "//figure[@class='woocommerce-product-gallery__wrapper']/div[4]/a/img/@src", 'kwargs': ''}, 'image_file_name_5': {'rules': 'noNewLines strip', 'xpath': "//figure[@class='woocommerce-product-gallery__wrapper']/div[5]/a/img/@src", 'kwargs': ''}, 'supplier_name': 'Laura Janelle'}, 'additional_selectors': {'color': {'index': '0', 'rules': 'noHtml noNewLines strip', 'xpath': "concat(//table[@class='woocommerce-product-attributes shop_attributes']//tr/td/p/a[1]/text(),//table[@class='woocommerce-product-attributes shop_attributes']//tr/td/p/a[2]/text(),//table[@class='woocommerce-product-attributes shop_attributes']//tr/td/p/a[3]/text(),//table[@class='woocommerce-product-attributes shop_attributes']//tr/td/p/a[4]/text(),//table[@class='woocommerce-product-attributes shop_attributes']//tr/td/p/a[5]/text(),//table[@class='woocommerce-product-attributes shop_attributes']//tr/td/p/a[6]/text())"}, 'price': {'index': '0', 'rules': 'noHtml noNewLines strip', 'xpath': "//p[@class='price']/span/text()"}, 'features': {'index': '0', 'rules': 'noHtml noNewLines strip', 'xpath': "//strong[contains(text(),'Details:')]/following-sibling::text()"}, 'materials': {'index': '0', 'rules': 'noHtml noNewLines strip', 'xpath': "//strong[contains(text(),'Materials:')]/following-sibling::text()"}}}
    html, _, _ = http_tools.get_page_html(url, use_selenium=True)
    l.run(url, html, config, 'ws')


