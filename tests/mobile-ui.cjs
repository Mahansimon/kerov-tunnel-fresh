/* Optional real-browser panel smoke test. All requests are intercepted; no live server.
 * Run with a local Playwright/Chromium installation:
 *   KEROV_CHROMIUM_PATH=/path/to/chromium node tests/mobile-ui.cjs
 * Or use Playwright's own installed browser. KEROV_CHROMIUM_ARGS may hold JSON args.
 */
const { chromium }=require("playwright");
const fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict");
const web=path.join(__dirname,"..","web");
const now=Math.floor(Date.now()/1000);
const names=["Iran-01", "the-longest-allowed-tunnel-name32","Backup-01","Unknown"];
const rows=[
 {name:names[0],engine:"backhaul",transport:"tcp",status:"active",throughput:[12.3,1.8],traffic:{today:[100,200],total:[null,null],thisMonth:null}},
 {name:names[1],engine:"rakhsh",transport:null,status:"failed",throughput:[null,null],traffic:{today:[null,null]}},
 {name:names[2],engine:"ctunnel",transport:"tcp",status:"inactive",throughput:[0,0],traffic:{today:[0,0]}},
 {name:names[3],engine:"overal",transport:"tls",status:null,throughput:null,traffic:null}
].map(row=>({...row,endpoint:"[2001:db8:0:1:2:3:4:5]:65535",direction:row.transport? "reverse":null,role:"iran",speedTest:true,device:null}));
const history=[{ts:null,foreign_ip:null,mode:null,winner:{engine:"rakhsh",transport:null,mbps:0,ul_mbps:null,rtt:null,p95:null,loss:null,rounds:null}},{ts:"2026-01-01",mode:"managed",measurement:{mbps:12,rtt:22}}];
const catalog={reverse:[{id:"dagger",title:"DaggerConnect",transports:[{id:"tcp",title:"TCP"}]}],direct:[{id:"dagger",title:"DaggerConnect",transports:[{id:"tcp",title:"TCP"}]}]};
const profile={active:true,probeActive:false,listenAddress:"::",listenPort:65535,protocols:["tcp","udp"],policy:{strategy:"weighted",rotationGB:1},appliedStrategy:"weighted",routes:[{name:names[1],engine:"rakhsh",transport:null,healthy:false,reason:null,udpReason:null,protocols:["tcp","udp"],speed:null,latency:null,success:null}],configured:[{name:names[1]}],catalog:[],catalogSkipped:[]};
async function serve(route){
  const u=new URL(route.request().url()), pathname=u.pathname, method=route.request().method();
  if(u.host!=="kerov.test")return route.abort();
  if(pathname.startsWith("/api/")){
    // This local fixture is the only simulated delete destination. It enforces
    // the same exact-name contract as the real server, without touching files.
    if(pathname.endsWith("/delete")){
      const name=decodeURIComponent(pathname.split("/")[3]);
      const correct=method==="POST"&&route.request().postDataJSON()?.confirm===name&&names.includes(name);
      return route.fulfill({status:correct?200:400,contentType:"application/json",body:JSON.stringify(correct?{ok:true}:{error:"Exact name required"})});
    }
    const result=pathname==="/api/session"?{username:"admin",role:"admin",viewer:false,version:"v6.5.0"}:
      pathname==="/api/snapshot"?{metrics:{sample:now,cpu:null,ram:38,memory:[null,4*2**30],disk:42,storage:[42*2**30,null],uptime:1065600,rx:null,tx:96.2,host:"test-server",bbr:null},tunnels:rows}:
      pathname.includes("timeline")?{samples:[],daily:[{sample:now,count:1,rx:null,tx:12,cpu:null,ram:20}],events:[],persistent:true}:
      pathname==="/api/notices"?{events:[{name:names[1],at:null,status:"failed",before:null}]}:
      pathname==="/api/history"?{history}:
      pathname==="/api/cores"?{backhaul:true,rakhsh:null,ctunnel:false}:pathname==="/api/inventory"?{backhaul:{version:null,sha256:"f".repeat(64),path:"/opt/kerov/cores/"+("long-path".repeat(6))}}:
      pathname==="/api/scopes"?{users:[{name:"operator",role:"operator",scope:"*",otpEnabled:null}],names:[],adminOtpEnabled:true}:pathname==="/api/audit"?{available:true,events:[{time:null,actor:null,action:"login",outcome:null,status:null}]}:
      pathname==="/api/doctor"?{platform:{architecture:"amd64",os:"Ubuntu",version:"24.04",supported:true},resources:{cpu_percent:null,memory_percent:48,disk_percent:23,memory_available_mib:null,disk_free_gib:42},dependencies:[{name:"python3",present:true,optional:false},{name:"jq",present:false,optional:true}],cores:[],services:[{name:"kerov-web.service",status:null,reason:null,result:null,memory_mib:null,cpu_seconds:4,restarts:null,config:null}],backups:{encrypted_count:2,legacy_count:null},warnings:["An unusually long diagnostic message with an unbroken path /etc/kerov/"+("test-".repeat(20))]}:
      pathname==="/api/watch-report"?{age:null,stale:true,checks:[{service:"kerov-very-long.service",problem:"missing",action:null}],errors:[]}:
      pathname==="/api/direct-multitunnel"?{modes:[{id:"ptorp",label:"Psiphon Tor Opera",installed:true}],locations:{psiphon:["US","FR"],tor:["US","FR"],opera:["DE"]},entries:[{engine:"opera",country:"DE",socks:1080,status:null}]}:
      pathname==="/api/tailscale"?{installed:true,state:"Running",addresses:["100.64.0.1"],peers:[{ip:"100.64.0.2",name:null,path:null}]}:
      pathname==="/api/balance"||pathname==="/api/balance/status"?profile:
      pathname==="/api/tunnel-form"?method==="GET"?{directions:catalog,serverIp:"192.0.2.1"}:{fields:[{id:"Tunnel port",label:"Tunnel port",type:"number",value:12345}],ports:{protocols:["tcp","udp"],limit:8,defaultProtocol:"tcp"}}:
      pathname.endsWith("/config")?{text:"some-config\n"+"long-token".repeat(20),editable:false}:pathname.endsWith("/edit")?{configuration:{name:names[0],engine:"backhaul",transport:"tcp",port:443},fields:[],transports:["tcp","udp"],link:"kerov://example"}:
      pathname.endsWith("/ports")?{ports:[{bind:443,target:null,proto:"tcp"}]}:pathname.endsWith("/logs")?{text:"warning: "+("X".repeat(250))}:pathname.endsWith("/link")?{link:"kerov://"+"A".repeat(250)}:
      pathname.endsWith("/ping")?{text:"No data",latency:null,loss:null}: {};
    return route.fulfill({status:200,contentType:"application/json",body:JSON.stringify(result)});
  }
  const f=pathname==="/"?path.join(web,"index.html"):path.join(web,pathname.slice(1));
  if(!f.startsWith(web)||!fs.existsSync(f))return route.fulfill({status:404});
  const contentType=pathname.endsWith(".js")?"application/javascript":pathname.endsWith(".css")?"text/css":pathname.endsWith(".woff2")?"font/woff2":pathname.endsWith(".ttf")?"font/ttf":pathname.endsWith(".webp")?"image/webp":pathname.endsWith(".png")?"image/png":"text/html";
  await route.fulfill({status:200,contentType,headers:{"Content-Security-Policy":"default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; connect-src 'self'; img-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"},body:fs.readFileSync(f)});
}
(async()=>{
  const launch=()=>chromium.launch({executablePath:process.env.KEROV_CHROMIUM_PATH||undefined,headless:true,args:JSON.parse(process.env.KEROV_CHROMIUM_ARGS||'["--no-sandbox","--disable-dev-shm-usage"]')});
  const findings=[],errors=[];
  const pages=(process.env.KEROV_TEST_PAGES||"overview,tunnels,statistics,speed,bench,balance,tools,cores,settings,create").split(",");
  for (const [width,lang,theme] of (process.env.KEROV_WIDTHS||"320,360,390,430,768,1024,1440").split(",").map(Number).flatMap(w=>(process.env.KEROV_LANGS||"en,fa").split(",").flatMap(l=>(process.env.KEROV_THEMES||"dark,light").split(",").map(t=>[w,l,t])))) {
    const browser=await launch();
    const p=await browser.newPage({viewport:{width,height:Number(process.env.KEROV_HEIGHT)||(width>500?1000:844)},isMobile:width<500,hasTouch:width<500});
    p.setDefaultTimeout(8000);
    p.on("pageerror",e=>errors.push([width,lang,theme,e.stack]));
    p.on("console",m=>{if(m.type()==="error"&&/Content Security Policy/i.test(m.text()))errors.push([width,lang,theme,"CSP",m.text()]);});
    await p.addInitScript(({lang,theme})=>{localStorage.setItem("kerov-language",lang);localStorage.setItem("kerov-display-theme",theme);},{lang,theme});
    await p.route("http://kerov.test/**",serve);
    await p.goto("http://kerov.test/");
    await p.waitForFunction(()=>!$("panel").hidden && state.snapshot.tunnels.length>0);
    await p.evaluate(()=>{state.live=false;clearTimeout(state.poll);clearTimeout(balanceTimer);});
    const scan=async screen=>{
      await p.waitForTimeout(80);
      const issues=await p.evaluate(width=>{
        const root=document.querySelector("dialog[open]")||document.body;
        const win=width, out=[];
        const visible=e=>e.getClientRects().length&&getComputedStyle(e).visibility!=="hidden";
        if(document.documentElement.scrollWidth>win+1)out.push("document-overflow:"+document.documentElement.scrollWidth);
        if(root.tagName==="DIALOG"&&root.scrollWidth>root.clientWidth+2)out.push("dialog-overflow:"+root.scrollWidth+"/"+root.clientWidth);
        for(const e of root.querySelectorAll("button,input,select,textarea,canvas,article,.card-heading,.workflow-prompt,.report-panel,.port-row,.wizard-footer,.tunnel-card,.table-scroll,.detail-tabs")) {
          if(!visible(e)||e.closest("[hidden]"))continue;
          if(e.tagName==="INPUT"&&e.type==="hidden")continue;
          const r=e.getBoundingClientRect();
          let scrollParent=e.parentElement;
          while(scrollParent&&scrollParent!==root&&!["auto","scroll"].includes(getComputedStyle(scrollParent).overflowX))scrollParent=scrollParent.parentElement;
          if(scrollParent&&scrollParent!==root)continue;
          if((r.left< -2||r.right>win+2)&&r.width>0)out.push("offscreen:"+[e.tagName,e.id,e.className?.baseVal||e.className,Math.round(r.left),Math.round(r.right)].join(":"));
          if(e.matches("button")&&e.clientWidth>0&&e.scrollWidth>e.clientWidth+3&&getComputedStyle(e).overflowX!=="auto"&&getComputedStyle(e).overflowX!=="scroll")out.push("button-content:"+[e.id,e.className?.baseVal||e.className,e.textContent.trim().slice(0,55),e.scrollWidth,e.clientWidth].join(":"));
        }
        const text=[...root.querySelectorAll("*")].filter(e=>visible(e)&&!e.closest("[hidden],pre,textarea,script,style")).flatMap(e=>[...e.childNodes].filter(n=>n.nodeType===3).map(n=>n.textContent+" | "+( /\b(?:null|undefined|NaN|Invalid Date)\b/i.test(n.textContent) ? e.outerHTML.slice(0,200) : ""))).join("\n");
        if(/\b(?:null|undefined|NaN|Invalid Date)\b/i.test(text))out.push("missing-value:"+text.split("\n").filter(l=>/\b(?:null|undefined|NaN|Invalid Date)\b/i.test(l)).slice(0,8).join("|"));
        return [...new Set(out)].slice(0,25);
      },width);
      if(issues.length){findings.push([width,lang,theme,screen,...issues]);console.error(JSON.stringify(findings.at(-1)));}
    };
    for(const screen of pages){
      await p.evaluate(screen=>navigate(screen),screen);
      await scan(screen);
      if(screen==="balance"){
        await p.waitForFunction(()=>!!document.querySelector("#balance .adv-route-table .table-scroll"));
        const routeTable=await p.evaluate(()=>{
          const table=document.querySelector("#balance .adv-route-table .table-scroll");
          const before=document.documentElement.scrollWidth;
          const needsScroll=table.scrollWidth>table.clientWidth+1;
          table.scrollLeft=document.documentElement.dir==="rtl"?-table.scrollWidth:table.scrollWidth;
          const scrolled=Math.abs(table.scrollLeft)>0;
          table.scrollLeft=0;
          return {needsScroll,scrolled,before,after:document.documentElement.scrollWidth};
        });
        if((routeTable.needsScroll&&!routeTable.scrolled)||routeTable.before!==routeTable.after)findings.push([width,lang,theme,"balance-table-scroll",routeTable]);
        for(const id of ["balance-running-actions","balance-rebind","balance-logs"]){
          const details=id==="balance-logs"?p.locator("#balance .balance-logs"):p.locator("#"+id);
          const summary=details.locator("summary");
          if(await summary.isVisible()){
            await summary.click();await scan("balance-open-"+id);await summary.click();
          }
        }
      }
      if(screen==="tunnels"&&process.env.KEROV_SCREENSHOT_DIR){
        await p.evaluate(()=>{state.rosterScreenshotSaved=state.snapshot.tunnels;state.snapshot.tunnels=["Backhaul-01","Rakhsh-01","Overal-01","C-Tunnel-01"].map((name,i)=>({name,engine:["backhaul","rakhsh","overal","ctunnel"][i],transport:"tcp",direction:"reverse",status:i===3?"inactive":"active",throughput:[[742.3,389.6],[1084.7,903.2],[657.8,511.9],[0,0]][i],endpoint:"198.51.100."+(i+10)+":"+(41001+i),peer:"10.8."+i+".2",port:41001+i,uptime:44800,device:"tun"+i}));topology.roster.selected="Rakhsh-01";const sample=state.snapshot.metrics.sample;state.tunnelSeries=new Map(state.snapshot.tunnels.map((r,j)=>[r.name,Array.from({length:25},(_,i)=>({sample:sample-(24-i)*5,rx:r.throughput[0]*(.8+.15*Math.sin(i*.8)),tx:r.throughput[1]*(.8+.15*Math.sin(i*.76))}))]));renderTunnels(true);window.scrollTo(0,0);});
        await p.waitForTimeout(300);await p.screenshot({path:path.join(process.env.KEROV_SCREENSHOT_DIR,"Kerov-Tunnels-"+width+"-"+lang+"-"+theme+".png"),fullPage:false});
        await p.evaluate(()=>{state.snapshot.tunnels=state.rosterScreenshotSaved;delete state.rosterScreenshotSaved;state.tunnelSeries.clear();renderTunnels(true);});
      }
      if(screen==="overview"){
        const shell=await p.evaluate(()=>{
          const box=e=>{const r=e.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom,r.width,r.height];};
          const nav=$("panel-nav"),header=document.querySelector(".shell-header"),dock=document.querySelector(".bottom-nav");
          const shown=e=>e&&e.getClientRects().length&&getComputedStyle(e).visibility!=="hidden";
          return {header:box(header),nav:box(nav),dock:box(dock),navVisible:!!shown(nav),dockVisible:!!shown(dock),viewport:innerHeight,
            top:[...nav.children].filter(shown).map(box), bottom:[...dock.querySelectorAll("button")].filter(shown).map(el=>[el.dataset.page||el.id,box(el)])};
        });
        if(width>850){
          // Approved desktop shell: all primary tabs share one horizontal header row.
          if(!shell.navVisible||shell.dockVisible||shell.nav[1]<shell.header[1]-1||shell.nav[3]>shell.header[3]+1||shell.top.length!==7||shell.top.some(b=>b[1]<shell.header[1]-1||b[3]>shell.header[3]+1)||Math.max(...shell.top.map(b=>b[1]))-Math.min(...shell.top.map(b=>b[1]))>10)findings.push([width,lang,theme,"enterprise-top-navigation",shell]);
          for(const [group,targets] of [["tests",["speed","bench"]],["utilities",["tools","balance","cores"]]]){
            const summary=p.locator(`#panel-nav [data-group="${group}"] summary`);
            await summary.focus();await p.keyboard.press("Enter");
            await p.waitForFunction(g=>document.querySelector(`#panel-nav [data-group="${g}"]`).open,group);
            for(const dest of targets)assert(await p.locator(`#panel-nav [data-page="${dest}"]`).isVisible(),`Desktop nested navigation inaccessible: ${dest}`);
            await scan("desktop-group-"+group);
            await p.locator(`#panel-nav [data-page="${targets[0]}"]`).focus();await p.keyboard.press("Enter");
            await p.waitForFunction(dest=>state.page===dest,targets[0]);
            await p.waitForFunction(g=>!document.querySelector(`#panel-nav [data-group="${g}"]`).open,group);
            assert(await p.locator(`#panel-nav [data-group="${group}"]`).evaluate(e=>e.classList.contains("current")));
            await p.locator('#panel-nav [data-page="overview"]').click();
          }
        }else{
          // Approved mobile fixed dock. Ensure all five actions are on screen without overlap.
          if(!shell.dockVisible||shell.navVisible||Math.abs(shell.dock[3]-shell.viewport)>3||shell.bottom.map(([id])=>id).join(",")!=="overview,tunnels,create,bottom-tests,bottom-more"||shell.bottom.some(([,b])=>b[4]<35||b[5]<40||b[0]<-1||b[2]>width+1)||shell.bottom.some(([,a],i)=>shell.bottom.slice(i+1).some(([,b])=>a[0]<b[2]-1&&b[0]<a[2]-1)))findings.push([width,lang,theme,"enterprise-bottom-navigation",shell]);
        }
        await p.locator("#desktop-utility-toggle").click();await p.waitForFunction(()=>$("desktop-utility-toggle").getAttribute("aria-expanded")==="true");await scan("account-utility");await p.keyboard.press("Escape");
        const node=p.locator("#traffic-flow [data-topo-node]").first();
        await node.click();await p.waitForFunction(()=>!!document.querySelector("#traffic-flow .topo-inspector-card"));
        await scan("topology-inspector");
        const geometry=await p.evaluate(async()=>{
          await Promise.all([...document.querySelectorAll("#traffic-flow img")].map(im=>im.decode().catch(()=>{})));
          const stage=document.querySelector("#tile-flow .topo-stage"),inspector=document.querySelector("#traffic-flow .topo-inspector");
          const r=e=>e.getBoundingClientRect(),s=r(stage),i=r(inspector),b=r($("tile-traffic")),k=r(document.querySelector(".enterprise-kpis")),f=r(document.querySelector("#traffic-flow .topo-layout"));
          return {stage:[s.left,s.top,s.right,s.bottom,s.width,s.height],inspector:[i.left,i.top,i.right,i.bottom,i.width,i.height],band:[b.top,b.bottom],kpis:[k.top,k.bottom],fabric:[f.left,f.top,f.right,f.bottom],height:innerHeight,
            columns:stage.querySelectorAll(".ent-fabric-column").length,
            heading:[...document.querySelectorAll("#overview .enterprise-fabric-title>div:first-child,#overview .ent-overview-controls")].filter(e=>e.getClientRects().length).map(e=>{const b=r(e);return [b.left,b.top,b.right,b.bottom];}),
            assets:[...document.querySelectorAll("#traffic-flow img")].map(im=>[im.getAttribute("src"),im.naturalWidth])};
        });
        if(width>=1400){
          const overlaps=await p.evaluate(()=>Array.from(document.querySelectorAll("#gauges>.metric")).filter(metric=>{const ring=metric.querySelector(".metric-ring"),label=metric.querySelector(".metric-info>small");return ring&&label&&label.getBoundingClientRect().top<ring.getBoundingClientRect().bottom-1;}).map(metric=>metric.className));
          if(overlaps.length)findings.push([width,lang,theme,"capacity-label-overlap",overlaps]);
        }
        if(geometry.assets.some(([,n])=>!n))findings.push([width,lang,theme,"topology-assets",geometry.assets]);
        // New approved glass fabric: KPI band first; inspector beside rather than over
        // the topology on desktop; inspector below it on mobile. Never overlap cards.
        const {stage:st,inspector:ins,band,kpis,fabric,columns}=geometry;
        if(columns!==3||kpis[1]>st[1]+2||st[5]<(width>850?200:150)||ins[4]<100||ins[5]<40||st[0]<fabric[0]-2||st[2]>fabric[2]+2||ins[0]<fabric[0]-2||ins[2]>fabric[2]+2||band[0]<Math.max(st[3],ins[3])-2)findings.push([width,lang,theme,"enterprise-overview-order",geometry]);
        if(width>850){
          const headingOverlap=geometry.heading.some(h=>ins[0]<h[2]-2&&h[0]<ins[2]-2&&ins[1]<h[3]-2&&h[1]<ins[3]-2);
          // Wide approved layout aligns the inspector with the title. It may start
          // above the fabric stage but must sit outside actual title/controls and KPIs.
          if(!(ins[0]>=st[2]-2||ins[2]<=st[0]+2)||Math.abs(st[1]-ins[1])>(width>=1200?76:35)||ins[1]<kpis[1]-2||headingOverlap)findings.push([width,lang,theme,"desktop-fabric-inspector",geometry]);
        }else if(ins[1]<st[3]-2)findings.push([width,lang,theme,"mobile-fabric-inspector",geometry]);
        await p.locator("#traffic-flow .topo-inspector-card header button").click();
        if(await p.locator("#topology-query").isVisible()){await p.locator("#topology-query").fill("Iran");await p.locator("#topology-command button").click();}else{await p.locator("#desktop-utility-toggle").click();await p.locator(".shell-header [data-act=search]").click();}await p.waitForFunction(()=>$("jump-dialog").open);await scan("topology-search");await p.locator("#jump-dialog .close").click();await p.waitForFunction(()=>!$("jump-dialog").open);await p.evaluate(()=>window.scrollTo(0,0));
      }
      if(screen==="overview"&&process.env.KEROV_SCREENSHOT_DIR){
        // Illustrative fixture values ONLY. The production view never synthesizes history.
        await p.evaluate(()=>{
          const m=state.snapshot.metrics;m.cpu=24;m.ram=41;m.disk=42;m.rx=1280;m.tx=612;m.uptime=12*86400+4*3600;
          const timestamp=m.sample;
          state.samples=Array.from({length:61},(_,i)=>({sample:timestamp-(60-i)*5,rx:700+i*8+225*Math.sin(i*.22),tx:320+i*4+140*Math.sin(i*.22-.6),cpu:19+9*Math.sin(i*.4),ram:34+5*Math.sin(i*.45),disk:38+4*Math.sin(i*.55)}));state.samples[60].rx=m.rx;state.samples[60].tx=m.tx;
          const engines=["backhaul","rakhsh","overal","ctunnel"];
          state.snapshot.tunnels=engines.map((engine,i)=>({name:["Frankfurt","Tokyo","New York","Singapore"][i],engine,transport:"tcp",status:"active",throughput:[[328,142],[418,201],[276,118],[246,151]][i],role:"iran",direction:"reverse",endpoint:"198.51.100."+(i+10)+":51820",peer:"10.8."+i+".2",device:"tun"+i,uptime:44800}));
          state.tunnelPings=new Map(state.snapshot.tunnels.map((row,i)=>[row.name,{latency:21+i*19,loss:0}]));
          state.tunnelSeries=new Map(state.snapshot.tunnels.map((row,j)=>[row.name,state.samples.map((point,i)=>({sample:point.sample,rx:j===3?0:Math.max(0,point.rx/(j+1)/2+Math.sin(i*.8)*8),tx:point.tx/(j+1)/2}))]));
          topology.overview.closed=mobileTopology();topology.overview.selected=mobileTopology()?null:"Tokyo";renderOverview();
        });
        await p.evaluate(()=>window.scrollTo(0,0));await p.waitForTimeout(300);await p.screenshot({path:path.join(process.env.KEROV_SCREENSHOT_DIR,"Kerov-"+width+"-"+lang+"-"+theme+".png"),fullPage:false});
        if(width>850)await p.screenshot({path:path.join(process.env.KEROV_SCREENSHOT_DIR,"Kerov-"+width+"-"+lang+"-"+theme+"-full.png"),fullPage:true});
        if(width<500)await p.screenshot({path:path.join(process.env.KEROV_SCREENSHOT_DIR,"Kerov-"+width+"-"+lang+"-"+theme+"-full.png"),fullPage:true});
        await p.evaluate(()=>{state.snapshot.tunnels=[];});await p.reload();await p.waitForFunction(()=>!$("panel").hidden && state.snapshot.tunnels.length>0);await p.evaluate(()=>{state.live=false;clearTimeout(state.poll);clearTimeout(balanceTimer);});
      }
      if(screen==="overview"&&width<=850){
        if(await p.locator(".mobile-nav-toggle").isVisible()){await p.locator(".mobile-nav-toggle").click();await scan("open-navigation");await p.keyboard.press("Escape");}
        // Both bottom group buttons must work by keyboard and touch, and expose all pages.
        for(const [id,destinations] of [["bottom-tests",["speed","bench"]],["bottom-more",["statistics","tools","balance","cores","settings"]]]){
          for(const dest of destinations){
            // Tap the real dock and destination rather than only testing focus:
            // a backdrop-filter on the header formerly placed the entire menu
            // outside the viewport while Playwright still reported it "visible".
            const activate=loc=>width<500?loc.tap():loc.click();
            await activate(p.locator("#"+id));
            await p.waitForFunction(id=>$(id).getAttribute("aria-expanded")==="true",id);
            const menuGeometry=await p.evaluate(()=>{
              const menu=$("panel-nav").getBoundingClientRect(),dock=document.querySelector(".bottom-nav").getBoundingClientRect();
              return [menu.top,menu.bottom,dock.top,innerHeight];
            });
            assert(menuGeometry[0]>=0&&menuGeometry[1]<=menuGeometry[2]+1,"Mobile menu is outside the visible viewport: "+JSON.stringify(menuGeometry));
            for(const option of destinations)assert(await p.locator(`#panel-nav [data-page="${option}"]`).isVisible(),`Mobile nested navigation inaccessible: ${option}`);
            const inactive=id==="bottom-tests"?["statistics","tools","balance","cores","settings"]:["speed","bench"];
            for(const option of inactive)assert(!(await p.locator(`#panel-nav [data-page="${option}"]`).isVisible()),`Unrelated mobile destination visible: ${option}`);
            await scan("bottom-menu-"+id);
            await activate(p.locator(`#panel-nav [data-page="${dest}"]`));await p.waitForFunction(dest=>state.page===dest,dest);
            await p.waitForFunction(id=>$(id).getAttribute("aria-expanded")==="false",id);
            assert.equal(await p.locator("#"+id).getAttribute("aria-current"),"page");await scan("bottom-"+dest);
          }
          await p.locator("#"+id).click();await p.keyboard.press("Escape");assert.equal(await p.locator("#"+id).getAttribute("aria-expanded"),"false");
          assert(await p.locator("#"+id).evaluate(e=>e===document.activeElement),"Closing a mobile menu should restore keyboard focus");
        }
        await p.locator('.bottom-nav [data-page="overview"]').click();
      }
      if(screen==="tunnels"){
        const rosterGeometry=await p.evaluate(()=>{
          const box=e=>e.getBoundingClientRect();
          const kpis=[...document.querySelectorAll("#tunnel-stats .metric-info")].map(e=>{const b=box(e),card=box(e.closest(".metric"));return {label:e.textContent.trim(),scroll:e.scrollWidth,client:e.clientWidth,bounds:[b.left,b.right,card.left,card.right]};});
          const actions=[...document.querySelectorAll("#roster-inspector .topo-inspector-actions .button")].filter(e=>e.getClientRects().length).map(e=>({label:e.textContent||e.getAttribute("aria-label"),width:box(e).width,height:box(e).height}));
          const rows=[...document.querySelectorAll("#tunnels-table .tunnel-card")].filter(e=>e.getClientRects().length).map(e=>({label:e.dataset.tunnelCard,height:box(e).height}));
          return {kpis,actions,rows};
        });
        if(rosterGeometry.kpis.some(k=>k.scroll>k.client+3||k.bounds[0]<k.bounds[2]-1||k.bounds[1]>k.bounds[3]+1))findings.push([width,lang,theme,"roster-kpi-clipping",rosterGeometry]);
        if(rosterGeometry.actions.some(b=>b.height>85||b.width<35))findings.push([width,lang,theme,"roster-action-clipping",rosterGeometry]);
        if(width<=850&&rosterGeometry.rows.some(b=>b.height>115))findings.push([width,lang,theme,"mobile-roster-density",rosterGeometry]);
        if(width>850){const imgs=await p.evaluate(async()=>{const imgs=[...document.querySelectorAll("#tunnel-map img")];await Promise.all(imgs.map(im=>im.decode().catch(()=>{})));return imgs.map(im=>[im.getAttribute("src"),im.naturalWidth]);});if(imgs.some(([,n])=>!n))findings.push([width,lang,theme,"roster-assets",imgs]);}
        const row=width>850?p.locator('[data-roster-row="the-longest-allowed-tunnel-name32"]'):p.locator('[data-tunnel-card="the-longest-allowed-tunnel-name32"]');
        if(width>850){
          await row.locator(".roster-name").click();
          await p.waitForFunction(()=>state.page==="tunnels"&&topology.roster.selected==="the-longest-allowed-tunnel-name32");
          await scan("roster-selected");await row.locator(".roster-ellipsis").click();
        }else {
          await row.locator(".tunnel-main").click();
          await p.waitForFunction(()=>state.page==="tunnels"&&topology.roster.selected==="the-longest-allowed-tunnel-name32");
          await scan("mobile-roster-selected");
          let deleteRequests=0;
          p.on("request",request=>{if(request.method()==="POST"&&new URL(request.url()).pathname.endsWith("/delete"))deleteRequests++;});
          const remove=row.locator(".roster-delete-shortcut");
          await remove.waitFor({state:"visible"});
          await (width<500?remove.tap():remove.click());
          await p.waitForFunction(()=>state.page==="tunnelDetail"&&state.tunnel.tab==="health"&&state.tunnel.confirm);
          assert.equal(await p.locator("#tunnel-delete-submit").isDisabled(),true,"Deletion must begin with a blank typed confirmation");
          const input=p.locator("#tunnel-delete-confirm");
          await input.fill("wrong");assert.equal(await p.locator("#tunnel-delete-submit").isDisabled(),true);
          await input.fill("the-longest-allowed-tunnel-name32");assert.equal(await p.locator("#tunnel-delete-submit").isEnabled(),true);
          await p.locator("#tunnel-delete-form button[type=button]").click();
          assert.equal(deleteRequests,0,"Opening and cancelling deletion must not contact the delete endpoint");
          await p.locator("#tunnel-mobile-delete").click();
          await p.locator("#tunnel-delete-confirm").waitFor({state:"visible"});
          assert.equal(await p.locator("#tunnel-delete-submit").isDisabled(),true,"Reopening deletion must clear confirmation");
          await scan("mobile-delete-confirm");
          await p.locator("#tunnel-delete-form button[type=button]").click();
          assert.equal(deleteRequests,0);
          await p.locator(".bottom-nav [data-page=tunnels]").click();
          await p.waitForFunction(()=>state.page==="tunnels");
          await row.locator(".roster-more").click();
        }
        await p.waitForFunction(()=>state.page==="tunnelDetail");
        await scan("tunnel-health");
        if(width<=850){
          await p.waitForTimeout(200);
          const geo=await p.evaluate(()=>{const r=document.querySelector(".tunnel-expanded-tools").getBoundingClientRect(),dock=document.querySelector(".bottom-nav").getBoundingClientRect();return [r.bottom,dock.top,r.height,dock.bottom,innerHeight,dock.height];});
          if(Math.abs(geo[0]-geo[1])>3||geo[2]<40||Math.abs(geo[3]-geo[4])>3||geo[5]<40)findings.push([width,lang,theme,"detail-footer-geometry",geo]);
          const menu=p.locator("#tunnelDetail .detail-chart-menu").first();
          await menu.locator(".detail-chart-trigger").click();
          await menu.locator(".plot-controls button").last().click();
          const zoom=await p.evaluate(()=>$("tunnel-chart").chart4.zoom);
          if(zoom!==2)findings.push([width,lang,theme,"detail-zoom",zoom]);
          await menu.locator(".plot-controls button").nth(1).click();
          await menu.locator(".detail-chart-trigger").click();
          await scan("detail-chart-options");

        }
        if(process.env.KEROV_SCREENSHOT_DIR){
          await p.evaluate(()=>{const row=state.snapshot.tunnels.find(r=>r.name===state.tunnel.name);state.previewSaved={...row};state.previewName=row.name;row.name="Prod-DC-Tunnel";state.tunnel.name=row.name;Object.assign(row,{name:row.name,engine:"rakhsh",transport:"tcp",status:"active",throughput:[428.6,97.4],peer:"10.8.0.2",endpoint:"203.0.113.10:51820",device:"tun0",uptime:44800,direction:"reverse"});const sample=state.snapshot.metrics.sample;state.tunnelSeries.set(row.name,Array.from({length:25},(_,i)=>({sample:sample-(24-i)*5,rx:260+80*Math.sin(i*.7)+i*4,tx:60+16*Math.sin(i*.8)+i})));state.tunnelPings.set(row.name,{latency:12,loss:0});state.tunnel.tab="config";state.tunnel.views.config={editable:false,text:"Fixture configuration (illustrative)"};renderTunnelModal();window.scrollTo(0,0);});
          await p.waitForTimeout(300);
          await p.evaluate(()=>{window.scrollTo(0,0);document.querySelector("#main").scrollTop=0;});
          await p.screenshot({path:path.join(process.env.KEROV_SCREENSHOT_DIR,"Kerov-Detail-"+width+"-"+lang+"-"+theme+".png"),fullPage:width>500});
          if(width<500)await p.screenshot({path:path.join(process.env.KEROV_SCREENSHOT_DIR,"Kerov-Detail-"+width+"-"+lang+"-"+theme+"-full.png"),fullPage:true});
          await p.evaluate(()=>{Object.assign(state.snapshot.tunnels.find(r=>r.name===state.tunnel.name),state.previewSaved);state.tunnel.name=state.previewName;delete state.previewName;delete state.previewSaved;state.tunnelSeries.clear();state.tunnel.tab="health";delete state.tunnel.views.config;renderTunnelModal();});
        }
        for(const tab of ["logs","config","edit","ports","link"]){
          await p.evaluate(tab=>switchTunnelTab(tab),tab);await scan("tunnel-"+tab);
        }
        if(width<=850){
          await p.waitForFunction(()=>state.tunnel&&!state.tunnel.busy);
          await p.locator("#tunnel-mobile-delete").click();
          const name="the-longest-allowed-tunnel-name32";
          await p.locator("#tunnel-delete-confirm").fill(name);
          const outgoing=p.waitForRequest(r=>r.method()==="POST"&&new URL(r.url()).pathname.endsWith("/delete"));
          await p.locator("#tunnel-delete-submit").click();
          const sent=await outgoing;
          assert.equal(new URL(sent.url()).pathname,"/api/tunnel/"+name+"/delete");
          assert.deepEqual(sent.postDataJSON(),{confirm:name});
          await p.waitForFunction(()=>state.page==="tunnels");
        }
      }
      if(screen==="tools"){await p.evaluate(()=>runDoctor());await scan("doctor");await p.evaluate(()=>openDirect());await scan("direct");await p.evaluate(()=>openTailscale());await scan("tailscale");}
      if(screen==="create"){
        await p.waitForFunction(()=>!!state.catalog);
        const creationNav=p.locator(width>850?'#panel-nav [data-page="create"]':'.bottom-nav [data-page="create"]');
        assert.equal(await creationNav.getAttribute("aria-current"),"page");
        assert(await creationNav.isVisible(),"Create navigation must remain available while the wizard is open");
        for(const step of [1,2,3]){await p.evaluate(async step=>{state.create.step=step;renderCreation();if(step>=2)await loadSettings(true);},step);await scan("create-"+step);if(step===2&&process.env.KEROV_SCREENSHOT_DIR)await p.screenshot({path:path.join(process.env.KEROV_SCREENSHOT_DIR,"Kerov-Wizard-"+width+"-"+lang+"-"+theme+".png")});}
        await p.evaluate(()=>navigate("overview"));
      }
    }
    await p.evaluate(()=>{navigate("overview");showLogin();});await scan("login");
    await browser.close();
  }
  console.log(JSON.stringify({findings,errors},null,2));
  if(findings.length||errors.length)process.exitCode=1;
})().catch(err=>{console.error(err);process.exit(1)});
