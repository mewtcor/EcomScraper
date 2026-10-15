import collections
import json
import time

from scraper.products_extractor import ProductsExtractor


class KoandailyProductExtractor(ProductsExtractor):
    def __init__(self, http_tools):
        self.http_tools = http_tools

    def create_variant_objects(self):

        def get_variant_details(link, variant_tree=None):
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

            custom_additional_elements = webdriver.find_elements_by_xpath('//div[@class=\'size-details-box\']/p/span')
            custom_additionals = [elem.text for elem in custom_additional_elements]
            size = None
            for custom_additional in custom_additionals:
                if 'US' in custom_additional:
                    name, value = custom_additional.split(':')
                    size = value.replace(';', '')
                if ':' in custom_additional:
                    name, value = custom_additional.split(':')
                    variant_nt_additional_fields[name] = value.replace(';', '')

            if size:
                variant_nt.product_code += size

            if not variant_nt_additional_fields:
                variant_nt.additional = None
            else:
                variant_nt.additional = json.dumps(variant_nt_additional_fields)

            variant_nt.images = self.create_variant_images(link)

            # TODO: Implement variant name extracting.
            if not isinstance(variant_nt.name, str):
                variant_nt.name = ""

            return variant_nt

        webdriver = self.http_tools.dynamic_scraper.current_webdriver
        time.sleep(3)
        adv = webdriver.find_element_by_xpath('//div[@class="welcome-modal"]//button')
        if adv and adv.is_displayed():
            try:
                adv.click()
                time.sleep(3)
            except:
                pass

        variant_list = webdriver.find_elements_by_xpath('//div[contains(@class, \'option-picker\') and position()>2]'
                                                        '//div[@class=\'option\']')
        if variant_list:
            return_list = []
            for variant in variant_list:
                webdriver.execute_script(f"window.scrollTo(0, {variant.location['y']}-300);")
                time.sleep(3)
                try:
                    variant.click()

                    time.sleep(3)
                    variant_list = webdriver.find_elements_by_xpath(
                        '//div[contains(@class, \'option-picker\') and position()>2]'
                        '//div[@class=\'option\']')
                except Exception as ex:
                    webdriver.save_screenshot("/tmp/webdirver_screenshot.png")
                    raise ex

                return_list.append(get_variant_details(self.url))
        else:
            return [get_variant_details(self.url)]

        return return_list



if __name__ == '__main__':
    import scraper.http_tools

    url = 'https://koandaily.com/products/black-one-shoulder-solid-chiffon-cold-shoulder-dresses?variant=31963440873562'
    #url = 'https://koandaily.com/products/ocean-casual-alloy-headwear-9079910'
    url = 'https://koandaily.com/products/blue-boho-striped-balloon-sleeve-shift-shirts-tops'

    http_tools = scraper.http_tools.HttpTools()

    l = KoandailyProductExtractor(http_tools)
    config = {
        "variant_settings": {
            "rules": "noHtml noNewLines strip",
            "xpath": "//div[@id='preview']//div[@class='product-details']//ul[@class='select-tree indexstyle-sc-4p47bc-0 hLyuvT']//li[@class='tree-item']//div[@class='top-tree-content tree-content-active']//div//table//tr[position()>2]",
            "product_code": "concat(//div[@id='preview']//span[text()='SPU:']/following-sibling::span/text(),'-',./td[1]/text())"
        }, "product_selectors": {
            "name": {
                "rules": "noHtml noNewLines strip", "xpath": "//h1[@class='product-name']/text()", "kwargs": ""
            }, "category1": {
                "rules": "noHtml noNewLines strip", "xpath": "//h1[@class='product-name']/text()", "kwargs": ""
            }, "category2": {
                "rules": "noHtml noNewLines strip", "xpath": "", "kwargs": ""
            }, "description": [{
                "rules": "noHtml noNewLines strip cleanStyle cleanTables",
                "xpath": "//div[@id='preview']//div[@class='top-tree-content tree-content-active']/div/p[position()<last()]",
                "kwargs": {
                    "multiline": True
                }
            }, {
                "rules": "noHtml noNewLines strip cleanStyle cleanTables",
                "xpath": "//div[@id='preview']//div[@class='product-details']//ul[@class='select-tree indexstyle-sc-4p47bc-0 hLyuvT']//li[@class='tree-item']//div[@class='top-tree-content tree-content-active']//div//tbody",
                "kwargs": {
                    "multiline": True
                }
            }], "image_file_name_1": {
                "rules": "noNewLines strip",
                "xpath": "//div[@class='swiper-container swiper-product-image-swiper swiper-container-initialized swiper-container-horizontal swiper-container-autoheight']//div[@class='swiper-wrapper']/div[1]//img/@data-src",
                "kwargs": ""
            }, "image_file_name_2": {
                "rules": "noNewLines strip",
                "xpath": "//div[@class='swiper-container swiper-product-image-swiper swiper-container-initialized swiper-container-horizontal swiper-container-autoheight']//div[@class='swiper-wrapper']/div[2]//img/@data-src",
                "kwargs": ""
            }, "image_file_name_3": {
                "rules": "noNewLines strip",
                "xpath": "//div[@class='swiper-container swiper-product-image-swiper swiper-container-initialized swiper-container-horizontal swiper-container-autoheight']//div[@class='swiper-wrapper']/div[3]//img/@data-src",
                "kwargs": ""
            }, "image_file_name_4": {
                "rules": "noNewLines strip",
                "xpath": "//div[@class='swiper-container swiper-product-image-swiper swiper-container-initialized swiper-container-horizontal swiper-container-autoheight']//div[@class='swiper-wrapper']/div[4]//img/@data-src",
                "kwargs": ""
            }, "image_file_name_5": {
                "rules": "noNewLines strip",
                "xpath": "//div[@class='swiper-container swiper-product-image-swiper swiper-container-initialized swiper-container-horizontal swiper-container-autoheight']//div[@class='swiper-wrapper']/div[5]//img/@data-src",
                "kwargs": ""
            }
        }, "additional_selectors": {
            "US": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "substring-before(//span[text()='US: ']/span/text(),';')"
            }, "Hip": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "substring-before(//span[text()='Hip: ']/span/text(),';')"
            }, "SPU": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//div[@id='preview']//div[@class='top-tree-content tree-content-active']/div/p[position()<last()]//span[contains(text(),'SPU:')]/following-sibling::span/text()"
            }, "Bust": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "substring-before(//span[text()='Bust: ']/span/text(),';')"
            }, "Waist": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "substring-before(//span[text()='Waist: ']/span/text(),';')"
            }, "price": {
                "index": "0", "rules": "noHtml noNewLines strip", "xpath": "//h3[@class='product-price']/span/text()"
            }, "Length": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "substring-before(//span[text()='Length: ']/span/text(),';')"
            }, "reviews": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "concat(//ul[@class='reviews-list']/li[1],' | ',//ul[@class='reviews-list']/li[2], ' | ',//ul[@class='reviews-list']/li[3], ' | ',//ul[@class='reviews-list']/li[4], ' | ',//ul[@class='reviews-list']/li[5])"
            }, "Material": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//div[@id='preview']//div[@class='top-tree-content tree-content-active']/div/p[position()<last()]//span[contains(text(),'Material:')]/following-sibling::span/text()"
            }, "Shoulder": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "substring-before(//span[text()='Shoulder: ']/span/text(),';')"
            }, "shipping": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//div[@id='preview']//section[@class='shipping-returns-wipper']//ol"
            }, "Silhouette": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//div[@id='preview']//div[@class='top-tree-content tree-content-active']/div/p[position()<last()]//span[contains(text(),'Sleeve Type:')]/following-sibling::span/text()"
            }, "Sleeve Type": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//div[@id='preview']//div[@class='top-tree-content tree-content-active']/div/p[position()<last()]//span[contains(text(),'Silhouette:')]/following-sibling::span/text()"
            }, "Pattern Type": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//div[@id='preview']//div[@class='top-tree-content tree-content-active']/div/p[position()<last()]//span[contains(text(),'Pattern Type:')]/following-sibling::span/text()"
            }, "laundry_tips": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//div[@id='preview']//ul[@class='laundry-tips-list']"
            }, "Sleeve Length": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "substring-before(//span[text()='Sleeve Length: ']/span/text(),';')"
            }, "image_file_name_6": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//div[@class='swiper-container swiper-product-image-swiper swiper-container-initialized swiper-container-horizontal swiper-container-autoheight']//div[@class='swiper-wrapper']/div[6]//img/@data-src"
            }, "image_file_name_7": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//div[@class='swiper-container swiper-product-image-swiper swiper-container-initialized swiper-container-horizontal swiper-container-autoheight']//div[@class='swiper-wrapper']/div[7]//img/@data-src"
            }
        }
    }
    html, _, _ = http_tools.get_page_html(url, use_selenium=True)
    l.run(url, html, config, 'ws')
