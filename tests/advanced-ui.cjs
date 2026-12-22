/* Local realistic fixture acceptance for advanced UI only. Nothing is sent to a server. */
const {chromium}=require("playwright");
const fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict");
const web=path.join(__dirname,"..","web"),now=Math.floor(Date.now()/1000);
const names=["Backhaul-01","Rakhsh-01","Overal-01","C-Tunnel-01"];
const engines=["backhaul","rakhsh","overal","ctunnel"];
const throughput=[1084.7,823.9,658.1,412.7];
// Distinct, plausible measured-series fixtures only; production never generates points.
const fixtureSeries=[
 [810,796,831,825,850,870,861,910,940,920,901,970,1010,1032,981,997,1040,1086,1044,1032,1120,1154,1096,1124,1160,1119,1084.7],
 [540,522,563,588,561,587,631,662,652,671,620,640,675,702,681,716,734,728,701,742,790,830,804,774,811,796,823.9],
 [370,398,390,415,409,434,472,494,476,488,462,495,526,524,542,519,563,582,574,556,610,631,644,620,650,637,658.1],
 [226,240,232,248,255,249,277,290,302,279,293,310,305,324,315,342,350,333,341,368,384,395,370,399,407,393,412.7]
];
const samples=engines.flatMap((engine,i)=>fixtureSeries[i].map(mbps=>({engine,transport:"tcp",direction:"reverse",mbps,rtt:38.7+i*10,loss:.12+i*.1})));
const routes=names.slice(0,3).map((name,i)=>({name,engine:engines[i],transport:"tcp",direction:"reverse",healthy:i!==2,udpHealthy:i===0,
  reason:i===2?"timeout":"ready",udpReason:i===0?"ready":"pending",protocols:["tcp","udp"],speed:throughput[i],latency:38.7+i*8,
  success:i===2?60:100,weight:60-i*20,active:24-i*8,total:521-i*120,preferred:i===0,draining:i===2}));
const balance={active:true,probeActive:false,listenAddress:"203.0.113.1",listenPort:443,protocols:["tcp","udp"],
  policy:{strategy:"balanced",rotationGB:10},appliedStrategy:"balanced",preferred:names[0],lastAssigned:names[0],rejected:0,
  udpPreferred:names[0],udpRejected:0,routes,configured:routes.map(r=>({name:r.name,engine:r.engine,transport:r.transport})),catalog:[],catalogSkipped:[]};
const doctor={platform:{architecture:"amd64",os:"Ubuntu",version:"24.04",supported:true},
  resources:{cpu_percent:12,memory_percent:42,memory_available_mib:1240,disk_percent:92,disk_free_gib:3.2},
  dependencies:[{name:"python3",present:true,optional:false},{name:"jq",present:false,optional:true}],
  cores:[{name:"backhaul",present:true,optional:false},{name:"rakhsh",present:true,optional:false}],
  services:[{name:"kerov-web.service",status:"active",reason:"Running or active",result:"success",memory_mib:42,cpu_seconds:4,restarts:0,config:"present"},
    {name:"kerov-bh-lab.service",status:"failed",reason:"Process timed out",result:"timeout",memory_mib:null,cpu_seconds:12,restarts:2,config:"present"}],
  backups:{encrypted_count:2,legacy_count:1},warnings:["Local disk usage 92%. Review free space.","One service failed."]};
let history=[];
async function serve(route){
  const u=new URL(route.request().url()),p=u.pathname;
  if(u.host!=="kerov.test")return route.abort();
  if(p.startsWith("/api/")){
    assert.equal(route.request().method(),"GET","Fixture must not mutate services");
    const result=p==="/api/session"?{username:"admin",role:"admin",viewer:false,version:"v6.4.0"}:
      p==="/api/snapshot"?{metrics:{sample:now,cpu:12,ram:42,disk:92,memory:[2**30,4*2**30],storage:[20*2**30,50*2**30],uptime:1065600,rx:182.4,tx:96.2},tunnels:names.map((name,i)=>({name,engine:engines[i],transport:"tcp",status:i===3?"inactive":"active",throughput:[throughput[i],42],speedTest:true}))}:
      p==="/api/history"?{history}:p==="/api/doctor"?doctor:
      p==="/api/balance"||p==="/api/balance/status"?balance:
      p==="/api/watch-report"?{age:10,stale:false,checks:[],errors:[]}:
      p==="/api/cores"?Object.fromEntries(engines.map(e=>[e,true])):p==="/api/inventory"?{}:
      p==="/api/scopes"?{users:[],names:[],adminOtpEnabled:true}:p==="/api/audit"?{available:true,events:[]}:
      p==="/api/timeline"?{samples:[],daily:[],events:[],persistent:true}:p==="/api/notices"?{events:[]}:{};
    return route.fulfill({status:200,contentType:"application/json",body:JSON.stringify(result)});
  }
  const f=p==="/"?path.join(web,"index.html"):path.join(web,p.slice(1));
  if(!f.startsWith(web)||!fs.existsSync(f))return route.fulfill({status:404});
  const type=p.endsWith(".js")?"application/javascript":p.endsWith(".css")?"text/css":p.endsWith(".woff2")?"font/woff2":p.endsWith(".ttf")?"font/ttf":p.endsWith(".webp")?"image/webp":"text/html";
  await route.fulfill({status:200,contentType:type,body:fs.readFileSync(f)});
}
(async()=>{
  const launch=()=>chromium.launch({executablePath:process.env.KEROV_CHROMIUM_PATH||undefined,headless:true,
    args:JSON.parse(process.env.KEROV_CHROMIUM_ARGS||'["--no-sandbox","--disable-dev-shm-usage"]')});
  const failures=[];const out=process.env.KEROV_ADVANCED_SCREENSHOT_DIR;
  const cases=(process.env.KEROV_ADVANCED_CASES||"1440x960:en:dark,390x844:fa:dark,390x844:en:light,320x500:fa:light").split(",");
  for(const entry of cases){
    const browser=await launch();
    try{
      const [size,lang,theme]=entry.split(":"),[width,height]=size.split("x").map(Number);
      const page=await browser.newPage({viewport:{width,height},isMobile:width<600,hasTouch:width<600,reducedMotion:"reduce"});
      page.on("pageerror",e=>failures.push([entry,"JavaScript",e.message]));
      await page.addInitScript(({lang,theme})=>{localStorage.setItem("kerov-language",lang);localStorage.setItem("kerov-display-theme",theme);},{lang,theme});
      await page.route("http://kerov.test/**",serve);
      await page.goto("http://kerov.test/");await page.waitForFunction(()=>!$("panel").hidden && state.snapshot.metrics.sample);
      await page.evaluate(()=>{state.live=false;clearTimeout(state.poll);clearTimeout(balanceTimer);});
      const scan=async(name,selector=null)=>{
        const error=await page.evaluate(()=>{
          const out=[];if(document.documentElement.scrollWidth>innerWidth+2)out.push("horizontal overflow "+document.documentElement.scrollWidth+"/"+innerWidth);
          for(const node of document.querySelectorAll(".adv-bench-race,.adv-exploded-scene,.adv-doctor-checks,.adv-balance-scene,.adv-router-topology,.adv-rank,.adv-active-test")){
            if(!node.getClientRects().length||node.closest("[hidden]"))continue;
            const r=node.getBoundingClientRect();
            if(r.left< -2||r.right>innerWidth+2)out.push("offscreen "+node.className);
          }
          return out;
        });
        if(error.length)failures.push([entry,name,...error]);
        if(out){fs.mkdirSync(out,{recursive:true});if(selector){await page.locator(selector).screenshot({path:path.join(out,name+"-"+entry.replaceAll(":","-")+".png")});await page.screenshot({path:path.join(out,name+"-viewport-"+entry.replaceAll(":","-")+".png")});}
          else await page.screenshot({path:path.join(out,name+"-"+entry.replaceAll(":","-")+".png"),fullPage:true});}
      };
      await page.evaluate(()=>navigate("bench"));await page.waitForFunction(()=>!!document.querySelector(".adv-race-empty"));
      const empty=await page.evaluate(()=>advancedRaceModel(null,[]).lanes.length);
      assert.equal(empty,0);assert.equal(await page.locator(".adv-waterline").count(),0);
      // Feed measured samples (fixture only) to the same render path used by a running job.
      await page.evaluate(({samples,names,engines,throughput})=>{
        const cases=engines.map(engine=>[engine,"tcp","reverse"]),rows=engines.map((engine,index)=>({index,status:index===0?"DOWNLOAD":"OK",data:{mbps:throughput[index],ul_mbps:42,rtt:38.7+index*8,loss:.12}}));
        state.job={id:"fixture",flow:"coordinator",finished:false,links:[],logs:[],prompt:null,promptCount:0,
          raceSamples:samples,board:{cases,rows,completed:3,index:0,seq:1}};
        recentBench();renderWorkflow(true);
      },{samples,names,engines,throughput});
      assert.equal(await page.locator(".adv-waterline").count(),4);
      assert.equal(await page.locator(".adv-lane-badge").count(),4);
      assert.equal(await page.locator(".adv-comparison .adv-stat").count(),4);
      const mdl=await page.evaluate(()=>advancedRaceModel(state.job,[]));
      assert.equal(mdl.lanes.length,4);assert(mdl.lanes.every(lane=>lane.points.length===27));
      assert.equal(mdl.recordCount,108);assert(mdl.live);
      await scan("benchmark",".adv-bench-race");
      await page.evaluate(()=>{state.job=null;});
      await page.evaluate(()=>navigate("tools"));
      await page.locator("#doctor-run").click();await page.waitForFunction(()=>!!document.querySelector(".adv-doctor-layout"));
      assert.equal(await page.locator(".adv-doctor-module").count(),4);
      if(width>=1200){const v=await page.evaluate(()=>({run:$("doctor-run").getBoundingClientRect().top,checks:document.querySelector(".adv-doctor-checks").getBoundingClientRect().bottom}));assert(v.run>=v.checks);}
      assert.equal(await page.locator(".adv-diag-row").count(),8);
      assert.equal(await page.locator(".adv-machine img").evaluate(e=>e.naturalWidth>0),true);
      await scan("doctor","#doctor-card");
      await page.evaluate(()=>navigate("balance"));await page.waitForFunction(()=>!!document.querySelector(".adv-router-topology"));
      assert.equal(await page.locator(".adv-backend").count(),3);
      assert.equal(await page.locator(".adv-routing-lines .adv-route-wire").count(),4);
      if(width>=1200){const v=await page.evaluate(()=>({main:document.querySelector(".adv-balance-main").getBoundingClientRect().right,actions:document.querySelector(".adv-balance-actions").getBoundingClientRect().left}));assert(v.actions>=v.main);}
      assert.equal(await page.locator(".adv-backend.selected").count(),1);
      assert.equal(await page.locator(".adv-router-body img").evaluate(e=>e.naturalWidth>0),true);
      await scan("balance",".adv-balance-scene");
      for(const name of ["speed","statistics","cores","settings"]){await page.evaluate(p=>navigate(p),name);await scan(name);}
      await page.evaluate(()=>{navigate("overview");showLogin();});assert.equal(await page.locator("#last-bench").evaluate(e=>e.children.length),0);
      assert.equal(await page.locator("#doctor-result").evaluate(e=>e.children.length),0);
      await page.close();
    }finally{await browser.close();}
  }
  console.log(JSON.stringify({cases,failures},null,2));if(failures.length)process.exitCode=1;
})().catch(error=>{console.error(error);process.exit(1)});
