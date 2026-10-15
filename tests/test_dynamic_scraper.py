import unittest
from unittest.mock import MagicMock, patch

from scraper.dynamic_scraper import DynamicScraper
from scraper.http_tools import HttpTools


class DynamicRuntimeTests(unittest.TestCase):
    def test_modern_chrome_startup_and_cleanup(self):
        with patch('scraper.dynamic_scraper.webdriver.Chrome') as chrome:
            scraper = DynamicScraper()
            chrome.assert_called_once()
            self.assertEqual(set(chrome.call_args.kwargs), {'options'})
            self.assertEqual(chrome.call_args.kwargs['options'].page_load_strategy, 'eager')
            scraper.close()
            scraper.close()
            chrome.return_value.quit.assert_called_once()

    def test_failed_navigation_has_bounded_retries(self):
        browser = MagicMock()
        browser.get.side_effect = RuntimeError('browser disconnected')
        tools = HttpTools()
        with patch('scraper.http_tools.DynamicScraper', side_effect=[browser, browser,
                   AssertionError('Exceeded retry limit')]), \
             patch('scraper.http_tools.sleep'), patch('scraper.http_tools.logging.error'):
            with self.assertRaisesRegex(RuntimeError, 'browser disconnected'):
                tools.get_page_html('https://example.com', use_selenium=True,
                                    max_get_url_attempts=2)
        self.assertEqual(browser.get.call_count, 2)
        self.assertEqual(browser.close.call_count, 2)

    def test_required_element_timeout_is_not_swallowed(self):
        from selenium.common.exceptions import TimeoutException
        with patch('scraper.dynamic_scraper.webdriver.Chrome'), \
             patch('scraper.dynamic_scraper.WebDriverWait') as wait, \
             patch('scraper.dynamic_scraper.time.sleep'):
            wait.return_value.until.side_effect = TimeoutException('missing product')
            scraper = DynamicScraper()
            try:
                with self.assertRaises(TimeoutException):
                    scraper.get('https://example.com', None,
                                dynamic_params={'wait_until_load_element': 'product'})
            finally:
                scraper.close()


if __name__ == '__main__':
    unittest.main()
