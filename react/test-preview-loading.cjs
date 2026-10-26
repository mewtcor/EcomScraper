const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const esbuild = require('esbuild');

let request;
let focusedTab;
const previewSection = {scrollIntoView() { this.scrolled = true; }};
const widgets = {};
const jquery = element => ({
  attr(key, value) { if (value === undefined) return element[key]; element[key] = value; return this; },
  find() { return this; },
  addClass() { return this; },
  text() { return 'Runs'; },
  removeClass() { return this; },
  width() { return 1200; },
});
jquery.ajax = options => { request = options; };
const context = {
  module: {exports: {}},
  require(name) {
    if (name.includes('workspace')) return {readWorkspace: (key, fallback) => fallback, saveWorkspace() {}, restoreSelection() {}};
    if (name === 'react') return {Component: class {}};
    if (name === 'jquery') return jquery;
    return {Fancy: {$() {}, getWidget: id => widgets[id], get: () => ({css() {}})}};
  },
  document: {querySelector: selector => selector === '.preview-results' ? previewSection : {},
    getElementById: id => ({focus() { focusedTab = id; }})},
};
vm.runInNewContext(esbuild.transformSync(fs.readFileSync(`${__dirname}/src/body/Configuration.js`, 'utf8'),
  {loader: 'jsx', format: 'cjs'}).code, context);
const configuration = Object.create(context.module.exports.default.prototype);
configuration.state = {};
configuration.setState = (update, callback) => { Object.assign(configuration.state, update); if (callback) callback(); };
const ids = ['configuration-links', 'configuration-products', 'configuration-varients'];
for (const id of ids) {
  widgets[id] = {
    el: {dom: {}},
    loadmask: {el: {dom: {}}},
    showLoadMask(text) { this.loading = text; },
    hideLoadMask() { this.loading = false; },
    setData(data) { this.data = data; },
    update() {},
  };
}
for (const id of ['configuration-initial-url-field', 'configuration-current-url-field',
  'configuration-links-textarea', 'configuration-products-textarea', 'run-button-dynamic']) {
  widgets[id] = {get: () => id.endsWith('textarea') ? '{}' : 'https://example.com/product'};
}
widgets['configuration-failure'] = {set(value) { this.value = value; }};
const button = widgets['configuration-button-process'] = {
  disable() { this.disabled = true; }, enable() { this.disabled = false; },
};
for (const outcome of ['success', 'error', 'cleared']) {
  configuration.activeSite = 4;
  configuration.onProcessClick();
  assert.equal(configuration.state.previewStatus, 'Loading preview…');
  assert.equal(button.disabled, true);
  for (const id of ids) {
    assert.equal(widgets[id].loading, 'Loading preview…');
    assert.equal(widgets[id].el.dom['aria-busy'], 'true');
  }
  if (outcome === 'success') {
    request.success({data: [{links: [{}, {}, {}], products: [{}], variants: [{}, {}]}]});
    assert.equal(configuration.state.previewStatus, 'Preview complete.');
    assert.equal(configuration.state.previewCounts.products, 1);
    assert.equal(configuration.state.previewCounts.variants, 2);
    assert.equal(configuration.state.previewCounts.links, 3);
  }
  if (outcome === 'error') {
    request.error({responseText: 'Preview failed'});
    assert.equal(configuration.state.previewError, 'Preview failed');
    assert.equal(configuration.state.previewStatus, 'Preview failed. Check the URL and configuration, then try again.');
  }
  if (outcome === 'cleared') delete configuration.activeSite;
  request.complete();
  assert.equal(button.disabled, outcome === 'cleared');
  for (const id of ids) {
    assert.equal(widgets[id].loading, false);
    assert.equal(widgets[id].el.dom['aria-busy'], 'false');
  }
}
console.log('Preview loading checks passed: success, failure, and cleared selection.');
widgets['configuration-links-textarea'].get = () => JSON.stringify({products: {regexps: ['', '^https://example.com/product/']}});
for (const [url, tab] of [['https://example.com/category/chairs/', 'links'],
  ['https://example.com/product/chair/', 'products']]) {
  widgets['configuration-current-url-field'].get = () => url;
  previewSection.scrolled = false;
  focusedTab = undefined;
  configuration.onProcessClick();
  assert.equal(configuration.state.previewTab, tab);
  assert.equal(previewSection.scrolled, true);
  assert.equal(focusedTab, 'preview-tab-' + tab);
  request.complete();
}
widgets['configuration-links-textarea'].get = () => JSON.stringify({products: {regexps: ['']}});
configuration.onProcessClick();
assert.equal(configuration.state.previewTab, 'products');
request.complete();
console.log('Category and product previews select and focus the correct tab.');
const failedRequest = request.data;
const savedUrlGetter = widgets['configuration-current-url-field'].get;
widgets['configuration-current-url-field'].get = () => 'https://example.com/a-different-url';
configuration.onProcessClick(null, configuration.previewRequestData);
assert.equal(request.data, failedRequest, 'Retry must preserve the failed URL and request settings');
request.complete();
widgets['configuration-current-url-field'].get = savedUrlGetter;
context.module.exports = {};
vm.runInNewContext(esbuild.transformSync(fs.readFileSync(`${__dirname}/src/Header.js`, 'utf8'),
  {loader: 'jsx', format: 'cjs'}).code, context);
const resizeIds = ['configuration-form-1', 'configuration-form-2', 'configuration-form-3', ...ids];
for (const id of resizeIds) widgets[id] = {onWindowResize() { this.resized = true; }};
context.module.exports.default.prototype.onClick({preventDefault() {}, currentTarget: {index: '1'}});
for (const id of resizeIds) assert.equal(widgets[id].resized, true);
console.log('Configuration navigation resizes every preview grid.');
