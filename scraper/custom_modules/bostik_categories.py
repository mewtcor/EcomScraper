import collections
import re
from urllib.parse import urldefrag, urljoin
from urllib.robotparser import RobotFileParser
from lxml import etree
from scraper import logger
import time


class BostikLinkExtractor:
    def run(self, page_url, page_source, config, run_id, robots_txt=None, website_name='', http_tools=None):
        webdriver = http_tools.dynamic_scraper.current_webdriver
        adv = webdriver.find_element_by_class_name('awe-popkies-bt_agree')
        if adv and adv.is_displayed():
            adv.click()
            time.sleep(3)

        last_height = webdriver.execute_script("return document.body.scrollHeight")
        try:
            next_button = webdriver.find_element_by_class_name('btn-load-more')
        except:
            next_button = None
        while next_button and next_button.is_displayed():
            webdriver.execute_script(f"window.scrollTo(0, {last_height});")

            next_button.click()
            time.sleep(5)

            last_height = webdriver.execute_script("return document.body.scrollHeight") + 500
            try:
                next_button = webdriver.find_element_by_class_name('btn-load-more')
            except:
                next_button = None

        page_source = webdriver.page_source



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
                    # TODO: Consider if it is always a good idea to defrag catalogue URLs

                    #catalogue_link_to_check = urldefrag(urljoin(page_url, link_found)).url
                    catalogue_link_to_check = urljoin(page_url,
                                                      link_found.replace('ShowCount=12', 'ShowCount=All').replace(' ', '+'))

                    if filter_by_robots_txt:
                        if not robots_txt_parser.can_fetch('ECOMSCRAPER', catalogue_link_to_check):
                            # TODO: Consider to delete this print from the release version
                            print(f'ID: {run_id} URL is restricted by Robots.txt: {catalogue_link_to_check}')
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

                    list_links_found.append(link_data(0, catalogue_link_to_check))
                else:
                    print(f'ID: {run_id} Bad element {link_found} found by xpath {xpath_filter}')

        for xpath_filter in list_xpath_filters_product:
            xpath_result = parsed_elements_tree.xpath(xpath_filter)
            logger.log_to_console(logger.DEBUG, 'LINKS_EXTRACTOR', -1,
                                  f'Raw xpath product "{xpath_filter}": {xpath_result}',
                                  website_name)

            for link_found in xpath_result:
                if isinstance(link_found, str):
                    absolute_link_to_check = urljoin(page_url, link_found)

                    if filter_products_by_regex:
                        if any(regex.match(absolute_link_to_check) for regex in list_compiled_regex_filters_product):
                            list_links_found.append(link_data(1, absolute_link_to_check))
                    else:
                        list_links_found.append(link_data(1, absolute_link_to_check))
                else:
                    print('ID:', run_id, f'Bad element {link_found} found by xpath {xpath_filter}')
        # list(set(t)) removes duplicates
        return list(set(list_links_found))


if __name__ == '__main__':
    chick = ChickLinkExtractor()
    # http_tools = HttpTools()
    #
    # if exists('../../bin/chromedriver'):
    #     chrome_options = Options()
    #     chrome_options.add_argument("--headless")
    #     chrome_options.add_argument("--window-size=1920x1080")
    #     chrome_options.add_argument('--no-sandbox')
    #
    #     http_tools.webdriver = webdriver.Chrome(chrome_options=chrome_options, executable_path="../../bin/chromedriver")
    #     http_tools.webdriver.get('https://chick.com/products/category?type=tracts')



    config = {"products": {"xpaths": ["//div[@id='divItemsMain_LgS']/div/div//h4/a/@href"], "regexps": ["https://www.chick.com/products/*"]}, "categories": {"xpaths": ["//li[@class='dropdown hidden-xs hidden-sm']//ul[@class='dropdown-menu']//li//a/@href"], "regexps": ["https://www.chick.com/products/category*"]}}
    chick.run('https://www.chick.com', open('../../test.html').read(), config, -1)

