import os
import unittest
from unittest.mock import patch

from tornado.testing import AsyncHTTPTestCase

from main import EcomScraperApplication, build_allowed_hosts_pattern


class AllowedHostsPatternTests(unittest.TestCase):
    def test_default_hosts_only_include_localhost_and_loopback(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop('ALLOWED_HOSTS', None)
            self.assertEqual(build_allowed_hosts_pattern(), r'(localhost|127\.0\.0\.1)')

    def test_extra_hosts_are_trimmed_deduped_and_regex_escaped(self):
        pattern = build_allowed_hosts_pattern(' mint.tail123.ts.net , localhost, 192.168.4.20 , ')
        self.assertEqual(
            pattern,
            r'(localhost|127\.0\.0\.1|mint\.tail123\.ts\.net|192\.168\.4\.20)',
        )


class AllowedHostsRoutingTests(AsyncHTTPTestCase):
    def get_app(self):
        return EcomScraperApplication(allowed_hosts='mint.tail123.ts.net, 192.168.4.20')

    def test_configured_tailscale_and_lan_hosts_are_accepted(self):
        self.assertEqual(self.fetch('/', headers={'Host': 'localhost'}).code, 200)
        self.assertEqual(self.fetch('/', headers={'Host': 'mint.tail123.ts.net'}).code, 200)
        self.assertEqual(self.fetch('/', headers={'Host': '192.168.4.20'}).code, 200)

    def test_unlisted_and_dot_wildcard_hosts_are_rejected(self):
        self.assertEqual(self.fetch('/', headers={'Host': 'attacker.example'}).code, 404)
        self.assertEqual(self.fetch('/', headers={'Host': 'mintXtail123.ts.net'}).code, 404)
