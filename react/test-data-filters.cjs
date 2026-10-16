const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const esbuild = require('esbuild');
let rows, total;
const grid = {setData(value) { rows = value; }, update() {}, scroller: {update() {}}};
const context = {
  module: {exports: {}},
  URLSearchParams,
  window: {location: {href: ''}},
  require(name) {
    if (name.includes('workspace')) return {saveWorkspace() {}, restoreSelection() {}};
    if (name === 'react') return {Component: class {}, createElement: (type, props, ...children) => ({type, props, children})};
    if (name === 'jquery') return {};
    return {Fancy: {getWidget: id => id === 'data-products' ? grid : {set(value) { total = value; }}}};
  },
};
vm.runInNewContext(esbuild.transformSync(fs.readFileSync(`${__dirname}/src/body/Data.js`, 'utf8'),
  {loader: 'jsx', format: 'cjs'}).code, context);
const data = Object.create(context.module.exports.default.prototype);
data.state = {products: [
  {name: 'Liz Bed', product_code: 'BT-WHT', category1: 'Bedroom', category2: 'Twin Beds', category3: 'Platform'},
  {name: 'Chair', product_code: 'CH-GRY', category1: 'Outdoor', category2: 'Lounge', category3: 'Patio'},
  {name: null, product_code: null, category1: null, category2: 'Orphan', category3: 'Other'},
], query: '', category1: '', category2: '', category3: ''};
for (const [query, category1, category2, category3, expected] of [
  ['', '', '', '', 3], [' liz ', '', '', '', 1], ['bt-wht', '', '', '', 1],
  ['', 'Bedroom', '', '', 1], ['', 'Bedroom', 'Twin Beds', 'Platform', 1],
  ['', 'Outdoor', 'Twin Beds', '', 0], ['', '', 'Orphan', 'Other', 1],
  ['chair', 'Bedroom', '', '', 0], ['CH', 'Outdoor', '', '', 1], ['missing', '', '', '', 0],
]) {
  Object.assign(data.state, {query, category1, category2, category3});
  data.applyFilters();
  assert.equal(rows.length, expected, `${query}/${category1}/${category2}/${category3}`);
  assert.equal(total, `Showing ${expected} of 3 products scraped (including variants)`);
  assert.equal(data.state.products.length, 3);
}
Object.assign(data.state, {query: '', category1: 'Bedroom', category2: '', category3: ''});
assert.deepEqual(Array.from(data.getCategoryOptions(2)), ['Twin Beds']);
data.state.category2 = 'Twin Beds';
assert.deepEqual(Array.from(data.getCategoryOptions(3)), ['Platform']);
Object.assign(data.state, {category1: '', category2: 'Orphan'});
assert.deepEqual(Array.from(data.getCategoryOptions(3)), ['Other']);
data.activeSite = 1;
data.exportFiltered();
const filters = new URL(context.window.location.href, 'http://localhost').searchParams;
assert.equal(filters.get('category2'), 'Orphan');
assert.equal(filters.get('category3'), '');
data.setState = (changes, callback) => { Object.assign(data.state, changes); callback(); };
Object.assign(data.state, {category1: 'Bedroom', category2: 'Twin Beds', category3: 'Platform'});
const labels = [];
function findLabels(node) {
  if (Array.isArray(node)) return node.forEach(findLabels);
  if (!node || typeof node !== 'object') return;
  if (node.type === 'label') labels.push(node);
  node.children?.forEach(findLabels);
}
findLabels(data.render());
const select = label => labels.find(node => node.children[0] === label).children[1];
select('Category 1').props.onChange({target: {value: 'Outdoor'}});
assert.equal(data.state.category2, '');
assert.equal(data.state.category3, '');
assert.deepEqual(Array.from(data.getCategoryOptions(2)), ['Lounge']);
select('Category 2').props.onChange({target: {value: 'Lounge'}});
assert.deepEqual(Array.from(data.getCategoryOptions(3)), ['Patio']);
data.state = {products: [], query: '', category1: '', category2: '', category3: ''};
data.applyFilters();
assert.equal(rows.length, 0);
console.log('Data filter checks passed: linked category choices, combined filters, and CSV URL.');
