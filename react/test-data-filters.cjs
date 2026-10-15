const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const esbuild = require('esbuild');
let rows, total;
const grid = {setData(value) { rows = value; }, update() {}, scroller: {update() {}}};
const context = {
  module: {exports: {}},
  require(name) {
    if (name.includes('workspace')) return {saveWorkspace() {}, restoreSelection() {}};
    if (name === 'react') return {Component: class {}};
    if (name === 'jquery') return {};
    return {Fancy: {getWidget: id => id === 'data-products' ? grid : {set(value) { total = value; }}}};
  },
};
vm.runInNewContext(esbuild.transformSync(fs.readFileSync(`${__dirname}/src/body/Data.js`, 'utf8'),
  {loader: 'jsx', format: 'cjs'}).code, context);
const data = Object.create(context.module.exports.default.prototype);
data.state = {products: [
  {name: 'Liz Bed', product_code: 'BT-WHT', category1: 'Bedroom', category2: 'Twin Beds'},
  {name: 'Chair', product_code: 'CH-GRY', category1: 'Outdoor', category2: 'Lounge'},
  {name: null, product_code: null, category1: null, category2: null},
], query: '', category: ''};
for (const [query, category, expected] of [
  ['', '', 3], [' liz ', '', 1], ['bt-wht', '', 1], ['', 'Twin Beds', 1],
  ['chair', 'Bedroom', 0], ['CH', 'Outdoor', 1], ['missing', '', 0],
]) {
  Object.assign(data.state, {query, category});
  data.applyFilters();
  assert.equal(rows.length, expected, `${query}/${category}`);
  assert.equal(total, `Showing ${expected} of 3 products scraped (including variants)`);
  assert.equal(data.state.products.length, 3);
}
data.state = {products: [], query: '', category: ''};
data.applyFilters();
assert.equal(rows.length, 0);
console.log('Data filter checks passed: name, SKU, both categories, combined filters, empty results, and clearing.');
