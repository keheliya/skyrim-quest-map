// DOM-stub logic checks; these do not substitute for browser/layout verification.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const path = require('node:path');
const root = path.resolve(__dirname, '..');
class Element {
  constructor() { this.innerHTML=''; this.textContent=''; this.value='all'; this.listeners={}; this.children=[]; this.classList={add(){},toggle(){}}; }
  addEventListener(name, fn) { this.listeners[name]=fn; }
  append(child) { this.children.push(child); }
  querySelectorAll() { return []; }
}
function render(data) {
  const elements = new Map();
  const get = id => { if (!elements.has(id)) elements.set(id,new Element()); return elements.get(id); };
  get('search').value=''; get('source-meta').parentElement=new Element();
  const context = {window:{SKYRIM_DATA:data,addEventListener(){},matchMedia(){return {matches:false};}},
    document:{getElementById:get,createElement:()=>new Element()},URL,requestAnimationFrame(){}};
  vm.runInNewContext(fs.readFileSync(path.join(root,'dist/app.js'),'utf8'),context);
  return get;
}
const data = JSON.parse(fs.readFileSync(path.join(root,'examples/save56/analysis.json'),'utf8'));
let get = render(data);
assert.equal((get('forest').innerHTML.match(/class="quest-node /g)||[]).length,data.summary.tracked);
assert.equal((get('risks').innerHTML.match(/class="risk-card /g)||[]).length,data.risks.length);
assert.ok(!get('forest').innerHTML.includes('undefined'));
get('search').value='nonexistent quest xyz'; get('search').listeners.input();
assert.ok(get('forest').innerHTML.includes('No quests match'));
get('reset-filters').listeners.click();
assert.ok(get('forest').innerHTML.includes('Dragonborn'));
get('track-filter').value='civil'; get('track-filter').listeners.change();
assert.ok(get('forest').innerHTML.includes('Civil War'));
assert.ok(!get('forest').innerHTML.includes('data-track-id="main"'));
get('forest').listeners.click({target:{closest(){return {dataset:{key:'civil::CW01B'}};}}});
assert.ok(get('evidence-panel').innerHTML.includes('Other branch'));
get('risk-filter').value='blocked'; get('risk-filter').listeners.change();
assert.ok(get('risks').innerHTML.includes('No checks in this category'));
const hostile=structuredClone(data);
hostile.meta.player='<img src=x onerror=alert(1)>';
hostile.tracks[0].nodes[0].title='<script>bad()</script>';
hostile.risks[0].sources=[{url:'javascript:alert(1)',title:'Bad link'}];
get=render(hostile);
assert.ok(get('character-card').innerHTML.includes('&lt;img'));
assert.ok(!get('forest').innerHTML.includes('<script>'));
assert.ok(!get('risks').innerHTML.includes('javascript:'));
get=render(null);
assert.equal(get('load-error').hidden,false);
console.log('UI logic checks passed: actual snapshot, filters, evidence selection, escaping, missing data.');
