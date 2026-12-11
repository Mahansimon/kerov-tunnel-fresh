const fs = require("node:fs");
const {webcrypto} = require("node:crypto");
const code = fs.readFileSync(__dirname+"/../web/app.js","utf8");
function load(a,b) {
  const start=code.indexOf(a),end=code.indexOf(b,start);
  if(start<0||end<0) throw Error(a);
  return Function("crypto",code.slice(start,end)+"\nreturn "+a.split(" ").at(-1))(webcrypto);
}
const draft=load("function benchmarkDraft","function createFromBenchmark");
const envelope=load("async function protectSync","function passwordInput");
(async()=>{
  const {cases,link,password}=JSON.parse(fs.readFileSync(0,"utf8"));
  const plain=await envelope(link,password,true);
  const sealed=await envelope(plain,password);
  const rows=cases.map(([engine,transport,direction])=>draft({engine,transport,direction}));
  console.log(JSON.stringify({plain,sealed,rows}));
})().catch(e=>{console.error(e);process.exitCode=1});
