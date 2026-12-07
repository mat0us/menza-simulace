// Kontrola rozvržení aplikace v prohlížeči: node viz/tools/qa_layout.cjs [složka=rozvrh-po] [šířka]
// Ověřuje: žádný svislý ani vodorovný scroll dokumentu, podíl scény, přehrávač v obrazovce, dosažitelnost ovládání,
// klávesnici (panel, záložky, Esc), obnovu uloženého stavu, kontrast a cíle 44 px v každém stavu panelu. Pořizuje snímky.
const fs=require('fs'),path=require('path'),assert=require('assert'),{pathToFileURL}=require('url');
const puppeteer=require(process.env.MENZA_PUPPETEER || 'puppeteer-core');
const output=process.argv[2]||'rozvrh-po',only=process.argv[3]?Number(process.argv[3]):null;
const sizes=[[1100,700],[736,900],[390,800],[320,640]],themes=['light','dark'],tabs=['results','scenario','sources'];
const wait=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{
 const browser=await puppeteer.launch({headless:true,executablePath:process.env.MENZA_CHROME,args:['--disable-background-networking','--disable-component-update','--no-first-run']});
 const dir=path.join(__dirname,'..','qa',output),report=[];fs.mkdirSync(dir,{recursive:true});
 try{
  for(const [width,height] of sizes.filter(s=>!only||s[0]===only))for(const theme of themes){
   const context=await browser.createBrowserContext(),page=await context.newPage(),errors=[],requests=[],tag=`${width}x${height}-${theme}`;
   page.on('pageerror',e=>errors.push(e.message));page.on('request',r=>{if(/^https?:/.test(r.url()))requests.push(r.url());});
   if(process.env.MENZA_NO_STREAMS)await page.evaluateOnNewDocument(()=>{globalThis.DecompressionStream=undefined;globalThis.MessageChannel=undefined;});
   await page.setViewport({width,height,deviceScaleFactor:1});
   await page.emulateMediaFeatures([{name:'prefers-color-scheme',value:theme},{name:'prefers-reduced-motion',value:'reduce'}]);
   const open=async()=>{await page.goto(pathToFileURL(path.join(__dirname,'..','dist','menza-3d-preview.html')).href);await page.waitForSelector('#space-canvas');await page.waitForFunction(()=>document.querySelector('#space-phase').textContent.length>0);await wait(200);};
   await open();
   const state=()=>page.evaluate(()=>{const a=document.querySelector('#space-app');return{mode:a.dataset.mode,panel:a.dataset.panel,tab:a.dataset.tab};});
   const setPanel=async want=>{if((await state()).panel!==want){await page.click('#space-panel-toggle');await wait(150);}assert.equal((await state()).panel,want);};
   const setTab=async tab=>{await page.click('#space-tab-'+tab);await wait(80);assert.equal((await state()).tab,tab);};
   const mode=(await state()).mode;
   const expectedMode=width>=900?'docked':width>=600?'overlay':'sheet';assert.equal(mode,expectedMode,`Režim ${tag}`);
   const measure=()=>page.evaluate(()=>{
    const rect=s=>{const e=document.querySelector(s),b=e.getBoundingClientRect();return{x:b.left,y:b.top,w:b.width,h:b.height,r:b.right,b:b.bottom};};
    const root=document.querySelector('#menza-spatial'),sample=document.createElement('canvas').getContext('2d'),probe=document.createElement('span');root.append(probe);
    const rgb=v=>{probe.style.color=v;sample.clearRect(0,0,1,1);sample.fillStyle=getComputedStyle(probe).color;sample.fillRect(0,0,1,1);return [...sample.getImageData(0,0,1,1).data].slice(0,3);};
    const lum=a=>a.map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4).reduce((n,v,i)=>n+v*[.2126,.7152,.0722][i],0),ratio=(a,b)=>(Math.max(lum(a),lum(b))+.05)/(Math.min(lum(a),lum(b))+.05);
    const bg=rgb('var(--mx-bg)'),background=el=>{for(let n=el;n;n=n.parentElement){const c=getComputedStyle(n).backgroundColor;if(c!=='rgba(0, 0, 0, 0)'&&c!=='transparent')return rgb(c);}return bg;};
    const visible=e=>{const b=e.getBoundingClientRect();return b.width>0&&b.height>0&&!e.closest('[hidden]')&&getComputedStyle(e).visibility!=='hidden';};
    const texts=[...root.querySelectorAll('.mx-caption,.mx-stat-label,.mx-value,.mx-status-label,.form-label,.btn,.mx-tab,summary,select,.mx-hud strong,.mx-key strong,.mx-brand h2,.mx-unit,.mx-part')].filter(visible).map(e=>({text:e.textContent.trim().slice(0,50),ratio:ratio(rgb(getComputedStyle(e).color),background(e))}));
    const controls=[...root.querySelectorAll('button,input:not([type=hidden]),select,summary')].filter(visible).map(e=>{const t=e.type==='checkbox'?e.closest('label'):e,b=t.getBoundingClientRect();return{id:e.id,w:Math.round(b.width),h:Math.round(b.height)};});
    probe.remove();
    const canvas=rect('#space-canvas'),dock=rect('#space-dock'),de=document.documentElement;
    return{innerWidth,innerHeight,scrollW:de.scrollWidth,scrollH:de.scrollHeight,bodyScrollH:document.body.scrollHeight,canvas,dock,sceneShare:canvas.w*canvas.h/(innerWidth*innerHeight),texts,controls,
     hudOverlap:(()=>{const h=document.querySelector('#space-hud').getBoundingClientRect(),v=document.querySelector('#space-views').getBoundingClientRect();return h.left<v.right&&h.right>v.left&&h.top<v.bottom&&h.bottom>v.top;})()};
   });
   const check=async(label,{minScene,sceneNote}={})=>{
    const m=await measure();
    assert(m.scrollH<=m.innerHeight,`${tag} ${label}: svislý scroll dokumentu ${m.scrollH}>${m.innerHeight}`);
    assert(m.bodyScrollH<=m.innerHeight,`${tag} ${label}: svislý scroll těla`);
    assert(m.scrollW<=m.innerWidth,`${tag} ${label}: horizontální přetečení`);
    assert(m.dock.y>=0&&m.dock.b<=m.innerHeight+.5&&m.dock.x>=0&&m.dock.r<=m.innerWidth+.5,`${tag} ${label}: přehrávač mimo obrazovku`);
    if(minScene)assert(m.sceneShare>=minScene,`${tag} ${label}: scéna ${(m.sceneShare*100).toFixed(1)} % < ${minScene*100} %`);
    assert(m.controls.every(c=>c.w>=44&&c.h>=44),`${tag} ${label}: cíl pod 44 px ${JSON.stringify(m.controls.filter(c=>c.w<44||c.h<44))}`);
    assert(m.texts.every(t=>t.ratio>=4.5),`${tag} ${label}: kontrast ${JSON.stringify(m.texts.filter(t=>t.ratio<4.5))}`);
    assert(!m.hudOverlap,`${tag} ${label}: HUD překrývá přepínač pohledů`);
    report.push({tag,label,sceneShare:Math.round(m.sceneShare*1000)/10,scene:[Math.round(m.canvas.w),Math.round(m.canvas.h)],dockBottom:Math.round(m.dock.b),sceneNote});
    return m;
   };
   const shot=name=>page.screenshot({path:path.join(dir,`${tag}-${name}.png`)});
   // Výchozí stav podle režimu, pak každá záložka při otevřeném panelu a sbalený panel.
   const defaultPanel=expectedMode==='docked'?'open':'closed';assert.equal((await state()).panel,defaultPanel,'Výchozí stav panelu');
   await check('výchozí',{minScene:expectedMode==='sheet'?.55:.6});await shot('vychozi');
   for(const tab of tabs){
    await setPanel('open');await setTab(tab);
    // Při překryvu a na telefonu panel zakrývá / zmenšuje scénu; podíl ověřujeme jen u pevného panelu.
    await check('panel otevřený · '+tab,{minScene:expectedMode==='docked'?.6:expectedMode==='overlay'?.85:null,sceneNote:expectedMode==='sheet'?'scéna se zmenší, přepočítá se':undefined});await shot(`panel-otevreny-${tab}`);
   }
   await setPanel('closed');await check('panel sbalený',{minScene:expectedMode==='sheet'?.55:.85});await shot('panel-sbaleny');
   // Dosažitelnost: každý ovladač jde po přepnutí záložky dostat do obrazovky (scroll jen uvnitř panelu).
   const reach={results:['space-mean','space-p95','space-lost','space-max-q2'],scenario:['space-wave-staggered','space-wave-simultaneous','space-day','space-cashier-1','space-cashier-2','space-cashier-3','space-cashier-4','space-cashier-5','space-cashier-3s','space-trays','space-balk'],sources:['space-yaw','space-pitch','space-zoom']};
   for(const id of ['space-play','space-time','space-speed','space-building','space-entrance','space-detail','space-whole','space-top']){
    const box=await page.evaluate(id=>{const e=document.getElementById(id);e.scrollIntoView({block:'nearest',inline:'nearest'});const b=e.getBoundingClientRect();return{l:b.left,r:b.right,t:b.top,b:b.bottom,w:innerWidth,h:innerHeight};},id);
    assert(box.l>=-1&&box.r<=box.w+1&&box.t>=0&&box.b<=box.h,`${tag}: ${id} mimo obrazovku ${JSON.stringify(box)}`);
   }
   await setPanel('open');
   for(const [tab,ids] of Object.entries(reach)){
    await setTab(tab);
    for(const id of ids){
     const box=await page.evaluate(id=>{const e=document.getElementById(id);e.scrollIntoView({block:'nearest'});const b=e.getBoundingClientRect(),c=e.closest('.mx-panel-body'),p=c?c.getBoundingClientRect():null;return{l:b.left,r:b.right,t:b.top,b:b.bottom,w:innerWidth,h:innerHeight,inPanel:p?b.top>=p.top-1&&b.bottom<=p.bottom+1:true};},id);
     assert(box.l>=-1&&box.r<=box.w+1&&box.t>=-1&&box.b<=box.h+1&&box.inPanel,`${tag}: ${id} nedosažitelné ${JSON.stringify(box)}`);
    }
   }
   assert((await page.evaluate(()=>document.documentElement.scrollHeight<=innerHeight)),`${tag}: po scrollIntoView se dokument posunul`);
   // Změna scénáře: scéna i výsledky se mění zároveň (klíčová čísla jsou vidět i při záložce Scénář).
   await setTab('scenario');
   const keysVisible=await page.evaluate(()=>{const b=document.querySelector('#space-keys').getBoundingClientRect();return b.width>0&&b.bottom<=innerHeight&&b.top>=0;});assert(keysVisible,`${tag}: klíčové výsledky nejsou vidět u Scénáře`);
   const meanBefore=await page.$eval('#space-key-mean',e=>e.textContent);await page.click('#space-cashier-5');await wait(500);
   const meanAfter=await page.$eval('#space-key-mean',e=>e.textContent);assert.notEqual(meanBefore,meanAfter,`${tag}: výsledek se po změně pokladen nezměnil`);
   await page.click('#space-cashier-2');await wait(400);
   // Klávesnice: Tab pořadí pohledy → přehrávač → panel; záložky šipkami; Esc zavře překryv.
   await setTab('results');await page.focus('#space-tab-results');await page.keyboard.press('ArrowRight');assert.equal((await state()).tab,'scenario');
   await page.keyboard.press('End');assert.equal((await state()).tab,'sources');await page.keyboard.press('Home');assert.equal((await state()).tab,'results');
   const focusOrder=await page.evaluate(()=>{const order=[...document.querySelectorAll('#menza-spatial button,#menza-spatial input,#menza-spatial select,#menza-spatial summary')].filter(e=>e.tabIndex>=0&&e.getBoundingClientRect().width>0&&getComputedStyle(e).visibility!=='hidden').map(e=>e.id);const i=id=>order.indexOf(id);return{views:i('space-building'),play:i('space-play'),panel:i('space-panel-toggle'),tab:i('space-tab-results')};});
   assert(focusOrder.views<focusOrder.play&&focusOrder.play<focusOrder.panel&&focusOrder.panel<focusOrder.tab,`${tag}: pořadí Tab ${JSON.stringify(focusOrder)}`);
   await page.focus('#space-panel-toggle');await page.keyboard.press('Enter');await wait(150);assert.equal((await state()).panel,'closed','Klávesnice zavře panel');
   await page.keyboard.press('Enter');await wait(150);assert.equal((await state()).panel,'open','Klávesnice otevře panel');
   if(expectedMode==='overlay'){
    await page.focus('#space-tab-results');await page.keyboard.press('Escape');await wait(150);assert.equal((await state()).panel,'closed','Esc zavře překryv');
    assert.equal(await page.evaluate(()=>document.activeElement.id),'space-panel-toggle','Fokus se vrací na tlačítko panelu');
    assert.equal(await page.$eval('#space-panel',e=>e.getAttribute('role')),'dialog');await setPanel('open');
   }else assert.equal(await page.$eval('#space-panel',e=>e.getAttribute('role')),'complementary');
   // Uložení: záložka a stav panelu přežijí znovunačtení.
   await setTab('sources');await setPanel(expectedMode==='docked'?'closed':'open');
   const want=await state();await page.reload();await page.waitForSelector('#space-canvas');await page.waitForFunction(()=>document.querySelector('#space-phase').textContent.length>0);await wait(200);
   const got=await state();assert.equal(got.panel,want.panel,'Obnova stavu panelu');assert.equal(got.tab,want.tab,'Obnova záložky');
   assert.equal(errors.length,0,`${tag}: chyby JS ${errors}`);assert.equal(requests.length,0,`${tag}: externí požadavky`);
   const banner=await page.$eval('#preview-error',e=>e.hidden?'':e.textContent).catch(()=>'');assert.equal(banner,'','Viditelné hlášení chyby: '+banner);
   await context.close();
  }
 }finally{await browser.close();fs.writeFileSync(path.join(dir,'layout-report.json'),JSON.stringify(report,null,2));}
 console.log(`QA rozvržení ${output}: ${report.length} kontrol; snímky v viz/qa/${output}/`);
})().catch(e=>{console.error(e);process.exitCode=1;});
