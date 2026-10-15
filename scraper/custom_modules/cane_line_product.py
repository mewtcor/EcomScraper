from scraper.products_extractor import ProductsExtractor
import lxml.html.clean as clean
import collections
import json
import time



class CaneLineProductExtractor(ProductsExtractor):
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

        time.sleep(2)
        adv_button = cur_webdriver.find_elements_by_xpath("//a[@id='CybotCookiebotDialogBodyLevelButtonLevelOptinAllowAll']")
        if adv_button:
            adv_button[0].click()

        time.sleep(2)

        adv_button2 = cur_webdriver.find_elements_by_xpath("//*[text() = 'No thanks, stay here']")
        if adv_button2:
            adv_button2[0].click()

        time.sleep(2)

        # adv_iframe = cur_webdriver.find_elements_by_xpath("//anchor[position()=1]//span[position()=3]/iframe")
        # if adv_iframe:
        #     iframe = adv_iframe[0]
        #     cur_webdriver.switch_to.frame(iframe)
        #     cur_webdriver.implicitly_wait(10)
        #     close_button = cur_webdriver.find_elements_by_xpath("//div[@data-sn-type='close']")
        #     if close_button:
        #         close_button[0].click()
        #
        #     cur_webdriver.switch_to.default_content()
        #
        #     time.sleep(2)
        #
        # adv_iframe2 = cur_webdriver.find_elements_by_xpath('//anchor/span[position()=2]/iframe')
        # if adv_iframe2:
        #     iframe = adv_iframe2[0]
        #
        #     cur_webdriver.switch_to.frame(iframe)
        #     cur_webdriver.implicitly_wait(10)
        #     close_button = cur_webdriver.find_elements_by_xpath("//div[@data-sn-type='close']")
        #     if close_button:
        #         if close_button[0].is_displayed():
        #             close_button[0].click()
        #
        #     cur_webdriver.switch_to.default_content()
        #
        #     time.sleep(2)




        option_divs = cur_webdriver.find_elements_by_xpath("//div[contains(@class, 'selector-wrapper')]")
        variants = []
        for option_div in option_divs:
            option_select_elements = option_div.find_elements_by_xpath(".//ul/li")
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
                sku = cur_webdriver.find_element_by_xpath("//span[@class='sku-wrapper__sku']").text
                price = cur_webdriver.find_element_by_xpath("//div[@class='product-detail__title-area hidden-mob']//span[@class='theme-money']").text
                additional["price"] = price

                images_urls = []
                image_paths = ["//a[@class='product-image__link']",
                               "//a[@class='product-image__link']/parent::div/following-sibling::div[1]/div[2]/a",
                               "//a[@class='product-image__link']/parent::div/following-sibling::div[1]/div[3]/a",
                               "//a[@class='product-image__link']/parent::div/following-sibling::div[1]/div[4]/a",
                               "//a[@class='product-image__link']/parent::div/following-sibling::div[1]/div[5]/a"]
                for xpath in image_paths:
                    image_link = self.get_image_link(cur_webdriver, xpath)
                    if image_link:
                        images_urls.append(image_link)

                base_product.variants.append(self.get_variant_details(url, sku, additional, images_urls))

        return base_product

    def get_image_link(self, driver, xpath):
        try:
            elem = driver.find_element_by_xpath(xpath)
            link = elem.get_attribute('href')
            if '?' in link:
                link = link.split('?')[0]
                return link
        except:
            return None



    def get_variant_details(self, link, sku, additional, image_url):
        variant_nt = collections.namedtuple('variants', 'option_type, product_code, additional, url, images, name')
        variant_nt.url = link
        variant_nt.option_type = 'S'  # This is not platform agnostic
        variant_nt.product_code = sku
        variant_nt.additional = json.dumps(additional)

        variant_nt.images = image_url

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

    def get_text_node(self, web_element):
        text = web_element.text.strip()
        childrens = web_element.find_elements_by_xpath('./*')
        for child in childrens:
            text = text.replace(child.text, "").strip()

        return text

    def set_combination(self, combination):
        advanced = {}

        #by default
        for additional_selector in self.json_cfg.get('additional_selectors', {}):
            advanced[additional_selector] = self.selector(
                self.json_cfg['additional_selectors'][additional_selector]['xpath'],
                self.json_cfg['additional_selectors'][additional_selector]['rules'],
                index=self.json_cfg['additional_selectors'][additional_selector]['index'],
                **self.json_cfg['additional_selectors'][additional_selector].get('kwargs', {}) or {})

        cur_webdriver = self.http_tools.dynamic_scraper.current_webdriver
        variants_div = cur_webdriver.find_elements_by_xpath("//div[contains(@class, 'selector-wrapper')]")
        for variant_index, variant_div in enumerate(variants_div):
            variant_name = self.get_text_node(variant_div.find_element_by_xpath("./label"))
            variant_name = variant_name.replace('1. Choose', '').replace('2. Choose', '').strip()
            option_select_elements = variant_div.find_elements_by_xpath("./ul/li")
            for index, option_select in enumerate(option_select_elements):
                if index == combination[variant_index]:
                    option_name = option_select.text
                    option_select.click()
                    advanced[self.clean_additional_name(variant_name)] = option_name

        return advanced





if __name__ == '__main__':

    import scraper.http_tools

    #url = 'https://cane-line.com/collections/outdoor-furniture-covers/products/cover-10-suitable-for-dining-tables-up-to-160-cm-incl-chairs-5610'
    #url = 'https://cane-line.com/collections/indoor-bar-tables/products/cut-bar-table-11501'
    url = 'https://cane-line.com/collections/outdoor-dining-chairs/products/breeze-chair-5467'
    url = 'https://cane-line.com/collections/indoor-footstools/products/divine-footstool-8320'
    url = 'https://cane-line.com/products/conic-lounge-wcane-line-airtouch-cushion-2'
    url = 'https://cane-line.com/collections/indoor-dining-tables/products/pure-tafelbasis-200x100-cm-aluminium-indoor-5085'
    ht = scraper.http_tools.HttpTools()
    ps, _, _ = ht.get_page_html(url, use_selenium=True)

    xe = CaneLineProductExtractor(ht)
    xe.run(url, ps,
           {
               "variant_settings": {
                   "rules": "noHtml noNewLines strip", "xpath": "//span[@class='sku-wrapper__sku']",
                   "product_code": "//span[@class='sku-wrapper__sku']/text()"
               }, "product_selectors": {
               "name": {
                   "rules": "noHtml noNewLines strip", "xpath": "//h1[@class='product-detail__title']/text()",
                   "kwargs": ""
               }, "category1": {
                   "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@class='breadcrumbs']//div[@class='page-width']/ul/li[2]/a/span/text()", "kwargs": ""
               }, "category2": {
                   "rules": "noHtml noNewLines strip", "xpath": "", "kwargs": ""
               }, "description": {
                   "rules": "noHtml noNewLines strip cleanStyle cleanTables", "xpath": "//div[@id='tab1']", "kwargs": {
                       "multiline": True
                   }
               }, "image_file_name_1": {
                   "rules": "noNewLines strip",
                   "xpath": "substring-before(//a[@class='product-image__link']/@href,'?')", "kwargs": ""
               }, "image_file_name_2": {
                   "rules": "noNewLines strip",
                   "xpath": "substring-before(//a[@class='product-image__link']/parent::div/following-sibling::div[1]/div[2]/a/@href,'?')",
                   "kwargs": ""
               }, "image_file_name_3": {
                   "rules": "noNewLines strip",
                   "xpath": "substring-before(//a[@class='product-image__link']/parent::div/following-sibling::div[1]/div[3]/a/@href,'?')",
                   "kwargs": ""
               }, "image_file_name_4": {
                   "rules": "noNewLines strip",
                   "xpath": "substring-before(//a[@class='product-image__link']/parent::div/following-sibling::div[1]/div[4]/a/@href,'?')",
                   "kwargs": ""
               }, "image_file_name_5": {
                   "rules": "noNewLines strip",
                   "xpath": "substring-before(//a[@class='product-image__link']/parent::div/following-sibling::div[1]/div[5]/a/@href,'?')",
                   "kwargs": ""
               }
           }, "additional_selectors": {
               "type": {
                   "index": "0", "rules": "noHtml noNewLines strip", "xpath": "//a[@class='type-wrapper__type']/text()"
               }, "Color": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "substring-after(//span[@class='variant-option-title']/text(),', ')"
               }, "Depth": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@id='tab2']/p/b[text()='Depth:']/following-sibling::text()"
               }, "Frame": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@id='tab2']//table//tr/td[1]/strong[text()!='Downloads' and text()='Frame']/parent::td/following-sibling::td/text()"
               }, "Width": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@id='tab2']/p/b[text()='Width:']/following-sibling::text()"
               }, "price": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@class='product-detail__title-area hidden-mob']//span[@class='theme-money']/text()"
               }, "video": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@class='rte__video-wrapper']/iframe/@src"
               }, "Add_on": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@id='tab2']//table//tr/td[1]/strong[text()!='Downloads' and text()='Add-on']/parent::td/following-sibling::td/text()"
               }, "Covers": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@id='tab2']//table//tr/td[1]/strong[text()!='Downloads' and text()='Covers']/parent::td/following-sibling::td/text()"
               }, "Fabric": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@id='tab2']//table//tr/td[1]/strong[text()!='Downloads' and text()='Fabric']/parent::td/following-sibling::td/text()"
               }, "Height": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@id='tab2']/p/b[text()='Height:']/following-sibling::text()"
               }, "Series": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@id='tab2']//table//tr/td[1]/strong[text()!='Downloads' and text()='Category']/parent::td/following-sibling::td/text()"
               }, "Weight": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@id='tab2']/p/b[text()='Weight:']/following-sibling::text()"
               }, "manual": {
                   "index": "0", "rules": "noHtml noNewLines strip", "xpath": "//a[contains(text(),'manual')]/@href"
               }, "image_6": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "substring-before(//div[contains(@class,'product-thumbnails product-thumbnails--inline product-thumbnails--desktop medium-down--show slick--dots-underneath')]/div[6]/a/@href,'?')"
               }, "image_7": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "substring-before(//div[contains(@class,'product-thumbnails product-thumbnails--inline product-thumbnails--desktop medium-down--show slick--dots-underneath')]/div[7]/a/@href,'?')"
               }, "image_8": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "substring-before(//div[contains(@class,'product-thumbnails product-thumbnails--inline product-thumbnails--desktop medium-down--show slick--dots-underneath')]/div[8]/a/@href,'?')"
               }, "image_9": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "substring-before(//div[contains(@class,'product-thumbnails product-thumbnails--inline product-thumbnails--desktop medium-down--show slick--dots-underneath')]/div[9]/a/@href,'?')"
               }, "Diameter": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@id='tab2']/p/b[text()='Diameter:']/following-sibling::text()"
               }, "Material": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@id='tab2']//table//tr/td[1]/strong[text()!='Downloads' and text()='Material']/parent::td/following-sibling::td/text()"
               }, "image_10": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "substring-before(//div[contains(@class,'product-thumbnails product-thumbnails--inline product-thumbnails--desktop medium-down--show slick--dots-underneath')]/div[10]/a/@href,'?')"
               }, "image_11": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "substring-before(//div[contains(@class,'product-thumbnails product-thumbnails--inline product-thumbnails--desktop medium-down--show slick--dots-underneath')]/div[11]/a/@href,'?')"
               }, "image_12": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "substring-before(//div[contains(@class,'product-thumbnails product-thumbnails--inline product-thumbnails--desktop medium-down--show slick--dots-underneath')]/div[12]/a/@href,'?')"
               }, "image_13": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "substring-before(//div[contains(@class,'product-thumbnails product-thumbnails--inline product-thumbnails--desktop medium-down--show slick--dots-underneath')]/div[13]/a/@href,'?')"
               }, "image_14": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "substring-before(//div[contains(@class,'product-thumbnails product-thumbnails--inline product-thumbnails--desktop medium-down--show slick--dots-underneath')]/div[14]/a/@href,'?')"
               }, "image_15": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "substring-before(//div[contains(@class,'product-thumbnails product-thumbnails--inline product-thumbnails--desktop medium-down--show slick--dots-underneath')]/div[15]/a/@href,'?')"
               }, "image_16": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "substring-before(//div[contains(@class,'product-thumbnails product-thumbnails--inline product-thumbnails--desktop medium-down--show slick--dots-underneath')]/div[16]/a/@href,'?')"
               }, "image_17": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "substring-before(//div[contains(@class,'product-thumbnails product-thumbnails--inline product-thumbnails--desktop medium-down--show slick--dots-underneath')]/div[17]/a/@href,'?')"
               }, "image_18": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "substring-before(//div[contains(@class,'product-thumbnails product-thumbnails--inline product-thumbnails--desktop medium-down--show slick--dots-underneath')]/div[18]/a/@href,'?')"
               }, "image_19": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "substring-before(//div[contains(@class,'product-thumbnails product-thumbnails--inline product-thumbnails--desktop medium-down--show slick--dots-underneath')]/div[19]/a/@href,'?')"
               }, "image_20": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "substring-before(//div[contains(@class,'product-thumbnails product-thumbnails--inline product-thumbnails--desktop medium-down--show slick--dots-underneath')]/div[20]/a/@href,'?')"
               }, "Table top": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@id='tab2']//table//tr/td[1]/strong[text()!='Downloads' and text()='Table top']/parent::td/following-sibling::td/text()"
               }, "Seat_depth": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@id='tab2']/p/b[text()='Seat depth:']/following-sibling::text()"
               }, "Seat_height": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@id='tab2']/p/b[text()='Seat height:']/following-sibling::text()"
               }, "Armrest_height": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@id='tab2']/p/b[text()='Armrest height:']/following-sibling::text()"
               }, "Table materials": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@id='tab2']//table//tr/td[1]/strong[text()!='Downloads' and text()='Table materials']/parent::td/following-sibling::td/text()"
               }, "technical_sheets": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//a[contains(text(),'Technical sheets')]/@href"
               }, "product_image_single": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "substring-before(substring-after(//a[@class='product-image__link']//div[contains(@class,'rimage-wrapper')]/img/@srcset,'1728w, '),' 2048w')"
               }, "QuickDry and Airflow systems": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@id='tab2']//table//tr/td[1]/strong[text()!='Downloads' and text()='QuickDry & Airflow systems']/parent::td/following-sibling::td/text() | //div[@id='tab2']//table//tr/td[1]/strong[text()!='Downloads' and text()='QuickDry & Airflow System']/parent::td/following-sibling::td/text() | //div[@id='tab2']//table//tr/td[1]/strong[text()!='Downloads' and text()='QuickDry and Airflow Systems']/parent::td/following-sibling::td/text() | //div[@id='tab2']//table//tr/td[1]/strong[text()!='Downloads' and text()='Quickdry and Airflow systems']/parent::td/following-sibling::td/text()"
               }
           }
           }
           , 'test_site')
