from scraper.products_extractor import ProductsExtractor
import collections
import time
import json
import selenium.common.exceptions


class FuelbeltProductExtractor(ProductsExtractor):
    def __init__(self, http_tools):
        self.http_tools = http_tools

    def test(self):
        pass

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
        variants_div = self.http_tools.dynamic_scraper.current_webdriver. \
            find_elements_by_xpath("//div[@class='product-styles']/div")

        variants_div.remove(variants_div[1])

        for variant_index, variant_div in enumerate(variants_div):
            self.http_tools.dynamic_scraper.current_webdriver.execute_script(
                "window.scroll({top: (document.getElementsByClassName('product--detail--colors color-swatches')[0].getBoundingClientRect().top + window.scrollY)-300})")
            time.sleep(1)

            try:
                select = variant_div.find_element_by_tag_name('select')
                options = select.find_elements_by_tag_name('option')[1:]
            except selenium.common.exceptions.NoSuchElementException:
                options = variant_div.find_elements_by_xpath('./span')

            for option_index, option in enumerate(options):
                if option_index == combination[variant_index]:
                    option.click()

    def create_variant_objects(self):
        def get_variant_details(link, variant_tree=None, specific_product_code_xpath=None):
            variant_nt = collections.namedtuple('variants', 'option_type, product_code, additional, url, images, name')
            variant_nt.url = link
            variant_nt.option_type = 'S'  # This is not platform agnostic

            if self.json_cfg.get('variant_settings') and self.json_cfg.get('variant_settings').get('product_code'):
                rules = self.json_cfg['variant_settings']['rules']
                rules += ' cleanProductCode'

                if specific_product_code_xpath:
                    variant_nt.product_code = self.selector(specific_product_code_xpath,
                                                            rules,
                                                            input_tree=variant_tree,
                                                            **self.json_cfg['variant_settings'].get('kwargs', {}) or {})
                else:
                    variant_nt.product_code = self.selector(self.json_cfg['variant_settings']['product_code'],
                                                            rules,
                                                            input_tree=variant_tree,
                                                            **self.json_cfg['variant_settings'].get('kwargs',
                                                                                                      {}) or {})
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

            return variant_nt

        return_list = []

        # custom
        variants_div = self.http_tools.dynamic_scraper.current_webdriver. \
            find_elements_by_xpath("//div[@class='product-styles']/div")

        if variants_div:
            variants_div.remove(variants_div[1])

            variant_rows = []
            for variant_div in variants_div:
                try:
                    select = variant_div.find_element_by_tag_name('select')
                    options = select.find_elements_by_tag_name('option')[1:]
                except selenium.common.exceptions.NoSuchElementException:
                    options = variant_div.find_elements_by_xpath('./span')

                option_rows = []
                for index, option in enumerate(options):
                    option_rows.append(index)
                variant_rows.append(option_rows)

            combinations = self.get_combinations(variant_rows)

            self.http_tools.dynamic_scraper.current_webdriver.execute_script(
                "window.scroll({top: (document.getElementsByClassName('product--detail--colors color-swatches')[0].getBoundingClientRect().top + window.scrollY)-300})")
            time.sleep(1)

            for combination in combinations:
                print(f'Use combination {combination}')
                self.set_combination(combination)
                time.sleep(2)
                sku = self.http_tools.dynamic_scraper.current_webdriver.find_element_by_xpath("//span[@name='sku']")
                print(f'find SKU: {sku.text}')

                self.page_html = self.http_tools.dynamic_scraper.current_webdriver.page_source
                self.tree = self.build_tree()
                return_list.append(get_variant_details(self.url))
        else:
            return_list = [get_variant_details(self.url)]

        return return_list

