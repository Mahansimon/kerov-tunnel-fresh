/* Lightweight DOM boundary for JS startup, layout choices and navigation. */
const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict");
const js=fs.readFileSync(__dirname+"/../web/app.js","utf8"),html=fs.readFileSync(__dirname+"/../web/index.html","utf8");
const nodes=new Map();
const noop=()=>{};
function el(name="div"){
  const attrs={},classes=new Set();
  const ctx=new Proxy({createLinearGradient:()=>({addColorStop:noop}),measureText:()=>({width:1})},{get:(o,k)=>o[k]||noop});
  const node={tagName:name.toUpperCase(),dataset:{},style:{},options:[],value:"",textContent:"",hidden:false,children:[],open:false,addEventListener:noop,
    classList:{add:k=>classes.add(k),remove:k=>classes.delete(k),toggle:(k,v)=>v?classes.add(k):classes.delete(k),contains:k=>classes.has(k)},
    getAttribute:k=>attrs[k]||null,setAttribute(k,v){attrs[k]=v;if(k==="id")nodes.set(v,this);},removeAttribute:k=>delete attrs[k],
    before:noop,append(...v){this.children.push(...v)},replaceChildren(...v){this.children=v},getBoundingClientRect(){return {width:330,height:160}},
    getContext:()=>ctx,querySelector:()=>el(),querySelectorAll:()=>[],contains:()=>false,matches:()=>false,reset:noop,remove:noop,close:noop,scrollIntoView:noop,focus:noop};
  node.parentElement={addEventListener:noop};
  return node;
}
for (const [,tag,id] of html.matchAll(/<([\w-]+)[^>]*?\sid="([^"]+)"/g)){
  assert(!nodes.has(id),"duplicate ID "+id);
  const e=el(tag);e.id=id;e.setAttribute("id",id);
  if(tag==="select")e.options=Array.from(html.split('id="'+id+'"')[1].split("</select>")[0].matchAll(/value="([^"]+)"/g),m=>({value:m[1]}));
}
const doc={getElementById:id=>nodes.get(id),createElement:el,documentElement:el(),querySelector:()=>el(),querySelectorAll:()=>[],addEventListener:noop,visibilityState:"visible"};
const context={document:doc,window:{addEventListener:noop},localStorage:{getItem:()=>null,removeItem:noop,setItem:noop},devicePixelRatio:1,
 ResizeObserver:class{observe(){}},getComputedStyle:()=>({getPropertyValue:()=>"#f06931"}),setTimeout:noop,clearTimeout:noop,
 fetch:()=>new Promise(noop),AbortSignal,crypto:require("node:crypto").webcrypto,console,assert,URL,TextEncoder,TextDecoder,requestAnimationFrame:noop};
const checks = [
 'assert.equal(filteredLogs("tcp failure\\nTCP warn retry\\nTCP warn ok","tcp -retry","warnings").join(),"TCP warn ok");',
 'assert.equal(filteredLogs("tcp ERROR\\nTCP warn retry\\nTCP warn ok","tcp","errors").length,1);',
 'assert.equal(filteredLogs("note\\nnormal","-note").join(),"normal");',
 'assert.equal(archiveRows([],7,0).length,7);',
 'assert(validOrder(tileNames));assert(!validOrder([...tileNames.slice(1),"node"]));moveTile("fleet",0);assert.equal(order[0],"fleet");applyOrder(tileNames);',
 'const week=archiveRows([{sample:86400,count:1,rx:0}],7,7*86400);assert.equal(week.length,7);assert.equal(week[0].rx,0);assert.equal(week[1].rx,undefined);',
 'assert.equal(archiveRows([],365,86400).length,365);',
 'state.snapshot.tunnels=Array.from({length:1000},(_,i)=>({name:"tun"+i,status:"active",engine:"dagger",transport:"tcp"}));renderTunnels();assert.equal(visibleNames.length,24);$("tunnel-next").onclick();assert.equal(visibleNames[0],"tun24");state.pageIndex=1000;renderTunnels();assert.equal(visibleNames.length,16);',
 'showPanel({viewer:true,role:"operator"});renderOps(state.snapshot.tunnels.slice(0,2));assert(!$("ops").hidden);showLogin();assert($("ops").hidden);',
 'assert.equal(displayPrefs.size,"regular");syncPrefs({size:"bad",face:"system"});assert.equal(displayPrefs.size,"regular");assert.equal(displayPrefs.face,"system");',
 'assert.equal(csvText([["=1","x,y"]]),"\\"\\x27=1\\",\\"x,y\\"");',
 'state.snapshot={metrics:{sample:Date.now()/1000,rx:12,tx:3},tunnels:[{name:"test",engine:"rakhsh",transport:"tcp",status:"failed",throughput:[12,3],traffic:{today:[4,6]}}]};',
 'showPanel({viewer:true,version:"v2.5.0"});await navigate("tools");assert.equal(state.page,"overview");await navigate("statistics");assert.equal(state.page,"statistics");',
 'assert.equal(reportRows()[0][1],10);state.lang="en";updateLanguage();showLogin();assert.equal(chosen.size,0);',
 'showPanel({viewer:false});await navigate("tunnels");assert.equal(state.page,"tunnels");await navigate("settings");assert.equal(state.page,"settings");',
 'state.history=[{winner:{engine:"rakhsh",mbps:5,ul_mbps:3,p95:22}}];renderHistory();assert.equal(historyRows()[0][8],22);',
 'for(const [,key] of html.matchAll(/data-(?:text|aria|placeholder)="([^"]+)"/g))assert.ok(translations[key],key);'
];
context.html=html;
vm.runInNewContext(js+"\n(async()=>{"+checks.join("\n")+"})()",context).then(()=>console.log("UI logic passed")).catch(error=>{console.error(error);process.exitCode=1;});
