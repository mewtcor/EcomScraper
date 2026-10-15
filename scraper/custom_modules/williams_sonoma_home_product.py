from selenium.common.exceptions import NoSuchElementException
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.wait import WebDriverWait
import selenium.webdriver.support.expected_conditions as EC
from selenium.webdriver.common.by import By
# import sys
# sys.path.append("../..")
from scraper.products_extractor import ProductsExtractor
import lxml.html.clean as clean
import collections
import json
import time
import copy
import re
import itertools
from scraper import logger

class WilliamsSonomaHomeProduct(ProductsExtractor):
    def __init__(self, http_tools):
        self.http_tools = http_tools

    def run(self, url, page_html, json_cfg, website_name):
        self.url = url

        self.json_cfg = json_cfg
        self.website_name = website_name

        self.cleaner = clean.Cleaner(safe_attrs_only=True, style=False, page_structure=False, safe_attrs=frozenset())


        cur_webdriver = self.http_tools.dynamic_scraper.current_webdriver
        # cur_webdriver.get(url.replace('.com/', '.com/m/'))
        # time.sleep(3)
        # cur_webdriver.refresh()
        # try:
        #     # WebDriverWait(cur_webdriver, 90).until(EC.element_to_be_clickable((By.XPATH, "//div[@class='overlayBody']/a[@class='redirect-cancel']"))).click()
        #     WebDriverWait(cur_webdriver, timeout=90).until(EC.element_to_be_clickable((By.XPATH, "//div[@id='join-email-campaign']//dialog/button[@class='btnClose']"))).click()
        # except Exception as err:
        #     logger.log_to_console(logger.ERROR, 'LINKS_EXTRACTOR_WILLIAMS_SONOMA', -1,
        #                           'Subscribe button is not clickable', url)

        # try:
        #     # time.sleep(30)
        #     WebDriverWait(cur_webdriver, timeout=40).until(EC.presence_of_element_located(
        #         (By.XPATH, "//div/a[@class='overlayCloseButton overlayCloseX']")))
        # except Exception as err:
        #     pass
        self.close_banners(cur_webdriver)



        try:
            time.sleep(1)
            redirect_btn = cur_webdriver.find_element_by_xpath("//div[@class='overlayBody']/a[@class='redirect-cancel']")
            # redirect_btn.click()
            self.try_click(cur_webdriver, redirect_btn)
        except:
            pass
        time.sleep(2)
        # with open('/tmp/williams1.html', 'a', encoding='utf-8') as tmp:
        #     tmp.write(cur_webdriver.page_source)
        # cur_webdriver.save_screenshot('/tmp/williams_screenshot1.png')
        self.page_html = cur_webdriver.page_source
        self.tree = self.build_tree()



        if not check_exists_by_xpath(cur_webdriver, "//div[@class='subset-selection']//dd"):
            base_products = self.first_product_format(cur_webdriver, url)
            total_variants = 0
            for product in base_products:
                total_variants += len(product.variants)
            logger.log_to_console(logger.ERROR, 'PRODUCT_EXTRACTOR_WILLIAMS_SONOMA', -1,
                                  f'Products: {len(base_products)}, Total variants: {total_variants}', url)
            if not total_variants:
                time.sleep(2)
                # with open('/tmp/williams2.html', 'a', encoding='utf-8') as tmp:
                #     tmp.write(cur_webdriver.page_source)
                # cur_webdriver.save_screenshot('/tmp/williams_screenshot2.png')
                logger.log_to_console(logger.ERROR, 'PRODUCT_EXTRACTOR_WILLIAMS_SONOMA', -1, f'No variants!!!', url)
            return base_products

        elif check_exists_by_xpath(cur_webdriver, "//div[@class='subset-selection']//dd"):
            base_product = self.create_product_object()
            action = ActionChains(cur_webdriver)
            basic_additional = json.loads(base_product.variants[0].additional)
            # replace ',' in product name
            if 'base_product_name' in basic_additional:
                basic_additional['base_product_name'] = basic_additional['base_product_name'].replace(',', '')
            base_product.name = base_product.name.replace(',', '')
            basic_variant = copy.deepcopy(base_product.variants[0])
            basic_images = self.get_basic_images(cur_webdriver)
            basic_variant.images = copy.copy(basic_images)
            base_product.variants = []
            cur_webdriver.get(url.replace('.com/', '.com/m/'))

            others_variants = []
            color_variants = None
            steps_list = cur_webdriver.find_element_by_class_name("subset-selection").find_elements_by_tag_name("dt")
            for step in steps_list:
                if 'color' not in step.find_element_by_class_name("step-title-label").text.lower():
                    others_variants.append(step.get_attribute("href"))
                else:
                    color_variants = step.get_attribute("href")
            if color_variants and others_variants:
                opt_combinations = self.get_others_variants_combination(cur_webdriver, others_variants, basic_variant)
                product_variants = self.get_colors(cur_webdriver, color_variants, opt_combinations, basic_additional, basic_images)
                base_product.variants = product_variants
                logger.log_to_console(logger.ERROR, 'PRODUCT_EXTRACTOR_WILLIAMS_SONOMA', -1,
                                      f'Products: 1, Total variants: {len(base_product.variants)}', url)
                if not base_product.variants:
                    logger.log_to_console(logger.ERROR, 'PRODUCT_EXTRACTOR_WILLIAMS_SONOMA', -1, f'No variants!!!', url)
                return base_product
            if color_variants and not others_variants:
                product_variants = self.get_only_colors_combinations(cur_webdriver, basic_additional, basic_images, color_variants)
                base_product.variants = product_variants
                logger.log_to_console(logger.ERROR, 'PRODUCT_EXTRACTOR_WILLIAMS_SONOMA', -1,
                                      f'Products: 1, Total variants: {len(base_product.variants)}', url)
                if not base_product.variants:
                    logger.log_to_console(logger.ERROR, 'PRODUCT_EXTRACTOR_WILLIAMS_SONOMA', -1, f'No variants!!!', url)
                return base_product

        if not base_product.variants:
            base_product.variants.append(basic_variant)

        return base_product

    def get_others_variants_combination(self, driver, other_steps, basic_variant): # -> combinations of options
        # other_steps = ['step0', 'step2']
        for variant_tab in range(len(other_steps)):
            if other_steps[variant_tab] == 'step0': continue
            # tab = driver.find_element_by_xpath(f"//dt[@href='{other_steps[variant_tab]}']//span[@class='label step-title-label']")
            # self.try_click(driver, tab)
            tab = driver.find_element_by_xpath(f"//dd[@id='{other_steps[variant_tab]}']")
            driver.execute_script("arguments[0].style='height: auto;'", tab)
        variant_it = 1
        steps = {}

        for variant_step in other_steps:
            steps[variant_step] = []
            for variant in driver.find_elements_by_xpath(f"//dd[@id='{variant_step}']//li/div/following-sibling::a"):
                steps[variant_step].append(variant.text)
            variant_it += 1
        keys, values = zip(*steps.items())
        combinations = [dict(zip(keys, v)) for v in itertools.product(*values)]
        return combinations

    def close_color_info(self, driver):
        try:
            if check_exists_by_xpath(driver, "//div[@class='swatch-detail-header']"):
                swatch_detail = driver.find_element_by_xpath("//div[@class='swatch-detail-header']")
                # swatch_detail.click()
                self.try_click(driver, swatch_detail)
        except:
            pass

    # click not color variants. if any variant is hidden - return False
    def click_variant_and_update_additional(self, driver, variant_btns, variant_additional):
        for step, value in variant_btns.items():
            try:
                variant_btn = driver.find_element_by_xpath(f"//dd[@id='{step}']//ul/li/a[contains(., '{value}')]")
                self.try_click(driver, variant_btn)
                # label = driver.find_element_by_xpath(f"//dt[@href='{step}']//span[@class='step-title']").text.lower()
                # variant_additional[label] = value
                label_num = int(step[-1])+1
                variant_additional[f"variant_option_label{label_num}"] = driver.find_element_by_xpath(f"//dt[@href='{step}']//span[@class='step-title']").text.lower()
                variant_additional[f"variant_option{label_num}"] = value
            except:
                return False
        return True

    def open_tabs(self, driver):
        dds = driver.find_elements_by_xpath("//div[@class='product-subset']//dd[contains(@id, 'step')]")
        for dd_it in range(len(dds)):
            tab = driver.find_element_by_xpath(f"//dd[@id='step{dd_it}']")
            driver.execute_script("arguments[0].style='height: auto;'", tab)

    def clear_options(self, driver):
        try:
            clear = driver.find_element_by_xpath("//div[@class='guided-pip-clear-selection']/a")
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", clear)
            # clear.click()
            self.try_click(driver, clear)
        except:
            return
        time.sleep(1)
        # for tab in range(1, len(driver.find_elements_by_xpath("//div[@class='product-subset']//dt[contains(@href, 'step')]"))):
        #     self.try_click(driver, driver.find_element_by_xpath(f"//dt[@href='step{tab}']//span[@class='label step-title-label']"))
        # for tab in range(1, len(driver.find_elements_by_xpath("//div[@class='product-subset']//dd[contains(@id, 'step')]"))):
        self.open_tabs(driver)

    def get_colors(self, driver, color_steps, combinations, basic_additional = {}, images = []): # -> variants list
        product_variants = []
        for variant in combinations:
            self.clear_options(driver)
            variant_additional = {**basic_additional}
            if not self.click_variant_and_update_additional(driver, variant, variant_additional):
                continue
            product_variants += self.get_only_colors_combinations(driver, variant_additional, images, color_steps)
        return product_variants

    def get_only_colors_combinations(self, driver, basic_variant, images, color_steps):
        colors = driver.find_element_by_css_selector(f"#{color_steps}").find_elements_by_class_name("thumb-swatch")
        product_variants = []
        for color_it in range(0, len(colors)):
            color_additional = {**basic_variant}
            try:
                color_element = driver.find_element_by_css_selector(f"#{color_steps}").find_elements_by_class_name("thumb-swatch")[color_it]
                if not color_element.find_elements_by_class_name('hide'):
                    # self.close_color_info(driver)
                    continue
                # color_element.click()
                self.try_click(driver, color_element)
                # label = 'color'
                # color_additional[label] = driver.find_element_by_xpath(f"//dd[@id='{color_steps}']//ul[contains(@class,'thumb-swatches')]/li[{color_it + 1}]").get_attribute('title')
                label_num = int(color_steps[-1])+1
                color_additional[f"variant_option_label{label_num}"] = 'color'
                color_additional[f"variant_option{label_num}"] = driver.find_element_by_xpath(f"//dd[@id='{color_steps}']//ul[contains(@class,'thumb-swatches')]/li[{color_it + 1}]").get_attribute('title')
                self.close_color_info(driver)
                time.sleep(2)
                # variant_image = driver.find_element_by_xpath("//div[@class='hero-image toolbox-for-pip']/a/img").get_attribute('src')
                variant_image = driver.find_element_by_xpath("//div[@id='hero']//ul/li//img").get_attribute('src')
                color_additional['price'] = '$' + driver.find_element_by_xpath(f"//div[@class='product-subset']//span[contains(@class, 'currency')]/span[@class='price-amount']").text
                product_code = driver.find_element_by_xpath("//p[@class='pip-sku']").text.split(' ')[1]
                product_variants.append(self.get_variant_details(self.url, product_code, color_additional, [variant_image] + images))
            except:
                continue
        return product_variants


    def get_basic_images(self, driver):
        result = []
        basic_images = driver.find_elements_by_xpath("//div[@class='scroller']//a[contains(@data-thumbnail, 'largerImageHref')]")
        for image in basic_images:
            if len(result) >= 4:
                break
            if image.get_attribute('data-thumbnail'):
                url = re.search("largerImageHref:'(.*)'", image.get_attribute('data-thumbnail'))
                if url.group(1):
                    result.append(url.group(1))
        return result

    def get_variant_details(self, link, sku, additional, image_url):
        variant_nt = collections.namedtuple('variants', 'option_type, product_code, additional, url, images, name')
        variant_nt.url = link
        variant_nt.option_type = 'S'
        variant_nt.product_code = sku
        variant_nt.additional = json.dumps(additional)
        variant_nt.images = image_url
        if not isinstance(variant_nt.name, str):
            variant_nt.name = ""
        return variant_nt

    def close_banners(self, driver):
        try:
            time.sleep(2)
            driver.execute_script("document.getElementsByClassName('overlayCloseButton overlayCloseX')[0].click()")
        except Exception as err:
            pass
        try:
            time.sleep(1)
            redirect_btn = driver.find_element_by_xpath("//div[@class='overlayBody']/a[@class='redirect-cancel']")
            redirect_btn.click()
        except:
            pass

    def first_product_format(self, cur_webdriver, url):
        action = ActionChains(cur_webdriver)
        base_products = []

        _product = self.create_product_object()
        basic_additional = json.loads(_product.variants[0].additional)
        # replace ',' in product name
        if 'base_product_name' in basic_additional:
            basic_additional['base_product_name'] = basic_additional['base_product_name'].replace(',', '')
        _product.name = _product.name.replace(',', '')
        basic_variant = copy.deepcopy(_product.variants[0])
        basic_images = self.get_basic_images(cur_webdriver)
        basic_variant.images = copy.copy(basic_images)
        # items = cur_webdriver.find_elements_by_class_name('subset-selection')
        cur_webdriver.get(url.replace('.com/', '.com/m/'))
        items = cur_webdriver.find_elements_by_class_name('product-subset')
        logger.log_to_console(logger.ERROR, 'PRODUCT_EXTRACTOR_WILLIAMS_SONOMA', -1,
                              f'Products found: {len(items)}', url)
        for item in items:
            base_product = self.create_product_object()

            base_product.variants = []

            if 'primaryGroup' not in item.get_attribute('data-subset'):
                continue

            base_product.variants = []

            if item.find_elements_by_class_name('subset-name'):
                base_product.name = item.find_element_by_class_name('subset-name')
                time.sleep(1)
                base_product.name = base_product.name.text
            colors = item.find_elements_by_css_selector('.visual-attributes')
            colors = colors[0] if colors else None



            if not colors:
                logger.log_to_console(logger.ERROR, 'PRODUCT_EXTRACTOR_WILLIAMS_SONOMA', -1,
                                      f'No colors variant', url)
                additional = {}
                additional['price'] = item.find_element_by_class_name("product-price").text
                try:
                    variant_image = item.find_element_by_class_name('subset-image').find_element_by_tag_name('img').get_attribute('src')
                except:
                    # variant_image = cur_webdriver.find_element_by_xpath(
                    #     "//div[@class='hero-image toolbox-for-pip']/a/img").get_attribute('src')
                    variant_image = cur_webdriver.find_element_by_xpath("//div[@id='hero']//ul/li//img").get_attribute(
                        'src')

                time.sleep(2)
                try:
                    product_code = item.find_element_by_class_name("pip-sku").text
                except:
                    continue
                product_code = product_code.split(' ')[1]
                base_product.variants.append(
                    self.get_variant_details(url, product_code, {**basic_additional, **additional},
                                             [variant_image] + basic_images))
                logger.log_to_console(logger.ERROR, 'PRODUCT_EXTRACTOR_WILLIAMS_SONOMA', -1,
                                      f"New variant: {base_product.variants[-1].additional}", url)

            colors_links = colors.find_elements_by_css_selector('li.attributeValue a') if colors else []
            logger.log_to_console(logger.ERROR, 'PRODUCT_EXTRACTOR_WILLIAMS_SONOMA', -1,
                                  f'First variants: {len(colors_links)}', url)
            for color in colors_links:
                cur_webdriver.execute_script("arguments[0].scrollIntoView({block: 'center'});", color)
                try:
                    # color.click()
                    self.try_click(cur_webdriver, color)
                except Exception as err:
                    logger.log_to_console(logger.ERROR, 'PRODUCT_EXTRACTOR_WILLIAMS_SONOMA', -1,
                                          f'Variant click error: {err}', url)
                    continue
                additional = {}
                subvariant_name = item.find_elements_by_tag_name('h4')[0].text
                option_name_value = re.search("(Select)* *(.*): (.*)", subvariant_name)
                # additional[option_name_value.group(2) if option_name_value.group(2) else 'variant1'] = option_name_value.group(3)
                additional['variant_option_label1'] = option_name_value.group(2) if option_name_value.group(2) else ''
                additional['variant_option1'] = option_name_value.group(3)
                # if check_exists_by_xpath(item, "//div[@class='subset-attributes subsetAttributes']/ul[2]"):
                subset = item.find_elements_by_class_name('subset-attributes')
                # if subset and len(subset[0].find_elements_by_tag_name("ul")) > 1:
                if subset and len(subset[0].find_elements_by_css_selector("div > .visual-attributes")) > 1:
                    # sizes = item.find_elements_by_tag_name("ul")[1]
                    sizes = subset[0].find_elements_by_css_selector("div > .visual-attributes")[1]
                    logger.log_to_console(logger.ERROR, 'PRODUCT_EXTRACTOR_WILLIAMS_SONOMA', -1,
                                          f"'Second variants: {len(sizes.find_elements_by_tag_name('a'))}'", url)
                    for size in sizes.find_elements_by_css_selector('li.attributeValue a'):
                        step2_variant = {}
                        cur_webdriver.execute_script("arguments[0].scrollIntoView({block: 'center'});", size)
                        # size.click()
                        self.try_click(cur_webdriver, size)
                        subvariant_name2 = item.find_elements_by_tag_name('h4')[1].text
                        option_name_value = re.search("(Select)* *(.*): (.*)", subvariant_name2)
                        # additional[option_name_value.group(2) if option_name_value.group(2) else 'variant2'] = option_name_value.group(3)
                        additional['variant_option_label2'] = option_name_value.group(2) if option_name_value.group(2) else ''
                        additional['variant_option2'] = option_name_value.group(3)

                        subset1 = item.find_elements_by_class_name('subset-attributes')
                        # if check_exists_by_xpath(item, "//div[@class='subset-attributes subsetAttributes']/ul[3]"):
                        # if subset1 and len(subset[0].find_elements_by_tag_name("ul")) > 2:
                        if subset1 and len(subset1[0].find_elements_by_css_selector("div > .visual-attributes")) > 2:
                            # step3_opts = item.find_elements_by_tag_name("ul")[2]
                            step3_opts = subset1[0].find_elements_by_css_selector("div > .visual-attributes")[2]
                            logger.log_to_console(logger.ERROR, 'PRODUCT_EXTRACTOR_WILLIAMS_SONOMA', -1,
                                                  f"'Third variants: {len(step3_opts.find_elements_by_tag_name('a'))}'",
                                                  url)
                            for opt in step3_opts.find_elements_by_css_selector('li.attributeValue a'):
                                step3_variant = {}
                                step3_variant.update(step2_variant)
                                cur_webdriver.execute_script("arguments[0].scrollIntoView({block: 'center'});", opt)
                                # opt.click()
                                self.try_click(cur_webdriver, opt)
                                subvariant_name3 = item.find_elements_by_tag_name('h4')[2].text
                                option_name_value = re.search("(Select)* *(.*): (.*)", subvariant_name3)
                                # additional[option_name_value.group(2) if option_name_value.group(2) else 'variant3'] = option_name_value.group(3)
                                additional['variant_option_label3'] = option_name_value.group(2) if option_name_value.group(2) else ''
                                additional['variant_option3'] = option_name_value.group(3)
                                step3_variant['price'] = item.find_element_by_class_name("product-price").text
                                time.sleep(5)
                                try:
                                    variant_image = item.find_element_by_class_name('subset-image').find_element_by_tag_name('img').get_attribute('src')
                                except:
                                    # variant_image = cur_webdriver.find_element_by_xpath("//div[@class='hero-image toolbox-for-pip']/a/img").get_attribute('src')
                                    variant_image = cur_webdriver.find_element_by_xpath("//div[@id='hero']//ul/li//img").get_attribute('src')
                                product_code = item.find_element_by_class_name("pip-sku").text.split(' ')[1]
                                base_product.variants.append(self.get_variant_details(url, product_code,
                                                                                      {**basic_additional, **additional,
                                                                                       **step3_variant},
                                                                                      [variant_image] + basic_images))
                                logger.log_to_console(logger.ERROR, 'PRODUCT_EXTRACTOR_WILLIAMS_SONOMA', -1,
                                                      f"New variant: {base_product.variants[-1].additional}", url)
                            # try:
                            #     # action.move_by_offset(100, 0).perform()
                            #     if step3_opts.find_element_by_tag_name('a').find_elements_by_tag_name('img'):
                            #         action.move_to_element(step3_opts).perform()
                            #         time.sleep(2)
                            # except:
                            #     pass
                        else:

                            step2_variant['price'] = item.find_element_by_class_name("product-price").text
                            time.sleep(5)
                            try:
                                variant_image = item.find_element_by_class_name('subset-image').find_element_by_tag_name('img').get_attribute('src')
                            except:
                                # variant_image = cur_webdriver.find_element_by_xpath("//div[@class='hero-image toolbox-for-pip']/a/img").get_attribute('src')
                                variant_image = cur_webdriver.find_element_by_xpath("//div[@id='hero']//ul/li//img").get_attribute('src')
                            product_code = item.find_element_by_class_name("pip-sku").text.split(' ')[1]
                            base_product.variants.append(self.get_variant_details(url, product_code,
                                                                                  {**basic_additional, **additional,
                                                                                   **step2_variant},
                                                                                  [variant_image] + basic_images))
                            logger.log_to_console(logger.ERROR, 'PRODUCT_EXTRACTOR_WILLIAMS_SONOMA', -1,
                                                  f"New variant: {base_product.variants[-1].additional}", url)
                        # try:
                        #     # action.move_by_offset(100, 0).perform()
                        #     # time.sleep(1)
                        #     if sizes.find_element_by_tag_name('a').find_elements_by_tag_name('img'):
                        #         action.move_to_element(cur_webdriver.find_element_by_class_name("subset-pricing")).perform()
                        #     # time.sleep(2)
                        # except Exception as err:
                        #     pass
                else:
                    additional['price'] = item.find_element_by_class_name("product-price").text
                    try:
                        variant_image = item.find_element_by_class_name(
                            'subset-image').find_element_by_tag_name('img').get_attribute('src')
                    except:
                        # variant_image = cur_webdriver.find_element_by_xpath("//div[@class='hero-image toolbox-for-pip']/a/img").get_attribute('src')
                        variant_image = cur_webdriver.find_element_by_xpath("//div[@id='hero']//ul/li//img").get_attribute('src')
                    time.sleep(2)
                    product_code = item.find_element_by_class_name("pip-sku").text.split(' ')[1]
                    base_product.variants.append(
                        self.get_variant_details(url, product_code, {**basic_additional, **additional}, [variant_image] + basic_images))
                    logger.log_to_console(logger.ERROR, 'PRODUCT_EXTRACTOR_WILLIAMS_SONOMA', -1,
                                          f"New variant: {base_product.variants[-1].additional}", url)
            if not base_product.variants:
                logger.log_to_console(logger.ERROR, 'PRODUCT_EXTRACTOR_WILLIAMS_SONOMA', -1,
                                      f"No variants found",
                                      url)
                continue
            base_products.append(base_product)
        return base_products

    def close_banner(self, driver):
        driver.execute_script("els = document.getElementsByClassName('overlayScroll');"
                                     "while(els.length > 0){"
                                     "els[0].remove();"
                                     "}"
                                     "els = document.getElementsByClassName('overlayMask');"
                                     "while(els.length > 0){"
                                     "els[0].remove();"
                                     "}")
    def try_click(self, driver, element):
        self.close_banner(driver)
        element.click()
        time.sleep(2)


def check_exists_by_xpath(webdriver, xpath):
    try:
        webdriver.find_element_by_xpath(xpath)
    except NoSuchElementException:
        return False
    return True





if __name__ == '__main__':

    import scraper.http_tools

    url = 'https://www.williams-sonoma.com/products/regency-side-chair-upholstery/?pkey=chome-sale-furniture'
    # url = 'https://www.williams-sonoma.com/products/perf-center-post-rectangular-umbrella-powder-coat/?pkey=chome-outdoor-umbrellas#answers'
    # url = 'https://www.williams-sonoma.com/products/la-cornue-cornufe-stove-stainless-steel/?pkey=cstoves'
    # url = 'https://www.williams-sonoma.com/products/laurel-duo-top-side-table/?pkey=chome-sale-furniture'
    # url = 'https://www.williams-sonoma.com/products/regency-side-chair-upholstery/?cm_src=PIPRecentView'
    # url = 'https://www.williams-sonoma.com/products/beckett-bar-cart/?pkey=cbar-carts-cabinets'
    url = 'https://www.williams-sonoma.com/products/laguna-3piece-l-shape-loveseat-sectional-upholstery/?pkey=cliving-room-collections-laguna'
    # url = 'https://www.williams-sonoma.com/products/hensley-linear-chandelier/?pkey=chome-new-lighting'
    # url = 'https://www.williams-sonoma.com/products/saratoga-dining-side-chair-upholstery/?pkey=cdining-chairs-casual'
    # url = 'https://www.williams-sonoma.com/products/ton-811-caned-dining-armchair/?pkey=cdining-chairs-casual'
    # url = 'https://www.williams-sonoma.com/products/parisian-bistro-outdoor-dining-chair/?pkey=cdining-chairs-casual'
    # url = 'https://www.williams-sonoma.com/products/tulip-dining-armchair/?pkey=cdining-chairs-casual'

    # url = 'https://www.williams-sonoma.com/products/textured-solid-rug-india-ink/?pkey=csilk-wool-rugs'
    # url = 'https://www.williams-sonoma.com/products/naomi-floor-lamp-antique-brass/?pkey=clighting-in-stock'
    # url = 'https://www.williams-sonoma.com/products/santa-barbara-outdoor-cushions/?pkey=chome-all-outdoor'
    # url = 'https://www.williams-sonoma.com/products/acanthus-linen-reversible-velvet-applique-pillow-cover/?pkey=chome-velvet-pillow-covers'
    # url = 'https://www.williams-sonoma.com/products/drapery-brackets/?pkey=chome-sale-windows'
    # url = 'https://www.williams-sonoma.com/products/jude-customizable-pendant-teardrop/?pkey=call-lighting'
    url = 'https://www.williams-sonoma.com/products/monogrammed-white-hotel-bedding_2/?pkey=cwhite-bedding-shop'
    # url = 'https://www.williams-sonoma.com/products/marble-and-brass-wastebasket/?words=3119676&sku=3119676'
    url = 'https://www.williams-sonoma.com/products/scalamandre-zebra-bedding/?pkey=cduvets-sheets-bedding-sets'
    # url = 'https://www.williams-sonoma.com/products/bridgehampton-outdoor-bistro-round-table/?pkey=chome-outdoor-metal'
    # url = 'https://www.williams-sonoma.com/products/acyrlic-stool/?pkey=cfurniture-all-living-room'
    # url = 'https://www.williams-sonoma.com/products/capri-3-piece-bumper-sofa/?pkey=csofas-loveseats'
    # url = 'https://www.williams-sonoma.com/products/naples-swivel-chair-upholstery/?pkey=cfurniture-all-living-room'
    url = 'https://www.williams-sonoma.com/products/onyx-stone-soap-dispenser/?pkey=chome-all-bath'
    # url = 'https://www.williams-sonoma.com/products/ghent-square-arm-sofa-upholstery/?pkey=cfurniture-all-living-room'
    # url = 'https://www.williams-sonoma.com/products/james-chair-upholstery/?pkey=cfurniture-all-living-room'
    # url = 'https://www.williams-sonoma.com/products/mixed-material-bench-upholstery/?pkey=cfurniture-all-living-room'
    # url = 'https://www.williams-sonoma.com/products/cuisinart-backyard-fire-pit-table-cover/?pkey=call-outdoor-accessories'
    # url = 'https://www.williams-sonoma.com/products/james-swivel-desk-chair-upholstery/?pkey=cfurniture-all-living-room'
    url = 'https://www.williams-sonoma.com/products/laguna-sofa-upholstery-26-inch/?pkey=cfurniture-all-living-room'

    ht = scraper.http_tools.HttpTools()

    ps, _, _ = ht.get_page_html(url, use_selenium=True)

    xe = WilliamsSonomaHomeProduct(ht)
    xe.run(url, ps, {
        "variant_settings":{
            "rules":"noHtml noNewLines strip","xpath":"//html","product_code":"substring-after(//p[@class='pip-sku']/text(),' ')"
        },"product_selectors":{
            "name":{
                "rules":"noHtml noNewLines strip","xpath":"//div[@class='pip-summary']//h1/text()","kwargs":""
            },"category1":{
                "rules":"noHtml noNewLines strip","xpath":"//ul[@id='breadcrumb-list']/li[1]/a/span/text()","kwargs":""
            },"category2":{
                "rules":"noHtml noNewLines strip","xpath":"//ul[@id='breadcrumb-list']/li[2]/a/span/text()","kwargs":""
            },"description":{
                "rules":"noHtml noNewLines strip cleanStyle cleanTables","xpath":"//dt[contains(.,'Summary')]/following-sibling::dd[1]","kwargs":{
                    "multiline":True
                }
            },"image_file_name_1":{
                "rules":"noNewLines strip","xpath":"//div[@class='hero-image toolbox-for-pip']/a/img/@src","kwargs":""
            },"image_file_name_2":{
                "rules":"noNewLines strip","xpath":"//div[@class='hero-image toolbox-for-pip']/a/img/@src","kwargs":"//div[@id='vertical-flex']//ul/li[2]/a/@href"
            },"image_file_name_3":{
                "rules":"noNewLines strip","xpath":"//div[@class='hero-image toolbox-for-pip']/a/img/@src","kwargs":"//div[@id='vertical-flex']//ul/li[3]/a/@href"
            },"image_file_name_4":{
                "rules":"noNewLines strip","xpath":"//div[@class='hero-image toolbox-for-pip']/a/img/@src","kwargs":"//div[@id='vertical-flex']//ul/li[4]/a/@href"
            },"image_file_name_5":{
                "rules":"noNewLines strip","xpath":"//div[@class='hero-image toolbox-for-pip']/a/img/@src","kwargs":"//div[@id='vertical-flex']//ul/li[5]/a/@href"
            }
        },"additional_selectors":{
            "price":{
                "index":"0","rules":"noHtml noNewLines strip","xpath":"//div[@class='subset-skus']//span[@class='price-amount']/text()"
            },"category3":{
                "index":"0","rules":"noHtml noNewLines strip","xpath":"//ul[@id='breadcrumb-list']/li[3]/a/span/text()"
            },"use_and_care":{
                "index":"0","rules":"noHtml noNewLines strip","xpath":"//dt[contains(.,'Use & Care')]/following-sibling::dd[1]"
            },"shipping_returns":{
                "index":"0","rules":"noHtml noNewLines strip","xpath":"//dt[contains(.,'Shipping & Returns')]/following-sibling::dd[1]"
            },"warranty_information":{
                "index":"0","rules":"noHtml noNewLines strip","xpath":"//dt[contains(.,'WARRANTY INFORMATION')]/following-sibling::dd[1]"
            },"price_match_guarantee":{
                "index":"0","rules":"noHtml noNewLines strip","xpath":"//dt[contains(.,'Price Match Guarantee')]/following-sibling::dd[1]"
            },"dimensions_and_more_info":{
                "index":"0","rules":"noHtml noNewLines strip","xpath":"//dt[contains(.,'Dimensions')]/following-sibling::dd[1]"
            },"wedding_registry_bonus_gift":{
                "index":"0","rules":"noHtml noNewLines strip","xpath":"//dt[contains(.,'Wedding Registry Bonus Gift')]/following-sibling::dd[1]"
            },"base_product_name":{
                "index":"0","rules":"noHtml noNewLines strip","xpath":"//div[@class='pip-summary']/h1/text()"
            }
        }
    }
           , 'test_site')
