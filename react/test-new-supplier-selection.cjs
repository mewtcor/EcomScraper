const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const esbuild = require('esbuild');

const storage = new Map();
const requests = [];
const widgets = {};
const settings = {open: false};
let configuration;

const context = {
  module: {exports: {}},
  Event: class {},
  window: {dispatchEvent() {}},
  localStorage: {
    getItem: key => storage.get(key) ?? null,
    setItem: (key, value) => storage.set(key, value),
  },
};
vm.runInNewContext(esbuild.transformSync(fs.readFileSync(`${__dirname}/src/workspace.js`, 'utf8'),
  {format: 'cjs'}).code, context);
const workspace = context.module.exports;
const widget = id => widgets[id] ||= {
  get() { return this.value; },
  set(value) {
    this.value = value;
    if (id === 'configuration-combo-suppliers') configuration.onSupplierChange(this, value);
    if (id === 'configuration-combo-sites') configuration.onSiteChange(this, value);
  },
  setData(data) { this.data = data; },
  clear() {}, enable() {}, disable() {}, hide() {}, hideBar() {}, showBar() {},
};
class Form {
  constructor(options) { this.save = options.buttons.find(button => button.text === 'Save').handler; }
  get(name) { return this.values[name]; }
  show() {}
  hide() {}
}
const jquery = () => ({});
jquery.ajax = options => { requests.push(options); };
context.document = {querySelector: selector => selector === '.configuration-settings' ? settings : {}};
context.require = name => {
  if (name.includes('workspace')) return workspace;
  if (name === 'react') return {Component: class {}};
  if (name === 'jquery') return jquery;
  return {Fancy: {Form, getWidget: widget, each: (items, callback) =>
    Object.entries(items).forEach(([name, item]) => callback(item, name))}};
};
context.module = {exports: {}};
vm.runInNewContext(esbuild.transformSync(fs.readFileSync(`${__dirname}/src/body/Configuration.js`, 'utf8'),
  {loader: 'jsx', format: 'cjs'}).code, context);
configuration = Object.create(context.module.exports.default.prototype);
configuration.sitesMap = {};
configuration.pickerRequestId = 0;
configuration.state = {pickerSnapshot: {html: 'old'}, pickerXpath: '//old', pickerResult: {count: 1}, pickerStatus: 'old'};
configuration.setState = updates => Object.assign(configuration.state, updates);
context.localStorage.setItem = () => { throw Error('Storage unavailable'); };
configuration.onClickNewSupplier();
assert.equal(configuration.state.pickerSnapshot, null, 'Changing supplier clears the picker page');
configuration.formNewSupplier.values = {supplier: 'New Supplier'};
configuration.formNewSupplier.save.call(configuration.formNewSupplier);
assert.equal(requests.at(-1).url, '/api/v1/suppliers/');
requests.at(-1).success({data: {supplier_id: 42}});
assert.equal(requests.at(-1).url, '/api/v1/suppliers/');
requests.at(-1).success({data: {'New Supplier': {supplier_id: 42, websites: []}}});
assert.equal(widget('configuration-combo-suppliers').value, 42, 'New supplier should be selected');
configuration.onClickNewSite();
configuration.formNewSite.values = {name: 'Site', url: 'https://example.com'};
configuration.formNewSite.save.call(configuration.formNewSite);
assert.equal(JSON.parse(requests.at(-1).data).supplier_id, 42, 'Website should use the new supplier ID');
requests.at(-1).success({data: {website_id: 99}});
assert.equal(requests.at(-1).url, '/api/v1/suppliers/');
requests.at(-1).success({data: {'New Supplier': {supplier_id: 42,
  websites: [{website_id: 99, website_name: 'Site'}]}}});
assert.equal(widget('configuration-combo-sites').value, 99, 'New website should be selected');
assert.equal(settings.open, true, 'Scrape settings should be expanded');
requests.find(request => request.url === '/api/v1/config/99').success({data: [{
  initial_url: 'https://example.com', config_links: {}, config_products: {},
}]});
assert.deepEqual(JSON.parse(widget('configuration-links-textarea').value).products.xpaths, ['']);
assert.ok(JSON.parse(widget('configuration-products-textarea').value).product_selectors.name);
assert.ok(JSON.parse(widget('configuration-products-textarea').value).product_selectors.category2);
assert.ok(JSON.parse(widget('configuration-products-textarea').value).product_selectors.category3);
widget('configuration-current-url-field').set('https://example.com');
configuration.loadPickerPage();
const staleFetch = requests.at(-1);
configuration.onSiteClear();
staleFetch.success({data: {html: '<h1>Old site</h1>', url: 'https://example.com'}});
staleFetch.complete();
assert.equal(configuration.state.pickerSnapshot, null, 'A finished fetch cannot restore a cleared site');
configuration.state.pickerSnapshot = {html: '<h1>Old value</h1>'};
configuration.state.pickerXpath = '//h1';
configuration.state.pickerField = 'name';
configuration.validatePickerXpath();
const staleCheck = requests.at(-1);
configuration.state.pickerXpath = '//p';
staleCheck.success({data: {count: 1, samples: ['Old value']}});
assert.equal(configuration.state.pickerResult, null, 'An edited XPath cannot receive an old result');
console.log('New supplier and website selection, settings, and templates passed.');
