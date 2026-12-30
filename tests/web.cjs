// DOMの最小代替で、描画と絞り込みをブラウザ外から回帰テストする
const fs=require("node:fs"), vm=require("node:vm"), assert=require("node:assert/strict");
class Element{
 constructor(){this.children=[];this.value=""}
 append(...v){this.children.push(...v)}
 add(v){this.append(v)}
 replaceChildren(...v){this.children=v}
}
const els={};
global.document={createElement:()=>new Element(),getElementById:id=>(els[id]??=new Element())};
document.getElementById("sort").value="score";
global.Option=class{};
global.window={};
require("../docs/catalog.js");
vm.runInThisContext(fs.readFileSync(__dirname+"/../docs/app.js","utf8"));
assert.equal(els.rows.children.length,window.CATALOG.rows.length);
const first=els.rows.children[0];
first.open=true;first.ontoggle();assert.equal(first.children.length,2);
els.sample.value="top";draw();assert.equal(els.rows.children.length,30);
els.sample.value="";els.q.value="ＲＳＤＢ 土工";draw();assert.equal(els.rows.children.length,1);
els.q.value="";els.access.value="E";draw();assert.ok(els.rows.children.length>=1);
els.access.value="";els.sort.value="count";draw();
assert.equal(els.rows.children[0].children[0].children[3].textContent,"確度 高");
els.format.value="COPC";draw();assert.ok(els.rows.children.length>=1);
els.format.value="";els.sample.value="other";draw();assert.equal(els.rows.children.length,3);
els.sample.value="dpf";draw();assert.equal(els.rows.children.length,1);
els.sample.value="";els.catalog.value="河川・排水";draw();assert.ok(els.rows.children.length>1);
console.log("Web filters, detail, order OK");
