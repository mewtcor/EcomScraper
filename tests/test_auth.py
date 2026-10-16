import unittest
from unittest.mock import MagicMock, call, patch

from selenium.webdriver.common.by import By

from scraper.auth import get_auth_cookies


class AuthTests(unittest.TestCase):
    def test_static_login_uses_configured_credentials_with_csrf_token(self):
        session = MagicMock()
        session.get.return_value.text = '<input name="xmci_csrf_token" value="csrf-test">'
        session.post.return_value.status_code = 200
        session.cookies.get_dict.return_value = {'session': 'test'}
        config = {'type': 'static', 'url': 'https://macewen.co.nz/user/login/',
                  'data': 'login_username=test-user&login_password=test-pass', 'headers': {}}

        with patch('scraper.auth.requests.Session', return_value=session):
            self.assertEqual(get_auth_cookies(config, None), {'session': 'test'})

        self.assertEqual(session.post.call_args.kwargs['data'], {
            'login_username': 'test-user', 'login_password': 'test-pass',
            'xmci_csrf_token': 'csrf-test'})

    def test_dynamic_login_uses_current_selenium_locators(self):
        field = MagicMock()
        submit = MagicMock()
        modal = MagicMock()
        driver = MagicMock()
        driver.current_url = 'https://b2busa.northasg.com/account'
        driver.find_element.side_effect = [field, submit, modal]
        driver.get_cookies.return_value = [{'name': 'session', 'value': 'test'}]
        browser = MagicMock(current_webdriver=driver)
        config = {'type': 'dynamic', 'url': 'https://example.com/login',
                  'fields': [{'xpath': '//input[@name="user"]', 'value': 'test-user'}],
                  'submit_button_xpath': '//button[@type="submit"]'}

        with patch('scraper.auth.DynamicScraper', return_value=browser), patch('scraper.auth.time.sleep'):
            cookies = get_auth_cookies(config, 'chrome')

        browser.get.assert_called_once_with(config['url'], 'chrome')
        self.assertEqual(driver.find_element.call_args_list, [
            call(By.XPATH, '//input[@name="user"]'),
            call(By.XPATH, '//button[@type="submit"]'),
            call(By.ID, 'other-session-modal'),
        ])
        modal.find_element.assert_called_once_with(By.CLASS_NAME, 'btn-primary')
        field.send_keys.assert_called_once_with('test-user')
        submit.click.assert_called_once()
        modal.find_element.return_value.click.assert_called_once()
        self.assertEqual(cookies, [{'name': 'session', 'value': 'test'}])


if __name__ == '__main__':
    unittest.main()
