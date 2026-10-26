import ipaddress
import socket
from urllib.parse import urlsplit

from lxml import etree, html


MAX_PAGE_BYTES = 2 * 1024 * 1024


def validate_page_url(url):
    parsed = urlsplit(url)
    if parsed.scheme not in ('http', 'https') or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError('Enter a public HTTP or HTTPS URL')
    try:
        addresses = socket.getaddrinfo(parsed.hostname, parsed.port or (443 if parsed.scheme == 'https' else 80))
    except socket.gaierror as error:
        raise ValueError('Could not resolve the page URL') from error
    if not addresses or any(not ipaddress.ip_address(address[4][0]).is_global for address in addresses):
        raise ValueError('The page URL must resolve to a public address')
    return url


def preview_xpath(page_html, xpath):
    if not isinstance(xpath, str) or not xpath.strip() or len(xpath) > 2048:
        raise ValueError('Enter an XPath under 2048 characters')
    try:
        matches = html.fromstring(page_html).xpath(xpath)
    except (etree.XPathError, etree.ParserError, TypeError) as error:
        raise ValueError('Invalid XPath or page HTML') from error
    if not isinstance(matches, list):
        raise ValueError('XPath must select elements, text, or attributes')
    samples = []
    for match in matches[:5]:
        sample = html.tostring(match, encoding='unicode') if isinstance(match, etree._Element) else str(match)
        samples.append(' '.join(sample.split())[:240])
    return {'count': len(matches), 'samples': samples}
