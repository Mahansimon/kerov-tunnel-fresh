/* Local browser regression for the dense Backhaul TUN/IPX creation wizard.
 * No server is contacted. Schema mirrors the inspect-only Backhaul wizard,
 * with documentation addresses and illustrative CIDRs.
 * KEROV_CHROMIUM_PATH=/path/to/chromium node tests/wizard-layout.cjs
 * KEROV_WIZARD_CASES=390x844:fa:dark,390x360:fa:dark to select cases.
 */
const {chromium,devices}=require("playwright");
const fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict");
const web=path.join(__dirname,"..","web");
const field=(id,type,value,options=[],required=false)=>({id,label:id,type,value,options:options.map(id=>({id,title:id})),required,secret:false});
const catalog={reverse:[
  {id:"dagger",title:"DaggerConnect",transports:[{id:"tcp",description:"TCP"}]},
  {id:"backhaul",title:"Backhaul Premium",transports:["tcp","tcpmux","xtcpmux","ws","wss","wsmux","wssmux","xwsmux","anytls","tun"].map(id=>({id,description:id==="tun"?"TUN Tunnel (TCP or IPX)":id}))}
],direct:[{id:"dagger",title:"DaggerConnect",transports:[{id:"tcp",description:"TCP"}]}]};
function schema(values={}){
  const ipx=values["TUN Encapsulation"]==="ipx",icmp=values["IPX Profile"]==="icmp";
  return {fields:[
    field("TUN Encapsulation","select","tcp",["tcp","ipx"]),
    field("Iran TUN Local CIDR","text","10.10.77.1/24"),field("Foreign TUN Remote CIDR","text","10.10.77.2/24"),
    field("TUN Health Port","number",1234),field("TUN MTU","number",ipx?1320:1500),
    field("TUN Port Forwarder","select","backhaul",["backhaul","iptables"]),
    ...(ipx?[field("IPX Profile","select","tcp",["tcp","udp","icmp","gre","ipip","bip"]),
    field("Foreign Server Public IP","text",null,[],true),
    ...(icmp?[field("ICMP Type","number",0),field("ICMP Code","number",0)]:[]),
    field("Enable IPX Encryption?","switch",true),field("Algorithm","select","aes-256-gcm",["aes-256-gcm","chacha20-poly1305","aes-128-gcm"]),field("KDF Iterations","number",100000)
    ]:[field("Tunnel Listen Port on Iran","number",8443),field("Enable TCP_NODELAY?","switch",true)]),
    field("Kernel Tuning Profile","select","balanced",["balanced","fast","latency","resource"])
  ],ports:{default443:true,protocols:["tcp","udp","both"],defaultProtocol:"both",limit:null},requiresForeign:false,ipVersion:null};
}
async function serve(route){
  const u=new URL(route.request().url()),p=u.pathname;
  if(u.host!=="kerov.test")return route.abort();
  if(p.startsWith("/api/")){
    const result=p==="/api/session"?{username:"admin",role:"admin",viewer:false,version:"v6.5.0"}:
      p==="/api/snapshot"?{metrics:{sample:Math.floor(Date.now()/1000),cpu:24,ram:38,disk:42},tunnels:[]}:
      p==="/api/tunnel-form"?route.request().method()==="GET"?{directions:catalog,serverIp:"192.0.2.1"}:schema(route.request().postDataJSON().values):
      p==="/api/history"?{history:[]}:p.includes("timeline")?{samples:[],daily:[],events:[],persistent:true}:{};
    if(p==="/api/provision")throw new Error("Regression must never deploy");
    return route.fulfill({status:200,contentType:"application/json",body:JSON.stringify(result)});
  }
  const f=p==="/"?path.join(web,"index.html"):path.join(web,p.slice(1));
  if(!f.startsWith(web)||!fs.existsSync(f))return route.fulfill({status:404});
  const mime=p.endsWith(".js")?"application/javascript":p.endsWith(".css")?"text/css":p.endsWith(".webp")?"image/webp":p.endsWith(".woff2")?"font/woff2":p.endsWith(".ttf")?"font/ttf":"text/html";
  await route.fulfill({status:200,contentType:mime,headers:{"Content-Security-Policy":"default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; connect-src 'self'; img-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"},body:fs.readFileSync(f)});
}
const options={executablePath:process.env.KEROV_CHROMIUM_PATH||undefined,headless:true,args:JSON.parse(process.env.KEROV_CHROMIUM_ARGS||'["--no-sandbox","--disable-dev-shm-usage"]')};
const cases=(process.env.KEROV_WIZARD_CASES||"320x480:fa:dark,360x640:en:light,390x844:fa:dark,430x932:en:dark,390x360:fa:light,390x280:fa:dark,390x844:en:dark:largest,1440x900:en:dark").split(",");
(async()=>{
  let failures=[];
  for(const entry of cases){
    const [size,lang,theme,textSize="regular"]=entry.split(":"),[width,height]=size.split("x").map(Number);
    const browser=await chromium.launch(options);
    try {
      const p=await browser.newPage({...width<600?devices["Pixel 7"]:{},viewport:{width,height},isMobile:width<600,hasTouch:width<600});
      p.on("pageerror",error=>failures.push([entry,"JS",error.message]));
      p.on("console",m=>{if(m.type()==="error"&&/Content Security Policy/i.test(m.text()))failures.push([entry,"CSP",m.text()]);});
      await p.addInitScript(({lang,theme,textSize})=>{localStorage.setItem("kerov-language",lang);localStorage.setItem("kerov-display-theme",theme);localStorage.setItem("kerov-display-v2",JSON.stringify({size:textSize}));},{lang,theme,textSize});
      await p.route("http://kerov.test/**",serve);
      await p.goto("http://kerov.test/");await p.waitForFunction(()=>!$("panel").hidden && state.snapshot.metrics.sample);
      if(width<600)await p.locator(".bottom-nav [data-page=create]").click();
      else await p.locator('#panel-nav [data-page="create"]').click();
      await p.waitForFunction(()=>!!state.catalog);
      const shield=await p.evaluate(async()=>{const im=document.querySelector("#creation-dialog .wizard-shield");if(!im)return 0;await im.decode().catch(()=>{});return im.naturalWidth;});assert(shield>0,"bundled shield asset failed to load");
      const arrows=p.locator("#enterprise-wizard-preview .enterprise-route-direction-arrow path");
      assert.equal(await arrows.count(),2,"approved draft route must show both direction indicators");
      const reversePath=await arrows.first().getAttribute("d");
      await p.locator('.enterprise-basics-direction [data-wizard-choice="direct"]').click();
      assert.equal(await p.evaluate(()=>state.create.draft.direction),"direct");
      assert.notEqual(await arrows.first().getAttribute("d"),reversePath,"route arrows must track actual draft direction");
      await p.locator('.enterprise-basics-direction [data-wizard-choice="reverse"]').click();
      assert.equal(await arrows.first().getAttribute("d"),reversePath);
      assert.equal(await p.locator(width<600?'.bottom-nav [data-page="create"]':'#panel-nav [data-page="create"]').getAttribute("aria-current"),"page");
      const issues=async(stage,scrollName)=>{
        const issues=await p.evaluate(({stage,scrollName})=>{
          const dlg=$("creation-dialog"),head=dlg.querySelector(".wizard-head"),steps=dlg.querySelector(".wizard-steps"),body=dlg.querySelector(".wizard-body"),foot=dlg.querySelector(".wizard-footer");
          const r=e=>e.getBoundingClientRect(),hr=r(head),sr=r(steps),br=r(body),fr=r(foot),dr=r(dlg),out=[];
          const check=(test,msg)=>{if(!test)out.push(msg);};
          check(hr.bottom<=sr.top+1,"header/stepper overlap");
          const sideways=sr.right<=br.left+1||sr.left>=br.right-1;
          check(sr.bottom<=br.top+1||sideways,"stepper/body overlap");
          if(innerWidth>850)check(sideways,"desktop stepper must sit beside the body");
          check(br.bottom<=fr.top+1,"body/footer overlap");
          check(fr.bottom<=dr.bottom+1,"footer clipped");
          check(dr.top>=-1&&dr.bottom<=innerHeight+1,"dialog outside viewport");
          const dock=document.querySelector(".bottom-nav");
          if(dock.getClientRects().length&&getComputedStyle(dock).display!=="none")check(fr.bottom<=r(dock).top+2,"wizard footer overlaps bottom navigation");
          check(br.height>=40,"body has unusable height "+br.height.toFixed(1));
          for(const wrapper of body.querySelectorAll(".wizard-input-icon")){
            const input=wrapper.querySelector("input"),icon=wrapper.querySelector(".k-icon");
            if(!input||!icon)continue;
            const ir=r(input),ar=r(icon),is=getComputedStyle(input),rtl=getComputedStyle(wrapper).direction==="rtl";
            const pad=parseFloat(rtl?is.paddingRight:is.paddingLeft);
            check(pad>=ar.width+14,"icon text padding insufficient: "+input.getAttribute("data-field")+" "+pad);
            check(rtl?ar.left>=ir.right-pad-1:ar.right<=ir.left+pad+1,"icon overlaps editable text: "+input.getAttribute("data-field"));
          }
          for(const li of steps.querySelectorAll("li")){
            const lr=r(li);
            check(lr.top>=sr.top-1&&lr.bottom<=sr.bottom+1,"step label clipped: "+li.innerText+" ["+lr.bottom.toFixed(1)+">"+sr.bottom.toFixed(1)+"]");
            check(lr.left>=sr.left-1&&lr.right<=sr.right+1,"step horizontally clipped: "+li.innerText);
          }
          if(scrollName){
            const fields=body.querySelectorAll(stage.startsWith("keyboard")?"input:not([type=radio]):not([type=checkbox]),textarea":"input,select,textarea");
            const target=scrollName==="first"?fields[0]:Array.from(fields).at(-1);
            if(target){
              target.focus();target.scrollIntoView({block:"center",inline:"nearest"});
              const tr=r(target),post=r(body);
              check(tr.top>=post.top-1&&tr.bottom<=post.bottom+1,scrollName+" input not fully visible: "+JSON.stringify([tr.top,tr.bottom,post.top,post.bottom]));
              const hit=document.elementFromPoint(tr.left+tr.width/2,tr.top+tr.height/2);
              check(hit===target||target.contains(hit),scrollName+" input covered by "+String(hit?.className));
              check(r(head).top===hr.top&&r(steps).top===sr.top&&r(foot).top===fr.top,"chrome moved while scrolling");
            }
          }
          return {stage,issues:out,rects:{header:[hr.top,hr.bottom],steps:[sr.top,sr.bottom],body:[br.top,br.bottom],footer:[fr.top,fr.bottom]},bodyScroll:body.scrollTop,bodyHeight:body.clientHeight,scrollHeight:body.scrollHeight};
        },{stage,scrollName});
        console.log(JSON.stringify({entry,...issues}));
        if(issues.issues.length)failures.push([entry,stage,...issues.issues]);
      };
      const next=p.locator("#wizard-form .wizard-footer button[type=submit]");
      await issues("destination");
      const routeImage=await p.evaluate(async()=>{const im=document.querySelector("#enterprise-wizard-preview .enterprise-route-art");if(!im)return 0;await im.decode().catch(()=>{});return im.naturalWidth;});
      assert.equal(routeImage,596,"bundled approved cutaway artwork must decode at its original width");
      assert.equal(await p.locator("#enterprise-wizard-preview .enterprise-route-art").getAttribute("src"),"/kerov-route-draft-exact.webp");
      if(width<=1079){
        await p.locator("#wizard-preview-mobile > summary").click();
        await p.locator("#enterprise-wizard-preview").waitFor({state:"visible"});
        await issues("preview");
      }
      await p.emulateMedia({reducedMotion:"no-preference"});
      const draftRay=p.locator("#enterprise-wizard-preview .ent-draft-sweep .ent-optical-ray").first();
      assert.equal(await draftRay.evaluate(n=>getComputedStyle(n).animationName),"ent-optical-travel");
      const offset=await draftRay.evaluate(n=>getComputedStyle(n).strokeDashoffset);
      await p.waitForTimeout(400);
      assert.notEqual(await draftRay.evaluate(n=>getComputedStyle(n).strokeDashoffset),offset,"Draft route light must actually travel");
      if(process.env.KEROV_MOTION_SCREENSHOT_DIR&&height>=480){
        const folder=process.env.KEROV_MOTION_SCREENSHOT_DIR;
        fs.mkdirSync(folder,{recursive:true});
        const scene=p.locator("#enterprise-wizard-preview .enterprise-route-scene");
        await scene.screenshot({path:path.join(folder,"draft-a-"+entry.replaceAll(":","-")+".png")});
        await p.waitForTimeout(600);
        await scene.screenshot({path:path.join(folder,"draft-b-"+entry.replaceAll(":","-")+".png")});
      }
      await p.emulateMedia({reducedMotion:"reduce"});
      assert.equal(await draftRay.evaluate(n=>getComputedStyle(n).animationName),"none");
      if(width<=1079)await p.locator("#wizard-preview-mobile > summary").click();

      assert.deepEqual(await p.locator("#enterprise-wizard-preview .enterprise-route-port bdi").allTextContents(),["—","—"],"draft must not show unconfigured endpoint ports");
      await p.locator('#wizard-form input[name=name]').fill("wizard-test");
      await p.locator('#wizard-engine-choice').selectOption("backhaul");
      await p.locator('#wizard-transport-choice').selectOption("tun");
      assert.deepEqual(await p.evaluate(()=>[state.create.draft.engine,state.create.draft.transport]),["backhaul","tun"],"Basics engine and transport must update the real draft");
      await next.click();await p.waitForFunction(()=>state.create.step===1);
      await issues("protocol");
      await p.getByRole("button",{name:"Backhaul Premium",exact:true}).click();
      await p.locator(".protocol-card").filter({hasText:"TUN Tunnel"}).click();
      await next.click();await p.waitForFunction(()=>state.create.step===2 && !state.create.loading);
      await p.locator('[data-field="TUN Encapsulation"] input[value="ipx"]').check();
      await p.waitForFunction(()=>!!document.querySelector('[data-field="IPX Profile"]') && !state.create.loading);
      await p.locator('[data-field="IPX Profile"] input[value="icmp"]').check();
      await p.waitForFunction(()=>!!document.querySelector('[data-field="ICMP Type"]') && !state.create.loading);
      await p.locator('[data-field="Foreign Server Public IP"]').fill("198.51.100.10");
      await issues("security-first","first");
      await issues("security-last","last");
      if(process.env.KEROV_WIZARD_SCREENSHOT_DIR){
        await p.evaluate(()=>document.querySelector("#creation-dialog .wizard-body").scrollTop=0);
        await p.screenshot({path:path.join(process.env.KEROV_WIZARD_SCREENSHOT_DIR,entry.replaceAll(":","-")+"-top.png")});
        await p.locator('[data-field="Foreign TUN Remote CIDR"]').evaluate(e=>e.scrollIntoView({block:"start"}));
        await p.screenshot({path:path.join(process.env.KEROV_WIZARD_SCREENSHOT_DIR,entry.replaceAll(":","-")+".png")});
      }
      // Emulate Android keyboard/layout-viewport resize while an input is focused.
      if(width<600&&height>=640){
        await p.setViewportSize({width,height:360});
        await issues("keyboard-first","first");await issues("keyboard-last","last");
        await p.setViewportSize({width,height});
      }
      await next.click();await p.waitForFunction(()=>state.create.step===3);
      await issues("ports");
      // Add real mapping rows without provisioning; ensure latest and first field can be reached.
      const add=p.locator("#dynamic-settings button").last();
      for(let i=0;i<3;i++)await add.click();
      await issues("port-first","first");await issues("port-last","last");
      await p.locator("#wizard-form .wizard-footer button").first().click();
      await p.waitForFunction(()=>state.create.step===2);await issues("back-to-security","first");
      await p.locator("#creation-dialog .close").click();await p.waitForFunction(()=>!$("creation-dialog").open);
    }catch(error){failures.push([entry,"exception",error.stack]);}
    finally{await browser.close();}
  }
  console.log(JSON.stringify({failures},null,2));if(failures.length)process.exitCode=1;
})().catch(error=>{console.error(error);process.exit(1)});
