from time import sleep
from selenium import webdriver
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException
import lxml.html
import time


import requests
chrome_options = Options()
#chrome_options.add_argument("--headless")
chrome_options.add_argument('--disable-web-security')
chrome_options.add_argument("--window-size=1920x1080")
chrome_options.add_argument('--no-sandbox')
chrome_options.add_argument('--allow-running-insecure-content')
chrome_options.add_argument('--javascript-harmony')
chrome_options.add_argument('--user-agent=ecomscraper/1.0')


cur_webdriver = webdriver.Chrome(executable_path="bin/chromedriver", chrome_options=chrome_options,
                                 service_args=["--verbose", "--log-path=/tmp/chromedriver.log"])
#
# cur_webdriver = webdriver.PhantomJS(service_log_path='/tmp/ghostdriver.log',
#                                     executable_path="bin/phantomjs", service_args=['--debug=true', '--load-images=false',
#                                                                                    '--webdriver-loglevel=DEBUG',
#                                                                                    '--local-to-remote-url-access=true'])

# cur_webdriver.implicitly_wait(20)
# cur_webdriver.set_page_load_timeout(20)
try:
    cur_webdriver.get('https://www.rexelusa.com')
except TimeoutException as e:
    print(e)

cookies = [{"name": "LPSID-63033177", "path": "/", "value": "aXt5Z0RtRi-_Nho5FRSZRA", "domain": ".rexelusa.com", "secure": False, "httponly": False}, {"name": "LPVID", "path": "/", "value": "kzM2Y3ZTAyYzJkZDRiZjM2", "domain": ".rexelusa.com", "expiry": 1625999635, "secure": False, "expires": "вс, 11 июля 2021 10:33:55 GMT", "httponly": False}, {"name": "bn_u", "path": "/", "value": "6927867866195080415", "domain": ".rexelusa.com", "expiry": 1878287632, "secure": False, "expires": "пн, 09 июля 2029 10:33:52 GMT", "httponly": False}, {"name": "_gid", "path": "/", "value": "GA1.2.1051257890.1562927597", "domain": ".rexelusa.com", "expiry": 1563014031, "secure": False, "expires": "сб, 13 июля 2019 10:33:51 GMT", "httponly": False}, {"name": "_ga", "path": "/", "value": "GA1.2.2015762075.1562927597", "domain": ".rexelusa.com", "expiry": 1625999631, "secure": False, "expires": "вс, 11 июля 2021 10:33:51 GMT", "httponly": False}, {"name": "userAccessRights", "path": "/", "value": "%7BcanPlaceOrder%3Dtrue%2C+canOrderWithoutProject%3Dfalse%2C+canSeePrices%3Dtrue%7D", "domain": "www.rexelusa.com", "expiry": 1594463630, "secure": True, "expires": "сб, 11 июля 2020 10:33:50 GMT", "httponly": True}, {"name": "userLiveChat", "path": "/", "value": "CustomerID%3D450380%3BCStatus%3Dtrue%3BUsername%3DbC36K6Er8MCuBJmjLOtNrQ%3D%3D%3BAccountName%3DREXEL+USA+GUEST+ORDERING+ACCT+WEB%3BRole%3DEnglish%3BStoreNumber%3DMD+-+Capitol+Heights+-3180%3BStoreZipCode%3D3180", "domain": "www.rexelusa.com", "expiry": 1625999630, "secure": True, "expires": "вс, 11 июля 2021 10:33:50 GMT", "httponly": True}, {"name": "userLastName", "path": "/", "value": "+Chopra", "domain": "www.rexelusa.com", "expiry": 1625999630, "secure": True, "expires": "вс, 11 июля 2021 10:33:50 GMT", "httponly": True}, {"name": "userFirstName", "path": "/", "value": "Shivan", "domain": "www.rexelusa.com", "expiry": 1625999630, "secure": True, "expires": "вс, 11 июля 2021 10:33:50 GMT", "httponly": True}, {"name": "userAccountInfo", "path": "/", "value": "450380%3AREXEL+USA+GUEST+ORDERING+ACCT+WEB", "domain": "www.rexelusa.com", "expiry": 1625999630, "secure": True, "expires": "вс, 11 июля 2021 10:33:50 GMT", "httponly": True}, {"name": "languageCookie", "path": "/", "value": "\"\"", "domain": "www.rexelusa.com", "expiry": 1578479630, "secure": True, "expires": "ср, 08 янв. 2020 10:33:50 GMT", "httponly": True}, {"name": "acceleratorSecureGUID", "path": "/", "value": "705da4bd7ca72b7e7e2249ff54d9321568083fc8", "domain": "www.rexelusa.com", "secure": True, "httponly": True}, {"name": "_gcl_au", "path": "/", "value": "1.1.1038888135.1562927597", "domain": ".rexelusa.com", "expiry": 1570703597, "secure": False, "expires": "чт, 10 окт. 2019 10:33:17 GMT", "httponly": False},
           {"name": "JSESSIONID", "path": "/usr", "value": "4EBE39A0F5DDE6738CCE19ED0901C6B6.app2", "domain": "www.rexelusa.com", "secure": True, "httponly": True}, {"name": "userLogin", "path": "/usr/", "value": "arcasupply", "domain": "www.rexelusa.com", "expiry": 1625999630, "secure": True, "expires": "вс, 11 июля 2021 10:33:50 GMT", "httponly": True}, {"name": "SITE_USER", "path": "/usr/", "value": "arcasupply", "domain": "www.rexelusa.com", "expiry": 1596623630, "secure": True, "expires": "ср, 05 авг. 2020 10:33:50 GMT", "httponly": True}]
try:
    cur_webdriver.delete_all_cookies()
except TimeoutException as e:
    print(e)
for cookie in cookies:
    try:
        cookie["domain"] = cookie["domain"].replace('www', '')
        cur_webdriver.add_cookie(cookie)
    except Exception as ex:
        print(ex)

# cur_webdriver.implicitly_wait(20)
# cur_webdriver.set_page_load_timeout(20)
try:
    cur_webdriver.get('https://www.rexelusa.com/usr/Root-Category/Boxes%2C-Enclosures/Boxes---Explosionproof/Conduit-Junction-Boxes/GRUJ---Type/Appleton-GRUJ-2P-Conduit-Outlet-Box%2C-Type-GRUJ%2C-Explosionproof%2C-Dust-Ignitionproof/p/27815?prevPageNumber=0')
except TimeoutException as e:
    print(e)

#cur_webdriver.get('https://www.chacos.com/US/en/mens-shoes-view-all/')


time.sleep(5)


SCROLL_PAUSE_TIME = 4

#scroll 500 pixels a time to end page
last_height = 500
while True:
    cur_webdriver.execute_script(f"window.scrollTo(0, {last_height});")

    # Wait to load page
    time.sleep(SCROLL_PAUSE_TIME)

    end_height = cur_webdriver.execute_script("return document.body.scrollHeight")
    if end_height <= last_height:
        break
    last_height += 500

tree = lxml.html.fromstring(cur_webdriver.page_source, base_url='https://www.chacos.com/')
element = tree.xpath("//div[@class='product-tile']")

print(len(element))

#
# frame_name = str(element[0])
#
# cur_webdriver.switch_to.frame(frame_name)
#
# buttons = cur_webdriver.find_elements_by_class_name("shopify-buy__btn")[:-1]
# index = 0
# while index < len(buttons):
#     button = buttons[index]
#
#     coordinates = button.location_once_scrolled_into_view
#     print(f'--{coordinates["x"]},{coordinates["y"]+5}')
#     cur_webdriver.execute_script(f'window.scrollTo( {coordinates["x"]},{coordinates["y"]+5} )')
#
#     # actions = ActionChains(cur_webdriver)
#     # actions.move_to_element(button).perform()
#
#     button.click()
#
#     cur_webdriver.switch_to.default_content()
#     cur_webdriver.switch_to.frame('frame-modal')
#
#     close_button = cur_webdriver.find_elements_by_class_name("shopify-buy__btn--close")[0]
#     close_button.click()
#
#     cur_webdriver.switch_to.default_content()
#     cur_webdriver.switch_to.frame(frame_name)
#
#     buttons = cur_webdriver.find_elements_by_class_name("shopify-buy__btn")[:-1]
#     index += 1


# WebDriverWait(cur_webdriver, 5).until(
#                             expected_conditions.visibility_of_any_elements_located(
#                                 (By.CLASS_NAME, 'shopify-buy__btn')))
# sleep(5)

# cur_webdriver.switch_to.frame("frame-productSet-425635146");
# page_html = cur_webdriver.page_source

# with open('test.html', 'w') as f:
#     f.write(page_html)


