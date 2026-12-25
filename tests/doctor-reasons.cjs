/* Doctor reason regression through the real web panel's Run Diagnostics and
 * expandable details, using a local read-only API fixture (no live server). */
const {chromium}=require("playwright");
const fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict");
const web=path.join(__dirname,"..","web");
const warningReport={
  platform:{os:"ubuntu",version:"20.04",architecture:"aarch64",supported:false},
  resources:{cpu_percent:91,memory_percent:88,memory_total_mib:1024,memory_available_mib:112,disk_percent:94,disk_total_gib:10,disk_free_gib:.6},
  dependencies:[{name:"ip",present:false,optional:false},{name:"jq",present:false,optional:true},{name:"python3",present:true,optional:false},{name:"wg",present:null,optional:false}],
  cores:[{name:"backhaul",present:true,optional:false},{name:"rakhsh",present:false,optional:false},{name:"tor",present:false,optional:true}],
  services:[{name:"kerov-bh-lab.service",status:"failed",reason:"Process killed due to memory pressure",result:"oom-kill",config:"missing"},
    {name:"kerov-dc-demo.service",status:"unknown",reason:"Service status unavailable",result:"unknown",config:"unverified"},
    {name:"kerov-web.service",status:"active",reason:"Running or active",result:"success",config:"not recorded"}],
  backups:{encrypted_count:0,legacy_count:2},
  warnings:["High CPU usage (91.0%).","High RAM usage (88.0%).","High root disk usage (94.0%).","2 required runtime component(s) not found.","One or more Kerov services have failed.","One or more service configurations need review.","Platform is not in the tested Ubuntu AMD64 matrix."]
};
const unknownReport={platform:{},resources:{},dependencies:[],cores:[],services:[],backups:{},warnings:[]};
async function run(){
 const cases=(process.env.KEROV_DOCTOR_CASES||"1280x900:en:dark,390x844:fa:dark,320x500:en:light").split(",");
 const failures=[];
 for(const testCase of cases){
  const [size,lang,theme]=testCase.split(":"),[width,height]=size.split("x").map(Number);
  const browser=await chromium.launch({executablePath:process.env.KEROV_CHROMIUM_PATH||undefined,headless:true,args:["--no-sandbox","--disable-dev-shm-usage"]});
  let report=warningReport,doctorRequests=0;
  try{
   const page=await browser.newPage({viewport:{width,height},isMobile:width<600,hasTouch:width<600,reducedMotion:"reduce"});
   page.on("pageerror",error=>failures.push([testCase,error.message]));
   page.on("console",m=>{if(m.type()==="error"&&/Content Security Policy/i.test(m.text()))failures.push([testCase,m.text()]);});
   await page.addInitScript(({lang,theme})=>{localStorage.setItem("kerov-language",lang);localStorage.setItem("kerov-display-theme",theme);},{lang,theme});
   await page.route("http://kerov.test/**",async route=>{
    const url=new URL(route.request().url()),p=url.pathname;
    if(p.startsWith("/api/")){
     assert.equal(route.request().method(),"GET","Doctor fixture must not mutate services: "+p);
     if(p==="/api/doctor")doctorRequests++;
     const result=p==="/api/session"?{username:"admin",role:"admin",viewer:false,version:"v6.6.2"}:
       p==="/api/snapshot"?{metrics:{sample:Math.floor(Date.now()/1000),cpu:12,ram:42,disk:92,memory:[2**30,4*2**30],storage:[20*2**30,50*2**30],uptime:1065600,rx:0,tx:0},tunnels:[]}:
       p==="/api/doctor"?report:p==="/api/history"?{history:[]}:p==="/api/watch-report"?{age:10,stale:false,checks:[],errors:[]}:p==="/api/cores"||p==="/api/inventory"?{}:
       p==="/api/timeline"?{samples:[],daily:[],events:[],persistent:true}:p==="/api/notices"?{events:[]}:p==="/api/scopes"?{users:[],names:[],adminOtpEnabled:true}:p==="/api/audit"?{available:true,events:[]}:{};
     return route.fulfill({status:200,contentType:"application/json",body:JSON.stringify(result)});
    }
    const f=p==="/"?path.join(web,"index.html"):path.join(web,p.slice(1));
    if(!f.startsWith(web)||!fs.existsSync(f))return route.fulfill({status:404});
    const type=p.endsWith(".js")?"application/javascript":p.endsWith(".css")?"text/css":p.endsWith(".woff2")?"font/woff2":p.endsWith(".ttf")?"font/ttf":p.endsWith(".webp")?"image/webp":"text/html";
    return route.fulfill({status:200,contentType:type,headers:{"Content-Security-Policy":"default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; connect-src 'self'; img-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"},body:fs.readFileSync(f)});
   });
   await page.goto("http://kerov.test/");
   await page.waitForFunction(()=>!$("panel").hidden && state.snapshot.metrics.sample);
   await page.evaluate(()=>{state.live=false;updateStatus();clearTimeout(state.poll);navigate("tools");});
   await page.locator("#doctor-run").click();await page.waitForFunction(()=>!!document.querySelector(".adv-doctor-layout"));
   const open=async key=>{
    const row=page.locator('[data-doctor-reason="'+key+'"]');
    await row.locator("summary").click();
    assert(await row.evaluate(node=>node.open),key+" detail failed to expand");
    assert(await row.locator(".enterprise-doctor-reasons").isVisible(),key+" reason hidden");
    const text=await row.locator(".enterprise-doctor-reasons").innerText();
    assert(!/\b(null|undefined)\b/.test(text),key+" prints missing values literally");
    await row.locator("summary").click();
    return text;
   };
   const langNum=n=>new Intl.NumberFormat(lang,{maximumFractionDigits:1}).format(n);
   assert.match(await open("cpu"),new RegExp(langNum(91)+".*"+langNum(85)));
   const memory=await open("ram");assert(memory.includes(langNum(88))&&memory.includes(langNum(85))&&memory.includes(langNum(112)),memory);
   const disk=await open("disk");assert(disk.includes(langNum(94))&&disk.includes(langNum(90))&&disk.includes(langNum(.6)),disk);
   const deps=await open("doctorDeps");assert(deps.includes("ip")&&deps.includes("jq")&&deps.includes("wg")&&deps.includes(lang==="fa"?"اختیاری":"Optional"),deps);
   const cores=await open("cores");assert(cores.includes("rakhsh")&&cores.includes("tor"),cores);
   const services=await open("doctorServices");assert(services.includes("kerov-bh-lab.service")&&services.includes("oom-kill")&&services.includes("kerov-dc-demo.service")&&services.includes(lang==="fa"?"فشار حافظه":"memory pressure"),services);
   const configs=await open("doctorConfig");assert(configs.includes("kerov-bh-lab.service")&&configs.includes("kerov-dc-demo.service")&&configs.includes(lang==="fa"?"تأیید":"verified"),configs);
   const backups=await open("advBackups");assert(backups.includes(langNum(2))&&backups.includes(lang==="fa"?"رمزگذاری":"encrypted"),backups);
   await page.locator('.adv-doctor-module[aria-controls="doctor-reason-host"]').focus();
   await page.keyboard.press("Enter");
   const host=page.locator("#doctor-reason-host");
   assert(await host.evaluate(node=>node.open),"keyboard did not open host reasons");
   assert((await host.innerText()).includes("aarch64"),"Host reason lacks real architecture");
   await page.locator('.adv-doctor-module[aria-controls="doctor-reason-cores"]').click();
   assert(await page.locator("#doctor-reason-cores").evaluate(node=>node.open),"module click did not open its reason");
   const warning=page.locator(".enterprise-doctor-warning-detail").filter({hasText:lang==="fa"?"سرویس":"services have failed"}).first();
   await warning.locator("summary").click();assert((await warning.locator(".enterprise-doctor-reasons").innerText()).includes("kerov-bh-lab.service"),"Warning detail lacks failing service");
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+2),"Expanded reasons cause horizontal page overflow");
   if(process.env.KEROV_DOCTOR_SHOTS){
    fs.mkdirSync(process.env.KEROV_DOCTOR_SHOTS,{recursive:true});
    await page.locator("#doctor-reason-doctorServices summary").click();
    await page.locator("#doctor-reason-doctorServices").scrollIntoViewIfNeeded();
    await page.screenshot({path:path.join(process.env.KEROV_DOCTOR_SHOTS,"failure-"+testCase.replaceAll(":","-")+".png")});
   }
   // Missing/unknown data is never replaced with a fictional success or a bare repeated count.
   report=unknownReport;
   await page.locator("#doctor-run").click();await page.waitForFunction(()=>document.querySelectorAll(".adv-diag-row.unknown").length===8);
   for(const key of ["cpu","ram","disk","doctorDeps","cores","doctorServices","doctorConfig","advBackups"]){
    const reason=await open(key);
    assert(reason.length>30&&reason.includes(lang==="fa"?(["cpu","ram","disk"].includes(key)?"معتبر":key==="advBackups"?"دسترس":"ارزیابی"):key==="advBackups"?"not available":["cpu","ram","disk"].includes(key)?"did not return":"could not be assessed"),key+": "+reason);
   }
   assert.equal(doctorRequests,2,"Run diagnostics must issue exactly two read-only requests");
   if(process.env.KEROV_DOCTOR_SHOTS){
    fs.mkdirSync(process.env.KEROV_DOCTOR_SHOTS,{recursive:true});
    await page.locator("#doctor-reason-doctorServices summary").click();
    await page.screenshot({path:path.join(process.env.KEROV_DOCTOR_SHOTS,testCase.replaceAll(":","-")+".png")});
   }
   await page.close();
  }finally{await browser.close();}
 }
 console.log(JSON.stringify({cases,failures},null,2));if(failures.length)process.exitCode=1;
}
run().catch(error=>{console.error(error);process.exit(1)});
