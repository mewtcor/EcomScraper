import logging
from time import sleep
from urllib.parse import urljoin
from scraper import config
import requests
import urllib
from scraper.dynamic_scraper import DynamicScraper


class element_has_css_class(object):
  """An expectation for checking that an element has a particular css class.

  locator - used to find the element
  returns the WebElement once it has the particular css class
  """
  def __init__(self, locator, css_class):
    self.locator = locator
    self.css_class = css_class

  def __call__(self, driver):
    element = driver.find_element(*self.locator)   # Finding the referenced element
    if self.css_class in element.get_attribute("class"):
        return element
    else:
        return False


class HttpTools:
    agent_name = ""
    webdriver = None

    def __init__(self):
        # logging.info('Starting Selenium Chromedriver...')
        self.agent_name = config.USER_AGENT
        self.headers = {'User-Agent': self.agent_name}

        self.dynamic_scraper = None

    def get_page_html(self, url, use_selenium=False, cookies=None, wait_until_load_element=None, selenium_driver=None,
                      max_get_url_attempts=3, dynamic_params=None, max_page_bytes=None):
        response_info = None
        status_code = None
        page_html = None
        attempt = 0
        dynamic_params = dict(dynamic_params or {})

        if 'chick.com' not in url:
            url = urllib.parse.unquote(url.replace('+', ' '))

        while status_code != 200 and attempt < max_get_url_attempts:
            attempt += 1
            if use_selenium:
                logging.info('Use selenium')

                if wait_until_load_element:
                    if not dynamic_params:
                        dynamic_params = {}

                    dynamic_params["wait_until_load_element"] = wait_until_load_element

                try:
                    if self.dynamic_scraper is None:
                        self.dynamic_scraper = DynamicScraper()
                    self.dynamic_scraper.get(url, selenium_driver, cookies=cookies, dynamic_params=dynamic_params)
                    page_html = self.dynamic_scraper.current_webdriver.page_source
                    if max_page_bytes:
                        from scraper.selector_picker import validate_page_url
                        validate_page_url(self.dynamic_scraper.current_webdriver.current_url)
                    if max_page_bytes and len(page_html.encode('utf-8')) > max_page_bytes:
                        raise ValueError('Page is too large for the selector picker')
                except Exception as ex:
                    logging.error(f'Error in selenium: {str(ex)}. Try again.')
                    self.close()
                    if attempt == max_get_url_attempts:
                        raise
                    sleep(5 * attempt)
                    continue

                status_code = 200
                response_info = "Selenium does not give access to HTTP response."
                break
            else:
                if cookies:
                    jar = requests.cookies.RequestsCookieJar()
                    for cookie in cookies:
                        jar.set(cookie["name"], cookie["value"], path=cookie["path"])

                    cookies = jar

                response = requests.get(url, headers=self.headers, cookies=cookies, timeout=30,
                                        stream=bool(max_page_bytes), allow_redirects=not bool(max_page_bytes))
                try:
                    status_code = response.status_code
                    if status_code == 200:
                        if max_page_bytes:
                            chunks = []
                            size = 0
                            for chunk in response.iter_content(65536):
                                size += len(chunk)
                                if size > max_page_bytes:
                                    raise ValueError('Page is too large for the selector picker')
                                chunks.append(chunk)
                            response._content = b''.join(chunks)
                        if response.encoding == 'ISO-8859-1':
                            from lxml import html
                            response.encoding = html.fromstring(response.content).getroottree().docinfo.encoding
                        page_html = response.text
                        response_info = str({name: value for name, value in response.headers.items()
                                             if name.lower() != 'set-cookie'})
                        break
                finally:
                    response.close()

            sleep(5 * attempt)

        if page_html:
            page_html = page_html.replace('<?xml version="1.0" encoding="UTF-8"?>', '')
        else:
            raise Exception('Not 200 status ' + url)

        return page_html, response_info, status_code

    def close(self):
        if self.dynamic_scraper is not None:
            self.dynamic_scraper.close()
            self.dynamic_scraper = None


    def retrieve_robots_file(self, url):
        robots_url = urljoin(url, "robots.txt")
        try:
            response = requests.get(robots_url, headers=self.headers, timeout=30)
        except Exception as ex:
            logging.error(ex)
            return None
        if response.status_code == 200:
            return response.text
        else:
            logging.info(f"No robots.txt at {url}")
            return None


