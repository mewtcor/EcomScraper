from selenium import webdriver
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions
from selenium.webdriver.chrome.options import Options
from scraper import config
import logging
import time


class DynamicScraper:
    def __init__(self):
        self.current_webdriver = None
        self.chrome_driver = None
        self.chrome_driver = self.init_chrome_driver()

    def init_chrome_driver(self):
        chrome_options = Options()
        chrome_options.page_load_strategy = 'eager'
        chrome_options.add_argument('--headless=new')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--user-agent=Mozilla/5.0 ecomscraper - ' + config.USER_AGENT)
        cur_webdriver = webdriver.Chrome(options=chrome_options)
        cur_webdriver.set_page_load_timeout(30)
        logging.info('Selenium Chromedriver has started.')
        return cur_webdriver

    def _specific_get(self, url: str, selenium_driver: str):
        if selenium_driver == 'phantomjs':
            logging.warning('PhantomJS is retired; using headless Chrome.')
        self.current_webdriver = self.chrome_driver
        self.chrome_driver.get(url)

        time.sleep(3)

    def get(self, url: str, selenium_driver: str, dynamic_params=None, cookies=None):
        if cookies:
            self._specific_get(url, selenium_driver)
            self.current_webdriver.delete_all_cookies()
            for cookie in cookies:
                try:
                    if selenium_driver == 'phantomjs':
                        cookie["domain"] = cookie["domain"].replace('www', '')

                    if 'expiry' in cookie:
                        cookie["expiry"] = int(cookie["expiry"])

                    self.current_webdriver.add_cookie(cookie)
                except Exception as ex:
                    logging.error(ex)

        self._specific_get(url, selenium_driver)

        if dynamic_params:
            if 'scroll_loading' in dynamic_params:
                last_height = self.current_webdriver.execute_script("return document.body.scrollHeight")

                while True:
                    # Scroll down to bottom
                    self.current_webdriver.execute_script("window.scrollTo(0, document.body.scrollHeight);")

                    # Wait to load page
                    time.sleep(dynamic_params["scroll_loading_pause"])

                    # Calculate new scroll height and compare with last scroll height
                    new_height = self.current_webdriver.execute_script("return document.body.scrollHeight")
                    if new_height == last_height:
                        break
                    last_height = new_height

            if 'scroll_loading2' in dynamic_params:
                last_height = self.current_webdriver.execute_script("return document.body.scrollHeight")
                while True:
                    try:
                        self.current_webdriver.execute_script(
                            "document.getElementsByClassName('infinite-next text-center')[0].children[0].click()")
                        time.sleep(dynamic_params["scroll_loading_pause"])

                        new_height = self.current_webdriver.execute_script("return document.body.scrollHeight")
                        if new_height == last_height:
                            break

                        last_height = new_height

                    except:
                        break

            if 'scroll_loading3' in dynamic_params:
                last_height = 500
                while True:
                    self.current_webdriver.execute_script(f"window.scrollTo(0, {last_height});")

                    # Wait to load page
                    time.sleep(dynamic_params["scroll_loading_pause"])

                    end_height = self.current_webdriver.execute_script("return document.documentElement.scrollHeight")
                    if end_height <= last_height:
                        break
                    last_height += 500

            if 'wait_until_load_element' in dynamic_params:
                WebDriverWait(self.current_webdriver, 10).until(
                    expected_conditions.visibility_of_element_located(
                        (By.CLASS_NAME, dynamic_params["wait_until_load_element"])))

            if 'pause' in dynamic_params:
                logging.info(f'Use pause {dynamic_params["pause"]}')
                time.sleep(dynamic_params["pause"])

            if 'invisibility_of_element_located' in dynamic_params:
                try:
                    WebDriverWait(self.current_webdriver, 5).until(
                        expected_conditions.invisibility_of_element_located(
                            (By.CLASS_NAME, dynamic_params["invisibility_of_element_located"])))
                except:
                    logging.error(f'Not found "until" element {dynamic_params["invisibility_of_element_located"]}')

            if 'next_button' in dynamic_params:
                last_height = self.current_webdriver.execute_script("return document.body.scrollHeight")
                try:
                    next_button = self.current_webdriver.find_element(By.ID, dynamic_params["next_button"])
                except:
                    next_button = None
                while next_button and next_button.is_displayed():
                    self.current_webdriver.execute_script(f"window.scrollTo(0, {last_height});")

                    next_button.click()
                    time.sleep(dynamic_params["next_button_pause"])

                    last_height = self.current_webdriver.execute_script("return document.body.scrollHeight") + 500
                    try:
                        next_button = self.current_webdriver.find_element(By.ID, dynamic_params["next_button"])
                    except:
                        next_button = None

            if 'next_button_xpath' in dynamic_params:
                last_height = self.current_webdriver.execute_script("return document.body.scrollHeight")
                try:
                    next_button = self.current_webdriver.find_element(By.XPATH, dynamic_params["next_button_xpath"])
                except:
                    next_button = None
                while next_button and next_button.is_displayed():
                    self.current_webdriver.execute_script(f"window.scrollTo(0, {last_height});")

                    next_button.click()
                    time.sleep(dynamic_params["next_button_pause"])

                    last_height = self.current_webdriver.execute_script("return document.body.scrollHeight") + 500
                    try:
                        next_button = self.current_webdriver.find_element(By.XPATH, dynamic_params["next_button_xpath"])
                    except:
                        next_button = None

            if 'next_button_specific_1' in dynamic_params:
                time.sleep(10)
                try:
                    panel = self.current_webdriver.find_elements(By.XPATH,
                        '//accordion/div/div[3]/div[1]/h4/a/span[2]/i')
                    if panel and panel[1].is_displayed():
                        panel[1].click()
                        time.sleep(2)
                        input_div = self.current_webdriver.find_elements(By.TAG_NAME, 'nci-input-qty')[0]
                        input = input_div.find_elements(By.TAG_NAME, 'input')[0]
                        input.send_keys(50)
                        time.sleep(5)
                except Exception:
                    pass

            if 'execute_script' in dynamic_params:
                try:
                    self.current_webdriver.execute_script(dynamic_params["execute_script"])
                    time.sleep(10)
                except Exception as ex:
                    logging.error(f'js error: {ex}')

    def close(self):
        driver, self.chrome_driver = self.chrome_driver, None
        self.current_webdriver = None
        if driver is not None:
            try:
                driver.quit()
            except Exception:
                logging.warning('Could not quit Chrome session.', exc_info=True)

    def __del__(self):
        self.close()


