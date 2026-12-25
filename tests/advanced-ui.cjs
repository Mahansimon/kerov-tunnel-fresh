/* Local realistic fixture acceptance for advanced UI only. Nothing is sent to a server. */
const {chromium}=require("playwright");
const fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict");
const web=path.join(__dirname,"..","web"),now=Math.floor(Date.now()/1000);
const names=["Backhaul-01","Rakhsh-01","Overal-01","C-Tunnel-01"];
const engines=["backhaul","rakhsh","overal","ctunnel"];
const throughput=[1084.7,823.9,658.1,412.7];
// Distinct, plausible measured-series fixtures only; production never generates points.
const fixtureSeries=throughput.map((last,index)=>Array.from({length:96},(_,n)=>{
  if(n===95)return last;
  const x=n/95,base=last*(.72+.28*x);
  const wave=Math.sin(x*22-index*.8)*.075+Math.sin(x*57+index)*.036;
  const jitter=(((n*37+index*17)%19)-9)*.004;
  return Math.round(base*(1+wave+jitter)*10)/10;
}));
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
    const configRead=route.request().method()==="POST"&&/^\/api\/tunnel\/[^/]+\/config$/.test(p)&&Object.keys(route.request().postDataJSON()||{}).length===0;
    assert(route.request().method()==="GET"||configRead,"Fixture must not mutate services: "+p);
    const result=p==="/api/session"?{username:"admin",role:"admin",viewer:false,version:"v6.5.0",session_max_age:28800,audit_recent_limit:200,audit_bytes_per_file:524288}:
      p==="/api/snapshot"?{metrics:{sample:now,cpu:12,ram:42,disk:92,memory:[2**30,4*2**30],storage:[20*2**30,50*2**30],uptime:1065600,rx:182.4,tx:96.2},tunnels:names.map((name,i)=>({name,engine:engines[i],transport:"tcp",status:i===3?"inactive":"active",throughput:[throughput[i],42],speedTest:true}))}:
      p==="/api/history"?{history}:p==="/api/doctor"?doctor:
      p==="/api/balance"||p==="/api/balance/status"?balance:
      p==="/api/watch-report"?{age:10,stale:false,checks:[],errors:[]}:
      p==="/api/cores"?Object.fromEntries(engines.map(e=>[e,true])):p==="/api/inventory"?{}:
      p==="/api/scopes"?{users:[],names:[],adminOtpEnabled:true}:p==="/api/audit"?{available:true,events:[]}:
      p==="/api/timeline"?{samples:[],daily:[],events:[],persistent:true}:p==="/api/notices"?{events:[]}:configRead?{text:"Fixture-only configuration",editable:false}:{};
    return route.fulfill({status:200,contentType:"application/json",body:JSON.stringify(result)});
  }
  const f=p==="/"?path.join(web,"index.html"):path.join(web,p.slice(1));
  if(!f.startsWith(web)||!fs.existsSync(f))return route.fulfill({status:404});
  const type=p.endsWith(".js")?"application/javascript":p.endsWith(".css")?"text/css":p.endsWith(".woff2")?"font/woff2":p.endsWith(".ttf")?"font/ttf":p.endsWith(".webp")?"image/webp":"text/html";
  await route.fulfill({status:200,contentType:type,headers:{"Content-Security-Policy":"default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; connect-src 'self'; img-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"},body:fs.readFileSync(f)});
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
      page.on("console",m=>{if(m.type()==="error"&&/Content Security Policy/i.test(m.text()))failures.push([entry,"CSP",m.text()]);});
      await page.addInitScript(({lang,theme})=>{localStorage.setItem("kerov-language",lang);localStorage.setItem("kerov-display-theme",theme);},{lang,theme});
      await page.route("http://kerov.test/**",serve);
      await page.goto("http://kerov.test/");await page.waitForFunction(()=>!$("panel").hidden && state.snapshot.metrics.sample);
      await page.evaluate(()=>{state.live=false;updateStatus();clearTimeout(state.poll);clearTimeout(balanceTimer);});
      // Capture the real SVG in Chrome; animation is CSS-only, and the fixture is local.
      await page.emulateMedia({reducedMotion:"no-preference"});
      await page.evaluate(()=>{state.live=true;state.status="live";state.snapshot.metrics.sample=Date.now()/1000;updateStatus();renderOverview();});
      const moving=page.locator("#traffic-flow .live-route-stream.rx").first();
      assert.equal(await page.locator("#traffic-flow .live-route-stream").count(),6);
      assert.equal(await page.locator("#traffic-flow .ent-floor-projection").count(),3,"Only measured active routes receive schematic reflections");
      assert.equal(await page.locator("#traffic-flow .live-topology-link:not(.active) .ent-floor-projection").count(),0);
      assert.equal(await page.locator("#traffic-flow .live-topology-link:not(.active) .live-route-stream").count(),0);
      const getPhase=()=>moving.evaluate(el=>({offset:getComputedStyle(el).strokeDashoffset,name:getComputedStyle(el).animationName,opacity:getComputedStyle(el).opacity,direction:getComputedStyle(el).animationDirection}));
      const a=await getPhase();assert.equal(a.name,"kerov-route-travel");assert.equal(a.direction,"reverse");assert.equal(a.opacity,"1");
      assert.equal(await page.locator("#traffic-flow .live-route-stream.tx").first().evaluate(el=>getComputedStyle(el).animationDirection),"normal");
      const motionOut=process.env.KEROV_MOTION_SCREENSHOT_DIR;
      if(motionOut){fs.mkdirSync(motionOut,{recursive:true});await page.locator("#traffic-flow .topo-stage").screenshot({path:path.join(motionOut,"flow-a-"+entry.replaceAll(":","-")+".png")});}
      await page.waitForTimeout(330);const b=await getPhase();assert.notEqual(a.offset,b.offset,"visible lights do not advance");
      if(motionOut)await page.locator("#traffic-flow .topo-stage").screenshot({path:path.join(motionOut,"flow-b-"+entry.replaceAll(":","-")+".png")});
      assert.deepEqual(await page.evaluate(()=>{
        const svg=document.querySelector("#traffic-flow .topo-links"),lamp=document.querySelector("#traffic-flow .topo-node .topo-dot");
        const original=enterpriseGlassGradient;let rebuilt=0;
        enterpriseGlassGradient=(...args)=>{rebuilt++;return original(...args);};
        try{renderTrafficFlow(state.snapshot.tunnels);}
        finally{enterpriseGlassGradient=original;}
        return {svg:svg===document.querySelector("#traffic-flow .topo-links"),lamp:lamp===document.querySelector("#traffic-flow .topo-node .topo-dot"),rebuilt};
      }),{svg:true,lamp:true,rebuilt:0},"Stable geometry and lamps must survive telemetry updates");
      // A server clock far from the browser's clock must not stop motion;
      // a genuinely expired sample must stop even while a request is stalled.
      await page.evaluate(()=>{const sample=Date.now()/1000-3600;state.snapshot.metrics.sample=sample;snapshotClock={sample,age:1,received:performance.now()};updateStatus();});
      assert.equal((await getPhase()).opacity,"1","Clock skew incorrectly stopped live motion");
      await page.evaluate(()=>{snapshotClock.age=19.95;updateStatus();});
      await page.waitForFunction(()=>state.status==="stale",{},{timeout:2000});
      assert.equal((await getPhase()).opacity,"0");
      await page.evaluate(()=>{snapshotClock=null;state.snapshot.metrics.sample=Date.now()/1000;state.status="live";updateStatus();});
      await page.evaluate(()=>{const row=state.snapshot.tunnels[0];row.throughput=[0,null];renderTrafficFlow(state.snapshot.tunnels);});
      assert.equal(await page.locator('#traffic-flow [data-route-name="Backhaul-01"] .live-route-stream').count(),0,"zero/missing counters animate");
      assert.equal(await page.locator('#traffic-flow [data-topo-node="Backhaul-01"] .topo-dot').evaluate(n=>getComputedStyle(n).animationName),"ent-live-lamp","Active idle service lamp must breathe without claiming traffic");
      assert.equal(await page.locator('#traffic-flow [data-route-name="Backhaul-01"] .ent-floor-projection[data-traffic=measured]').count(),0,"Unknown traffic must not claim measured projection");
      assert.equal(await page.locator('#traffic-flow [data-route-name="Backhaul-01"] .ent-floor-projection[data-traffic=status]').count(),1,"Idle active service retains schematic lighting");
      const idle=page.locator('#traffic-flow [data-route-name="Backhaul-01"] .ent-status-lighting');
      assert.equal(await idle.getAttribute("data-light-mode"),"service");
      const idleRay=idle.locator(".ent-optical-ray").first(),idleArrow=idle.locator(".ent-moving-chevron").first();
      const visualPhase=()=>idleRay.evaluate(n=>getComputedStyle(n).strokeDashoffset);
      const arrowPhase=()=>idleArrow.evaluate(n=>{const m=n.getCTM();return [m.e,m.f];});
      const v1=await visualPhase(),c1=await arrowPhase();
      await page.waitForTimeout(540);
      assert.notEqual(await visualPhase(),v1,"Idle route light must physically travel, not just pulse");
      assert.notDeepEqual(await arrowPhase(),c1,"Overview chevrons must move along the actual curve");
      assert.equal(await idle.locator(".ent-optical-sweep").first().evaluate(n=>getComputedStyle(n).opacity),"1");
      if(motionOut){
        await page.locator("#traffic-flow .topo-stage").screenshot({path:path.join(motionOut,"idle-overview-a-"+entry.replaceAll(":","-")+".png")});
        await page.waitForTimeout(650);
        await page.locator("#traffic-flow .topo-stage").screenshot({path:path.join(motionOut,"idle-overview-b-"+entry.replaceAll(":","-")+".png")});
      }
      await page.evaluate(()=>{state.snapshot.tunnels[0].throughput=[1084.7,42];renderTrafficFlow(state.snapshot.tunnels);state.status="stale";updateStatus();});
      assert.equal((await getPhase()).opacity,"0","stale visualization still moving");
      await page.evaluate(()=>{state.status="live";updateStatus();});
      await page.locator("#live-badge").click();
      assert.equal(await page.evaluate(()=>state.live),false,"Live control did not pause measurements");
      assert.equal(await page.locator("#live-badge").getAttribute("aria-pressed"),"true");
      assert.equal((await getPhase()).opacity,"0","paused visualization still moving");
      await page.evaluate(()=>{state.live=true;updateStatus();displayPrefs.motion=true;applyDisplay(false);});
      assert.equal((await getPhase()).opacity,"0","motion preference ignored");
      await page.evaluate(()=>{displayPrefs.motion=false;applyDisplay(false);});
      await page.emulateMedia({reducedMotion:"reduce"});assert.equal((await getPhase()).opacity,"0","OS reduced motion ignored");
      await page.emulateMedia({reducedMotion:"no-preference"});
      await page.evaluate(()=>{Object.defineProperty(document,"hidden",{configurable:true,value:true});document.dispatchEvent(new Event("visibilitychange"));});
      assert.equal((await getPhase()).opacity,"0","hidden tab still animating");
      await page.evaluate(()=>{state.live=false;delete document.hidden;updateStatus();clearTimeout(state.poll);clearTimeout(balanceTimer);});
      // A focused inspector must not keep stale start/stop controls after a new snapshot.
      const safety=await page.evaluate(()=>{
        const original=state.snapshot.tunnels[0];topology.overview.closed=false;selectTopology(original.name,"overview");
        const noHistory=enterpriseProbePlot(original).querySelectorAll(".ent-latency-line").length===0;
        enterpriseProbeHistory.set(original.name,[{sample:10,latency:31},{sample:20,latency:28}]);
        const actualHistory=enterpriseProbePlot(original).querySelectorAll(".ent-latency-line").length===1;
        const old=document.querySelector("#traffic-flow .topo-inspector-actions .button");
        old.focus();state.snapshot.tunnels=[{...original,status:"inactive"},...state.snapshot.tunnels.slice(1)];
        renderTrafficFlow(state.snapshot.tunnels);
        const replacement=document.querySelector("#traffic-flow .topo-inspector-actions .button");
        const disconnected=!old.isConnected,changed=old.getAttribute("aria-label")!==replacement.getAttribute("aria-label");
        old.click(); // Detached callback must reject locally, never POST a stale control.
        const rejected=$("toast").textContent===t("serviceChanged");
        state.snapshot.tunnels=[original,...state.snapshot.tunnels.slice(1)];renderTrafficFlow(state.snapshot.tunnels,true);
        const close=document.querySelector("#traffic-flow .topo-inspector-card header button");close.focus();close.click();
        return {disconnected,changed,rejected,noHistory,actualHistory,closed:!document.querySelector("#traffic-flow .topo-inspector")};
      });
      assert.deepEqual(safety,{disconnected:true,changed:true,rejected:true,noHistory:true,actualHistory:true,closed:true});

      await page.evaluate(()=>{state.live=true;state.status="live";state.snapshot.metrics.sample=Date.now()/1000;updateStatus();navigate("tunnels");});
      if(width>850){
        const expected=await page.evaluate(()=>measuredDirections(state.snapshot.tunnels.find(r=>r.name===topology.roster.selected)).length);
        assert.equal(await page.locator("#tunnel-map .live-route-stream").count(),expected,"Selected tunnel cutaway must animate only measured traffic for the chosen tunnel");
        assert.equal(expected,2,"Fixture has positive RX and TX for selected running tunnel");
      }
      // Cutaway effects must also move without a measured throughput sample.
      if(width>850){
        await page.evaluate(()=>{const row=state.snapshot.tunnels.find(r=>r.name===topology.roster.selected);row.throughput=[0,null];renderTunnels(true);});
        const cut=page.locator("#tunnel-map .ent-cutaway-sweep .ent-optical-ray").first();
        assert.equal(await page.locator("#tunnel-map .live-route-stream").count(),0);
        const first=await cut.evaluate(n=>getComputedStyle(n).strokeDashoffset);
        await page.waitForTimeout(460);assert.notEqual(await cut.evaluate(n=>getComputedStyle(n).strokeDashoffset),first);
        if(motionOut){await page.locator("#tunnel-map .topo-stage").screenshot({path:path.join(motionOut,"roster-a-"+entry.replaceAll(":","-")+".png")});await page.waitForTimeout(620);await page.locator("#tunnel-map .topo-stage").screenshot({path:path.join(motionOut,"roster-b-"+entry.replaceAll(":","-")+".png")});}
      }
      await page.evaluate(()=>{state.snapshot.tunnels[0].throughput=[1084.7,42];openTunnel("Backhaul-01");});
      await page.waitForFunction(()=>!!document.querySelector(".detail-route-links"));
      assert.equal(await page.locator(".detail-route-links .live-route-stream").count(),2);
      await page.evaluate(()=>{state.snapshot.tunnels[0].throughput=[null,0];refreshTunnelHeader();});
      const cut=page.locator(".detail-route-links .ent-cutaway-sweep .ent-optical-ray").first();
      assert.equal(await page.locator(".detail-route-links .live-route-stream").count(),0);
      const f=await cut.evaluate(n=>getComputedStyle(n).strokeDashoffset);
      await page.waitForTimeout(440);assert.notEqual(await cut.evaluate(n=>getComputedStyle(n).strokeDashoffset),f);
      if(motionOut){await page.locator(".ent-detail-stage").screenshot({path:path.join(motionOut,"detail-a-"+entry.replaceAll(":","-")+".png")});await page.waitForTimeout(620);await page.locator(".ent-detail-stage").screenshot({path:path.join(motionOut,"detail-b-"+entry.replaceAll(":","-")+".png")});}
      await page.evaluate(()=>{const row=state.snapshot.tunnels[0];row.status="inactive";refreshTunnelHeader();});
      assert.equal(await page.locator(".detail-route-links .ent-status-lighting").count(),0);
      assert.equal(await page.locator(".detail-route-links .live-route-stream").count(),0);
      assert.equal(await page.locator(".tunnel-expanded-head .topo-dot").evaluate(n=>n.classList.contains("stopped")),true);
      await page.evaluate(()=>{state.snapshot.tunnels[0].status="active";state.snapshot.tunnels[0].throughput=[1084.7,42];state.live=false;updateStatus();clearTimeout(state.poll);refreshTunnelHeader();navigate("overview");});
      await page.emulateMedia({reducedMotion:"reduce"});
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
        if(out){fs.mkdirSync(out,{recursive:true});if(selector){await page.evaluate(()=>{window.scrollTo(0,0);document.scrollingElement.scrollTop=0;});await page.waitForTimeout(100);await page.screenshot({path:path.join(out,name+"-viewport-"+entry.replaceAll(":","-")+".png")});await page.locator(selector).screenshot({path:path.join(out,name+"-"+entry.replaceAll(":","-")+".png")});}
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
      assert.equal(await page.locator(".adv-sample-beacon").count(),1);
      assert.equal(await page.locator(".adv-waterline").count(),4);
      assert.equal(await page.locator(".adv-lane-badge").count(),4);
      assert.equal(await page.locator(".adv-comparison .adv-stat").count(),4);
      const mdl=await page.evaluate(()=>advancedRaceModel(state.job,[]));
      assert.equal(mdl.lanes.length,4);assert(mdl.lanes.every(lane=>lane.points.length>=92&&lane.points.length<=96));
      assert.equal(mdl.recordCount,384);assert(mdl.live);
      const upload=await page.evaluate(()=>advancedRaceModel(state.job,[],"tx"));
      assert.equal(upload.lanes.length,4);assert(upload.lanes.every(lane=>lane.points.length===1&&lane.points[0].mbps===42),"Only actual upload summary measurements can appear without sample history");
      await page.locator(".enterprise-bench-direction button").nth(1).click();
      assert.equal(await page.locator(".adv-waterline").count(),0,"A summary without history cannot manufacture a trace");
      assert.equal(await page.locator(".adv-water-dot").count(),4);
      await page.locator(".enterprise-bench-direction button").nth(0).click();
      assert.equal(await page.locator(".adv-waterline").count(),4);
      await scan("benchmark",".adv-bench-race");
      await page.evaluate(()=>{state.job=null;});
      await page.evaluate(()=>navigate("tools"));
      await page.locator("#doctor-run").click();await page.waitForFunction(()=>!!document.querySelector(".adv-doctor-layout"));
      assert.equal(await page.locator(".adv-doctor-module").count(),4);
      if(width>=1200){
        const v=await page.evaluate(()=>({run:$("doctor-run").getBoundingClientRect().bottom,checks:document.querySelector(".adv-doctor-checks").getBoundingClientRect().top}));
        assert(v.run<=v.checks+2,"Run diagnostics must appear above the diagnostic checklist");
      }
      assert.equal(await page.locator(".adv-diag-row").count(),8);
      assert.equal(await page.locator(".enterprise-glass-stack.adv-machine .enterprise-glass-art").count(),4);
      assert(await page.locator(".adv-exploded-scene").evaluate(el=>el.getBoundingClientRect().height>120),"3D diagnostic scene must be rendered visibly");
      await scan("doctor","#doctor-card");
      await page.evaluate(()=>navigate("balance"));await page.waitForFunction(()=>!!document.querySelector(".adv-router-topology"));
      assert.equal(await page.locator(".adv-backend").count(),3);
      assert.equal(await page.locator(".adv-routing-lines .adv-route-wire").count(),balance.protocols.length+routes.length);
      assert.equal(await page.locator(".adv-routing-lines .live-route-stream").count(),3);
      assert.equal(await page.locator(".adv-backend.carrying").count(),2);
      assert.equal(await page.locator(".adv-backend.warning.carrying").count(),0);
      assert(await page.evaluate(()=>{const fabric=document.querySelector(".adv-routing-lines");const next={...balanceView,routes:balanceView.routes.map((r,i)=>i===0?{...r,total:r.total+1}:r)};renderBalanceStatus(next,true);return fabric===document.querySelector(".adv-routing-lines");}),"balance wire phase reset when only counters update");
      await page.evaluate(()=>{state.live=true;state.status="live";state.snapshot.metrics.sample=Date.now()/1000;updateStatus();});
      await page.emulateMedia({reducedMotion:"no-preference"});
      if(width>800)assert.equal(await page.locator(".adv-routing-lines .live-route-stream").first().evaluate(n=>getComputedStyle(n).animationName),"kerov-route-travel");
      else assert.equal(await page.locator(".adv-backend.carrying").first().evaluate(n=>getComputedStyle(n,"::after").animationName),"kerov-mobile-route");
      await page.evaluate(()=>{$("balance-status").dataset.fresh="false";});
      assert.equal(await page.locator(".adv-routing-lines .live-route-stream").first().evaluate(n=>getComputedStyle(n).opacity),"0");
      await page.evaluate(()=>{state.live=false;updateStatus();$("balance-status").dataset.fresh="true";});
      await page.emulateMedia({reducedMotion:"reduce"});
      if(width>=1200){
        const v=await page.evaluate(()=>{const r=s=>document.querySelector(s).getBoundingClientRect(),scene=r(".enterprise-routing-scene"),table=r(".adv-route-table"),actions=r(".adv-balance-actions"),panel=r("#balance");return {scene:[scene.top,scene.bottom,scene.width],table:[table.top,table.bottom,table.left,table.right],actions:[actions.top,actions.bottom,actions.left,actions.right],panelWidth:panel.width};});
        assert(v.scene[2]>=v.panelWidth*.75,"Balance topology should span most of the workspace");
        assert(v.table[0]>=v.scene[1]-2&&v.actions[0]>=v.scene[1]-2,"Route table and controls must sit below topology");
        assert(v.actions[2]>=v.table[3]-2||v.actions[3]<=v.table[2]+2,"Route table and controls must align side-by-side");
      }
      assert.equal(await page.locator(".adv-backend.selected").count(),1);
      assert.equal(await page.locator(".enterprise-routing-scene .enterprise-routing-plane").count(),3);
      assert(await page.locator(".adv-router-body.enterprise-routing-plane").evaluate(el=>el.getBoundingClientRect().height>40),"Glass load balancer module must render visibly");
      assert(await page.evaluate(()=>{const a={...balanceView,routes:balanceView.routes.map((r,i)=>({...r,uploaded:1000,downloaded:1000*i}))};sampleEnterpriseBalanceTraffic(a);state.enterpriseBalanceTraffic.time=Date.now()-2000;const b={...a,routes:a.routes.map((r,i)=>({...r,uploaded:r.uploaded+100000*(i+1),downloaded:r.downloaded+100000*(i+1)}))};sampleEnterpriseBalanceTraffic(b);renderBalanceStatus(b,true);return !!document.querySelector(".enterprise-backend-traffic svg")&&Object.values(state.enterpriseBalanceTraffic.series).every(points=>points.length===1&&points[0].mbps>0)}),"actual sampled backend counters should produce traffic chart");
      await page.evaluate(()=>{state.enterpriseBalanceTraffic=null;renderBalanceStatus(balanceView,true)});
      await scan("balance",".adv-balance-scene");
      for(const name of ["speed","statistics","cores","settings"]){
        await page.evaluate(p=>navigate(p),name);await scan(name);
        if(name==="cores")assert(await page.locator(".enterprise-core-stack").isVisible(),"Core selector 3D stack should be visible");
        if(name==="settings")assert.equal(await page.locator(".enterprise-security-plane").count(),3,"Security hero missing layers");
      }
      await page.evaluate(()=>{navigate("overview");showLogin();});assert.equal(await page.locator("#last-bench").evaluate(e=>e.children.length),0);
      assert.equal(await page.locator("#doctor-result").evaluate(e=>e.children.length),0);
      assert.equal(await page.evaluate(()=>enterpriseProbeHistory.size),0,"Probe history must clear on logout");
      assert.equal(await page.evaluate(()=>state.panelPolicy),null,"Admin policy summary must clear on logout");
      assert.equal(await page.locator("#tunnel-map").evaluate(e=>e.children.length),0);
      assert.equal(await page.locator("#roster-inspector").evaluate(e=>e.children.length),0);
      await page.close();
    }finally{await browser.close();}
  }
  console.log(JSON.stringify({cases,failures},null,2));if(failures.length)process.exitCode=1;
  else if(!process.env.KEROV_ADVANCED_CASES){
    // Full regression (including the release workflow) exercises expandable
    // Doctor evidence through the real read-only browser entry point.
    const result=require("node:child_process").spawnSync(process.execPath,[path.join(__dirname,"doctor-reasons.cjs")],{stdio:"inherit"});
    if(result.status!==0)process.exitCode=1;
  }
})().catch(error=>{console.error(error);process.exit(1)});
