const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const esbuild = require('esbuild');
const values = new Map();
let ready = 0;
const context = {module: {exports: {}}, Event: class {}, window: {dispatchEvent() { ready++; }},
  localStorage: {getItem: key => values.has(key) ? values.get(key) : null,
    setItem: (key, value) => values.set(key, value)}};
vm.runInNewContext(esbuild.transformSync(fs.readFileSync(`${__dirname}/src/workspace.js`, 'utf8'),
  {format: 'cjs'}).code, context);
const {readWorkspace, saveWorkspace, restoreSelection} = context.module.exports;
assert.equal(readWorkspace('activeTab', 0), 0);
saveWorkspace('activeTab', 2);
assert.equal(readWorkspace('activeTab', 0), 2);
values.set('ecomscraper.activeTab', 'broken json');
assert.equal(readWorkspace('activeTab', 0), 0);
saveWorkspace('selection', {supplier: 1, site: 2});
const selected = [];
restoreSelection('selection', [{id: 1, sites: [{website_id: 2}]}],
  {set: value => selected.push(['supplier', value])}, {set: value => selected.push(['site', value])});
assert.deepEqual(selected, [['supplier', 1], ['site', 2]]);
saveWorkspace('selection', {supplier: 1, site: 999});
selected.length = 0;
restoreSelection('selection', [{id: 1, sites: [{website_id: 2}]}],
  {set: value => selected.push(['supplier', value])}, {set: value => selected.push(['site', value])});
assert.deepEqual(selected, [['supplier', 1]], 'Do not restore a removed website');
assert.equal(ready, 2);
context.localStorage.getItem = () => { throw Error('Storage unavailable'); };
context.localStorage.setItem = () => { throw Error('Storage unavailable'); };
assert.equal(readWorkspace('activeTab', 0), 0);
saveWorkspace('activeTab', 2);
console.log('Workspace checks passed: restoration, stale selections, invalid JSON, and unavailable storage.');
