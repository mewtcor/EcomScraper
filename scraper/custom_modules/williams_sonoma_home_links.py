import collections
import re
import time
from urllib.parse import urldefrag, urljoin, unquote
from urllib.robotparser import RobotFileParser
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.support.wait import WebDriverWait
import selenium.webdriver.support.expected_conditions as EC
from lxml import etree

from scraper import logger


class WilliamsSonomaHomeExtractor:
    def run(self, page_url, page_source, config, run_id, robots_txt=None, website_name='', http_tools=None):
        cur_webdriver = http_tools.dynamic_scraper.current_webdriver
        # time.sleep(3)
        # cur_webdriver.refresh()

        # try:
        #     time.sleep(30)
        #     cur_webdriver.execute_script("document.getElementsByClassName('overlayCloseButton overlayCloseX')[0].click()")
        # except Exception as err:
        #     pass
        try:
            # time.sleep(30)
            WebDriverWait(cur_webdriver, timeout=40).until(EC.presence_of_element_located(
                (By.XPATH, "//div[@id='join-email-campaign']//button[@class='btnClose']"))).click()
        except Exception as err:
            pass
        cur_webdriver.execute_script("els = document.getElementsByClassName('overlayScroll');"
                                     "while(els.length > 0){"
                                     "els[0].remove();"
                                     "}"
                                     "els = document.getElementsByClassName('overlayMask');"
                                     "while(els.length > 0){"
                                     "els[0].remove();"
                                     "}")
        try:
            time.sleep(1)
            redirect_btn = cur_webdriver.find_element_by_xpath("//div[@class='overlayBody']/a[@class='redirect-cancel']")
            redirect_btn.click()
        except:
            logger.log_to_console(logger.ERROR, 'LINKS_EXTRACTOR_WILLIAMS_SONOMA', -1,
                                  'Redirect button is not clickable', page_url)
            pass
        # try:
        #     ad_btn = cur_webdriver.find_element_by_xpath("//div[@id='join-email-campaign']//dialog/button[@class='btnClose']")
        #     # ad_btn = cur_webdriver.find_element_by_xpath("//a[@class='overlayCloseButton overlayCloseX']").click()
        #     time.sleep(1)
        #     ad_btn.click()
        #
        #     # cur_webdriver.execute_script("arguments[0].click();", ad_btn)
        # except:
        #     pass

        list_links_found = []

        last_height = cur_webdriver.execute_script("return document.body.scrollHeight")

        while True:
            # Scroll down to bottom
            cur_webdriver.execute_script("window.scrollTo(0, document.body.scrollHeight);")

            # Wait to load page
            time.sleep(3)

            # Calculate new scroll height and compare with last scroll height
            new_height = cur_webdriver.execute_script("return document.body.scrollHeight")
            if new_height == last_height:
                break
            last_height = new_height
            try:
                show_more = cur_webdriver.find_element_by_xpath("//div[@class='buttons show-me-more']")
                cur_webdriver.execute_script("arguments[0].scrollIntoView({block: 'center'});", show_more)
                show_more.click()
                time.sleep(3)
            except:
                pass


        time.sleep(3)
        # load_buttons = cur_webdriver.find_elements_by_xpath(
        #     "//button[@class='btn cv-refresh']")
        # load_button = None
        # if load_buttons:
        #     load_button = load_buttons[0]
        # if load_button and load_button.is_displayed():
        #     while load_button and load_button.is_displayed():
        #         cur_webdriver.execute_script(f"window.scrollTo(0, document.documentElement.scrollHeight-1000);")
        #         time.sleep(3)
        #         load_button.click()
        #         time.sleep(5)
        #
        #         load_button = cur_webdriver.find_element_by_xpath(
        #             "//button[@class='btn cv-refresh']")
        #
        #         page_source = http_tools.dynamic_scraper.current_webdriver.page_source
        #         list_links_found = self.get_links_by_page_source(page_url, page_source, config, run_id, robots_txt=None)
        #
        #     return list(set(list_links_found))
        # else:
        page_source = http_tools.dynamic_scraper.current_webdriver.page_source
        return self.get_links_by_page_source(page_url, page_source, config, run_id, robots_txt=None)


    def get_links_by_page_source(self, page_url, page_source, config, run_id, robots_txt=None, website_name=''):
        filter_by_robots_txt = False
        robots_txt_parser = None
        if robots_txt is not None:
            robots_txt_parser = RobotFileParser()
            robots_txt_parser.parse(robots_txt.splitlines())
            filter_by_robots_txt = True

        list_xpath_filters_catalogue = config['categories']['xpaths']
        list_xpath_filters_product = config['products']['xpaths']
        list_regex_filters_catalogue = config['categories']['regexps']
        list_regex_filters_product = config['products']['regexps']

        filter_catalogues_by_regex = False
        replace_catalogue_urls_by_regex = False
        list_compiled_regex_filters_catalogue = []
        list_compiled_regex_catalogue_url_replaces = []
        for regex_to_append in list_regex_filters_catalogue:
            if isinstance(regex_to_append, list) and len(regex_to_append) == 2:
                list_compiled_regex_catalogue_url_replaces.append(regex_to_append)
                replace_catalogue_urls_by_regex = True
            elif isinstance(regex_to_append, str) and not regex_to_append.isspace():
                try:
                    list_compiled_regex_filters_catalogue.append(re.compile(regex_to_append))
                    filter_catalogues_by_regex = True
                except:
                    print(f'ERROR. Run ID: {run_id} Invalid catalogue regex: {regex_to_append}')
            else:
                print(f'ERROR. Run ID: {run_id} Invalid catalogue regex: {regex_to_append}')

        filter_products_by_regex = False
        list_compiled_regex_filters_product = []
        for regex_to_append in list_regex_filters_product:
            if not regex_to_append.isspace():
                try:
                    list_compiled_regex_filters_product.append(re.compile(regex_to_append))
                    filter_products_by_regex = True
                except:
                    print(f'ERROR. Run ID: {run_id} Invalid product regex: {regex_to_append}')

        parsed_elements_tree = etree.fromstring(page_source, etree.HTMLParser())

        # link_type can be 0 for a catalogue, or 1 for a product
        link_data = collections.namedtuple('LinkData', ['link_type', 'url'])
        list_links_found = []
        for xpath_filter in list_xpath_filters_catalogue:
            xpath_result = parsed_elements_tree.xpath(xpath_filter)
            logger.log_to_console(logger.DEBUG, 'LINKS_EXTRACTOR', -1,
                                  f'Raw xpath catalogue "{xpath_filter}": {xpath_result}',
                                  website_name)

            for link_found in xpath_result:
                if isinstance(link_found, str):
                    # clear ad
                    if str(link_found).startswith('//ib.adnxs.com/getuid?'):
                        link_found = unquote(str(link_found).replace('//ib.adnxs.com/getuid?', ''))

                    # TODO: Consider if it is always a good idea to defrag catalogue URLs

                    if 'absolute_url' in config['categories'] and config['categories']['absolute_url']:
                        start_url = '/'.join(page_url.split('/')[:3]) + '/'
                    else:
                        start_url = page_url

                    # TODO: specific (
                    if 'northerncontours.com' in start_url:
                        catalogue_link_to_check = urljoin(start_url, link_found)
                    else:
                        catalogue_link_to_check = urldefrag(urljoin(start_url, link_found)).url

                    if filter_by_robots_txt:
                        if not robots_txt_parser.can_fetch('ECOMSCRAPER', catalogue_link_to_check):
                            # TODO: Consider to delete this print from the release version
                            print(f'''ID: {run_id} URL is restricted by Robots.txt: {catalogue_link_to_check}
                                                     Please contact the website owner to add the following line to the robots.txt:
                                                     User-agent: ecomscraper
                                                     Allow: /''')
                            continue

                    if filter_catalogues_by_regex:
                        if not (
                                any(regex.match(catalogue_link_to_check) for regex in
                                    list_compiled_regex_filters_catalogue)):
                            continue

                    if replace_catalogue_urls_by_regex:
                        for re_replace in list_compiled_regex_catalogue_url_replaces:
                            if re.match(re_replace[0], catalogue_link_to_check):
                                catalogue_link_to_check = re.sub(re_replace[0], re_replace[1], catalogue_link_to_check)
                    if catalogue_link_to_check in ['https://www.williams-sonoma.com/?cm_sp=tnav-_-williams-sonoma-_-tab']:
                        continue
                    list_links_found.append(link_data(0, catalogue_link_to_check))
                else:
                    print(f'ID: {run_id} Bad element {link_found} found by xpath {xpath_filter}')

        for xpath_filter in list_xpath_filters_product:
            xpath_result = parsed_elements_tree.xpath(xpath_filter)
            logger.log_to_console(logger.DEBUG, 'LINKS_EXTRACTOR', -1,
                                  f'Raw xpath product "{xpath_filter}": {xpath_result}',
                                  website_name)

            if isinstance(xpath_result, str):
                list_links_found.append(link_data(1, xpath_result))
                continue

            for link_found in xpath_result:
                if isinstance(link_found, str):

                    if 'absolute_url' in config['categories'] and config['categories']['absolute_url']:
                        start_url = '/'.join(page_url.split('/')[:3]) + '/'
                    else:
                        start_url = page_url

                    absolute_link_to_check = urljoin(start_url, link_found)

                    if filter_products_by_regex:
                        if any(regex.match(absolute_link_to_check) for regex in list_compiled_regex_filters_product):
                            list_links_found.append(link_data(1, absolute_link_to_check))
                    else:
                        list_links_found.append(link_data(1, absolute_link_to_check))
                else:
                    print('ID:', run_id, f'Bad element {link_found} found by xpath {xpath_filter}')
        # list(set(t)) removes duplicates
        return list(set(list_links_found))
        # return list(set([link_data(1, 'https://www.williams-sonoma.com/products/border-bath-mat-white/?pkey=cbath-shower-curtains', 1, 'https://www.williams-sonoma.com/products/border-bath-mat-white/?pkey=cbath-shower-curtains')]))


if __name__ == '__main__':
    url2 = 'https://www.williams-sonoma.com/shop/home-bedding/?cm_type=gnav'
    url2 = 'https://www.williams-sonoma.com/shop/home-outdoor/shop/home-furniture/dining-kitchen-tables'
    # url2 = 'https://www.williams-sonoma.com/shop/home-lighting/?cm_type=gnav'
    # url2 = 'https://www.williams-sonoma.com/pages/williams-sonoma-home/?cm_sp=tnav-_-williams-sonoma-home-_-tab'
    import scraper.http_tools

    sonoma_ex = WilliamsSonomaHomeExtractor()
    ht = scraper.http_tools.HttpTools()
    ps, _, _ = ht.get_page_html(url2, use_selenium=True)

    config = \
        {
            "products": {
                "xpaths": ["//div[@data-style='grid']/div//li[@class='product-name']/a/@href"], "regexps": []
            }, "categories": {
            "xpaths": [
                "//nav/ul[@class='nav-menu']/li/a[contains(text(), 'Outdoor') or contains(text(), 'Furniture')]/@href",
                "//div[@class='category-list']//span[@class='category-name']/parent::a[contains(span/text(), 'All')]/@href"],
            "regexps": []
        }
        }
        # {
        #     "products": {
        #         "xpaths": ["//div[@data-style='grid']/div//li[@class='product-name']/a/@href"], "regexps": []
        #     }, "categories": {
        #     "xpaths": [
        #         "//nav/ul[@class='nav-menu']/li/a[contains(text(), 'Bath') or contains(text(), 'Rugs') or contains(text(), 'Décor') or contains(text(), 'Pillows')]/@href",
        #         "//div[@class='category-list'][1]//span[@class='category-name']/parent::a/@href"], "regexps": []
        #     }
        # }
        # {
        # "products":{
        #     "xpaths":["//div[@data-style='grid']/div//li[@class='product-name']/a/@href"],"regexps":[]
        # },"categories":{
        #     "xpaths":["//nav/ul[@class='nav-menu']/li[position()>1 and position()<9]/a/@href","//span[@class='category-name']/parent::a/@href"],"regexps":[]
        # }
    # }
    sonoma_ex.run('https://www.williams-sonoma.com/pages/williams-sonoma-home/?cm_sp=tnav-_-williams-sonoma-home-_-tab', ps, config, -1, http_tools=ht)
