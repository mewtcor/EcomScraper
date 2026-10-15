"""
EXAMPLES
========

**Getting robots.txt to use with the method***

    ``robots_txt_string = urlopen(r'http://toolware.co.nz/robots.txt').read().decode("utf-8")``


**Get a list of categories only**

    list_rez, run_id = get_links_from_page(r'http://toolware.co.nz/all-categories',
    r'''{
        "categories":{
            "xpaths":["//a/@href"],
            "regexps":["^.+/products/category/.+$"]
        },
        "products":{
            "xpaths":[],
            "regexps":[]
        }
    }''', 1, robots_txt_string)


**Get a list of products only**

    list_rez, run_id = get_links_from_page(r'http://toolware.co.nz/all-categories',
      r'''{
       "categories":{
          "xpaths":[],
          "regexps":[]
       },
       "products":{
          "xpaths":[
             "//a/@href"
          ],
          "regexps":[
             "^.+/items/.+$"
          ]
       }
    }''', 2)


**Get a list of products and categories**

    list_rez = get_links_from_page(r'http://toolware.co.nz/all-categories',
      r'''{
       "categories":{
          "xpaths":[
             "//a/@href"
          ],
          "regexps":[
             "^.+/products/category/.+$"
          ]
       },
       "products":{
          "xpaths":[
             "//a/@href"
          ],
          "regexps":[
             "^.+/items/.+$"
          ]
       }
      }''', 3)


**See some results**

    list_rez.sort()
    for lr in list_rez:
        print(lr)
"""
import collections
import re
from urllib.parse import urldefrag, urljoin, unquote
from urllib.robotparser import RobotFileParser
from lxml import etree
from scraper import logger
from scraper.custom_modules.chick_categories import ChickLinkExtractor
from scraper.custom_modules.salsify_links import SalsifyLinkExtractor
from scraper.custom_modules.honeywell_links import HoneywellExtractor
from scraper.custom_modules.bostik_categories import BostikLinkExtractor
from scraper.custom_modules.fordmeterbox_links import FordMeterBoxExtractor
from scraper.custom_modules.batesfoot_categories import BatesFootWearLinkExtractor
from scraper.custom_modules.koandaily_categories import KoandailyLinkExtractor
from scraper.custom_modules.kincrome_links import KincromeExtractor
from scraper.custom_modules.clarkemfg_links import ClarkemfgExtractor
from scraper.custom_modules.acerbisusa_links import AcerbisusaExtractor
from scraper.custom_modules.dometic_links import DometicExtractor
from scraper.custom_modules.williams_sonoma_home_links import WilliamsSonomaHomeExtractor


def get_links_from_page(page_url, page_source, config, run_id, robots_txt=None, website_name='', http_tools=None,
                        custom_categories=None):
    link_extractor = LinkExtractor()

    if custom_categories == 'chick_categories':
        link_extractor = ChickLinkExtractor()
    
    if custom_categories == 'bostik_categories':
        link_extractor = BostikLinkExtractor()

    if custom_categories == 'salsify_links':
        link_extractor = SalsifyLinkExtractor()

    if custom_categories == 'HoneywellExtractor':
        link_extractor = HoneywellExtractor()

    if custom_categories == 'FordMeterBoxExtractor':
        link_extractor = FordMeterBoxExtractor()

    if custom_categories == 'FordMeterBoxExtractor':
        link_extractor = FordMeterBoxExtractor()

    if custom_categories == 'BatesFootWearLinkExtractor':
        link_extractor = BatesFootWearLinkExtractor()

    if custom_categories == 'KoandailyLinkExtractor':
        link_extractor = KoandailyLinkExtractor()

    if custom_categories == 'KincromeExtractor':
        link_extractor = KincromeExtractor()

    if custom_categories == 'ClarkemfgExtractor':
        link_extractor = ClarkemfgExtractor()

    if custom_categories == 'AcerbisusaExtractor':
        link_extractor = AcerbisusaExtractor()

    if custom_categories == 'DometicExtractor':
        link_extractor = DometicExtractor()

    if custom_categories == 'WilliamsSonomaHomeExtractor':
        link_extractor = WilliamsSonomaHomeExtractor()

    return link_extractor.run(page_url, page_source, config, run_id, robots_txt, website_name, http_tools)


class LinkExtractor:
    def run(self, page_url, page_source, config, run_id, robots_txt=None, website_name='', http_tools=None):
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
                    #clear ad
                    if str(link_found).startswith('//ib.adnxs.com/getuid?'):
                        link_found = unquote(str(link_found).replace('//ib.adnxs.com/getuid?', ''))

                    # TODO: Consider if it is always a good idea to defrag catalogue URLs

                    if 'absolute_url' in config['categories'] and config['categories']['absolute_url']:
                        start_url = '/'.join(page_url.split('/')[:3]) + '/'
                    else:
                        start_url = page_url

                    #TODO: specific (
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