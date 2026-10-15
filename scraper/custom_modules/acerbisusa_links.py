import collections
import re
import time
from urllib.parse import urldefrag, urljoin, unquote
from urllib.robotparser import RobotFileParser

from lxml import etree

from scraper import logger


class AcerbisusaExtractor:
    def run(self, page_url, page_source, config, run_id, robots_txt=None, website_name='', http_tools=None):
        cur_webdriver = http_tools.dynamic_scraper.current_webdriver
        list_links_found = []

        time.sleep(3)
        check_links = cur_webdriver.find_elements_by_xpath(
            "//div[@class='price-wrap']/preceding-sibling::a")
        cur_webdriver.execute_script(f"window.scrollTo(0, document.documentElement.scrollHeight-1000);")
        time.sleep(5)
        check_links2 = cur_webdriver.find_elements_by_xpath(
            "//div[@class='price-wrap']/preceding-sibling::a")

        page_source = http_tools.dynamic_scraper.current_webdriver.page_source
        list_links_found.extend(self.get_links_by_page_source(page_url, page_source, config, run_id, robots_txt=None))

        while len(check_links) != len(check_links2):
            check_links = check_links2
            cur_webdriver.execute_script(f"window.scrollTo(0, document.documentElement.scrollHeight-1000);")
            time.sleep(5)
            check_links2 = cur_webdriver.find_elements_by_xpath(
                "//div[@class='price-wrap']/preceding-sibling::a")
            time.sleep(5)
            page_source = http_tools.dynamic_scraper.current_webdriver.page_source
            list_links_found.extend(self.get_links_by_page_source(page_url, page_source, config, run_id, robots_txt=None))

        return list(set(list_links_found))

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

                    list_links_found.append(link_data(0, catalogue_link_to_check))
                else:
                    print(f'ID: {run_id} Bad element {link_found} found by xpath {xpath_filter}')

        for xpath_filter in list_xpath_filters_product:
            try:
                xpath_result = parsed_elements_tree.xpath(xpath_filter)
            except:
                xpath_result = xpath_filter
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


if __name__ == '__main__':
    url1 = 'https://www.acerbisusa.com/c137195-bags'
    url2 = 'https://www.acerbisusa.com/c4513-protective-gear'
    import scraper.http_tools

    kincrome = AcerbisusaExtractor()
    ht = scraper.http_tools.HttpTools()
    ps, _, _ = ht.get_page_html(url1, use_selenium=True)

    config = {
        "products": {
            "xpaths": ["//div[@class='price-wrap']/preceding-sibling::a/@href"],
            "regexps": ["https://www.acerbisusa.com/*"]
        }, "categories": {
            "xpaths": ["//ul[@class='siteNavList']/li[position()>1 and position()<6]/a/@href",
                       "//div[@class='productCard']/a[@class='view']/@href"],
            "regexps": ["https://www.acerbisusa.com/*"]
        }
    }
    kincrome.run('https://www.acerbisusa.com/', ps, config, -1, http_tools=ht)
