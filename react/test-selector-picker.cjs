const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const source = fs.readFileSync(`${__dirname}/src/body/selectorPicker.js`, 'utf8');
const sandboxModule = {exports: {}};
vm.runInNewContext(source.replace(/^export /gm, '') +
  '\nmodule.exports = {xpathForElement, insertPickerXpath};',
  {module: sandboxModule, CSS: {escape: value => value}});
const {xpathForElement, insertPickerXpath} = sandboxModule.exports;

const link = {localName: 'a', id: 'sku-link', classList: [], parentElement: null,
  ownerDocument: {querySelectorAll: () => [link]}, closest: () => link};
assert.equal(xpathForElement(link, 'product_link'), "//a[@id='sku-link']/@href");
assert.equal(xpathForElement(link, 'name'), "//a[@id='sku-link']/descendant-or-self::text()[normalize-space()][1]");

const article = {localName: 'article', classList: ['product_pod'], parentElement: null};
const heading = {localName: 'h3', classList: [], parentElement: article};
const productLink = {localName: 'a', id: '', classList: [], parentElement: heading,
  closest: () => productLink};
const otherArticle = {localName: 'article', classList: ['product_pod']};
const listing = {getElementsByClassName: () => [article, otherArticle]};
productLink.ownerDocument = listing;
assert.equal(xpathForElement(productLink, 'product_link'),
  "//article[contains(concat(' ', normalize-space(@class), ' '), ' product_pod ')]/h3/a/@href");

const links = JSON.stringify({products: {xpaths: ['old', 'keep']}});
assert.deepEqual(JSON.parse(insertPickerXpath(links, 'product_link', '//a/@href')).products.xpaths,
  ['//a/@href', 'keep']);
const products = JSON.stringify({product_selectors: {name: {rules: 'strip', xpath: 'old'}},
  variant_settings: {product_code: ''}, additional_selectors: {price: {xpath: ''}}});
const updated = JSON.parse(insertPickerXpath(products, 'name', '//h1/text()'));
assert.equal(updated.product_selectors.name.xpath, '//h1/text()');
assert.equal(updated.product_selectors.name.rules, 'strip');
assert.equal(JSON.parse(insertPickerXpath(products, 'product_code', '//span/text()')).variant_settings.product_code,
  '//span/text()');
console.log('Selector picker checks passed.');
