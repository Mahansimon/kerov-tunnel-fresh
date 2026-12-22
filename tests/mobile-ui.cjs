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
    const result=pathname==="/api/session"?{username:"admin",role:"admin",viewer:false,version:"v6.3.0"}:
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
  const contentType=pathname.endsWith(".js")?"application/javascript":pathname.endsWith(".css")?"text/css":pathname.endsWith(".woff2")?"font/woff2":pathname.endsWith(".ttf")?"font/ttf":pathname.endsWith(".png")?"image/png":"text/html";
  await route.fulfill({status:200,contentType,body:fs.readFileSync(f)});
}
(async()=>{
  const launch=()=>chromium.launch({executablePath:process.env.KEROV_CHROMIUM_PATH||undefined,headless:true,args:JSON.parse(process.env.KEROV_CHROMIUM_ARGS||'["--no-sandbox","--disable-dev-shm-usage"]')});
  const findings=[],errors=[];
  const pages=["overview","tunnels","statistics","speed","bench","balance","tools","cores","settings","create"];
  for (const [width,lang,theme] of (process.env.KEROV_WIDTHS||"320,360,390,430,1440").split(",").map(Number).flatMap(w=>(process.env.KEROV_LANGS||"en,fa").split(",").flatMap(l=>(process.env.KEROV_THEMES||"dark,light").split(",").map(t=>[w,l,t])))) {
    const browser=await launch();
    const p=await browser.newPage({viewport:{width,height:width>500?1000:844},isMobile:width<500,hasTouch:width<500});
    p.on("pageerror",e=>errors.push([width,lang,theme,e.stack]));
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
      if(screen==="overview"&&process.env.KEROV_SCREENSHOT_DIR){
        // Illustrative fixture values ONLY. The production view never synthesizes history.
        await p.evaluate(()=>{
          const m=state.snapshot.metrics;m.cpu=24;m.ram=38;m.disk=42;m.rx=182.4;m.tx=96.2;m.uptime=12*86400+4*3600;
          const timestamp=m.sample;
          state.samples=Array.from({length:25},(_,i)=>({sample:timestamp-(24-i)*5,rx:75+4*i+22*Math.sin(i*.75),tx:28+2*i+9*Math.sin(i*.6),cpu:19+9*Math.sin(i*.4),ram:34+5*Math.sin(i*.45),disk:38+4*Math.sin(i*.55)}));
          const engines=["backhaul","rakhsh","overal","ctunnel"];
          state.snapshot.tunnels=engines.map((engine,i)=>({name:["Backhaul","Rakhsh","Overal","C-Tunnel"][i],engine,transport:"tcp",status:i===3?"failed":"active",throughput:[118.6-i*35,63.9-i*18],role:"iran"}));
          state.snapshot.tunnels[3].throughput=[0,0];
          state.tunnelSeries=new Map(state.snapshot.tunnels.map((row,j)=>[row.name,state.samples.map((point,i)=>({sample:point.sample,rx:j===3?0:Math.max(0,point.rx/(j+1)/2+Math.sin(i*.8)*8),tx:point.tx/(j+1)/2}))]));
          renderOverview();
        });
        await p.screenshot({path:path.join(process.env.KEROV_SCREENSHOT_DIR,"Kerov-"+width+"-"+lang+"-"+theme+".png"),fullPage:width>500});
        if(width<500)await p.screenshot({path:path.join(process.env.KEROV_SCREENSHOT_DIR,"Kerov-"+width+"-"+lang+"-"+theme+"-full.png"),fullPage:true});
        await p.evaluate(()=>{state.snapshot.tunnels=[];});await p.reload();await p.waitForFunction(()=>!$("panel").hidden && state.snapshot.tunnels.length>0);
      }
      if(screen==="overview"&&width<=850){await p.locator(".mobile-nav-toggle").click();await scan("open-navigation");await p.locator(".mobile-nav-toggle").click();await p.locator("#bottom-more").focus();await p.keyboard.press("Enter");await scan("bottom-more");await p.keyboard.press("Enter");}
      if(screen==="tunnels"){
        await p.evaluate(()=>openTunnel("the-longest-allowed-tunnel-name32"));
        await scan("tunnel-health");
        for(const tab of ["logs","config","edit","ports","link"]){
          await p.evaluate(tab=>switchTunnelTab(tab),tab);await scan("tunnel-"+tab);
        }
      }
      if(screen==="tools"){await p.evaluate(()=>runDoctor());await scan("doctor");await p.evaluate(()=>openDirect());await scan("direct");await p.evaluate(()=>openTailscale());await scan("tailscale");}
      if(screen==="create"){
        await p.waitForFunction(()=>!!state.catalog);
        for(const step of [1,2,3]){await p.evaluate(async step=>{state.create.step=step;renderCreation();if(step>=2)await loadSettings(true);},step);await scan("create-"+step);}
        await p.evaluate(()=>navigate("overview"));
      }
    }
    await p.evaluate(()=>{navigate("overview");showLogin();});await scan("login");
    await browser.close();
  }
  console.log(JSON.stringify({findings,errors},null,2));
  if(findings.length||errors.length)process.exitCode=1;
})().catch(err=>{console.error(err);process.exit(1)});
