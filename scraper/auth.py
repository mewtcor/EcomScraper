import time
import requests
from urllib.parse import parse_qsl
from lxml import etree
from scraper.dynamic_scraper import DynamicScraper
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By


def dynamic_auth(config, selenium_driver):
    ds = DynamicScraper()
    ds.get(config["url"], selenium_driver)

    for field in config["fields"]:
        elem = ds.current_webdriver.find_element(By.XPATH, field["xpath"])
        elem.send_keys(field["value"])

    button = ds.current_webdriver.find_element(By.XPATH, config["submit_button_xpath"])
    try:
        button.click()
    except TimeoutException as e:
        print(e)

    time.sleep(5)

    if 'b2busa.northasg.com' in ds.current_webdriver.current_url:
        modal = ds.current_webdriver.find_element(By.ID, 'other-session-modal')
        if modal:
            button = modal.find_element(By.CLASS_NAME, 'btn-primary')
            button.click()
            time.sleep(5)

    return ds.current_webdriver.get_cookies()


def get_auth_cookies(config, selenium_driver):
    if config["type"] == 'dynamic':
        return dynamic_auth(config, selenium_driver)
    else:
        session = requests.Session()
        data = config['data']
        if 'macewen.co.nz' in config['url']:
            response = session.get('https://www.macewen.co.nz/user/login/')
            parsed_elements_tree = etree.fromstring(response.text, etree.HTMLParser())
            xpath_result = parsed_elements_tree.xpath("//input[@name='xmci_csrf_token']/@value")
            data = dict(parse_qsl(data)) if isinstance(data, str) else dict(data)
            data['xmci_csrf_token'] = xpath_result[0]

        response = session.post(config['url'], data=data,
                                headers=config['headers'])

        if response.status_code == 200:
            return session.cookies.get_dict()
        else:
            raise Exception("Does not auth")
