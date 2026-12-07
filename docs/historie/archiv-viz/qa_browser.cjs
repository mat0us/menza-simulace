// Lokální kontrola generovaných obalů; Puppeteer je pouze nástroj QA, není součástí aplikace.
const fs=require('fs'),path=require('path'),assert=require('assert'),{pathToFileURL}=require('url');
const puppeteer=require(process.env.MENZA_PUPPETEER || '/Users/mch/.npm/_npx/0929aae77d023606/node_modules/@asyncapi/generator/node_modules/puppeteer-core');
const output=process.argv[2]||'po',only=process.argv[3];
(async()=>{
 const browser=await puppeteer.launch({headless:true,executablePath:process.env.MENZA_CHROME||'/Users/mch/Library/Caches/ms-playwright/chromium-1217/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing',args:['--disable-background-networking','--disable-component-update','--no-first-run']});
 const report=[];fs.mkdirSync(path.join(__dirname,'qa',output),{recursive:true});
 try{
 for(const width of only?[Number(only)]:[320,480,736,1100])for(const theme of ['light','dark'])for(const kind of ['3d']){
  const browserContext=await browser.createBrowserContext(),page=await browserContext.newPage(),errors=[],requests=[];
  page.on('pageerror',e=>errors.push(e.message));page.on('request',r=>{if(/^https?:/.test(r.url()))requests.push(r.url());});
  if(process.env.MENZA_NO_STREAMS)await page.evaluateOnNewDocument(()=>{globalThis.DecompressionStream=undefined;globalThis.MessageChannel=undefined;});
  await page.setViewport({width,height:1000,deviceScaleFactor:1});await page.emulateMediaFeatures([{name:'prefers-color-scheme',value:theme},{name:'prefers-reduced-motion',value:'reduce'}]);
  await page.goto(pathToFileURL(path.join(__dirname,kind==='3d'?'menza-3d-preview.html':'menza-2d-preview.html')).href);
  const handle=await page.$('iframe');const frame=handle?await handle.contentFrame():page;
  await frame.waitForSelector(kind==='3d'?'#space-canvas':'#menza-scene');await frame.waitForFunction(()=>document.querySelector('#space-phase,#menza-phase').textContent.length>0);await new Promise(r=>setTimeout(r,150));
  const timePrefix=kind==='3d'?'space':'menza';
  // Ovládání je v panelu se záložkami; pomocné funkce panel otevřou / sbalí (u 2D šablony nic nedělají).
  const sleep=ms=>new Promise(r=>setTimeout(r,ms)),panelState=()=>frame.$eval('#space-app',a=>a.dataset.panel);
  const reveal=async tab=>{if(kind!=='3d')return;if(await panelState()==='closed'){await frame.click('#space-panel-toggle');await sleep(150);}await frame.click('#space-tab-'+tab);await sleep(100);};
  const collapse=async()=>{if(kind==='3d'&&await panelState()==='open'){await frame.click('#space-panel-toggle');await sleep(150);}};
  assert.equal(await frame.$eval('#'+timePrefix+'-time',e=>Number(e.min)),-5);
  await frame.$eval('#'+timePrefix+'-time',e=>{e.value=-.05;e.dispatchEvent(new Event('input',{bubbles:true}));});
  assert((await frame.$eval('#'+timePrefix+'-phase',e=>e.textContent)).startsWith('Před otevřením'));
  assert.equal(await frame.$eval('#'+timePrefix+'-clock',e=>e.textContent),'10:59:57');
  if(kind==='3d')assert(Number(await frame.$eval('#space-stair-count',e=>e.textContent))>0);
  // První snímek zachytí frontu před otevřením, druhý už probíhající obsluhu.
  const modes=kind==='3d'?['building','whole','entrance','detail']:['scene'];
  for(const mode of modes){
   if(mode==='detail'||kind==='2d')await frame.$eval('#'+timePrefix+'-time',e=>{e.value=3;e.dispatchEvent(new Event('input',{bubbles:true}));});
   if(kind==='3d')await frame.click('#space-'+mode);
   await new Promise(r=>setTimeout(r,300));
   const prefix=`${kind}-${mode}-${width}-${theme}`;
   // Snímání přes page clip drží souřadnice i u vysokého SVG v sandbox iframe.
   await page.evaluate(()=>scrollTo(0,0));await frame.evaluate(()=>scrollTo(0,0));await new Promise(r=>setTimeout(r,100));
   const box=await frame.$(kind==='3d'?'#space-canvas':'#menza-scene');const clip=await box.boundingBox();
   await page.screenshot({path:path.join(__dirname,'qa',output,prefix+'.png'),clip,captureBeyondViewport:true});
   if(mode==='whole')await page.screenshot({path:path.join(__dirname,'qa',output,prefix+'-page.png'),fullPage:true});
  }
  const collect=()=>frame.evaluate(()=>{
   const root=document.querySelector('#menza-spatial,#menza-replay'),sample=document.createElement('canvas').getContext('2d'),probe=document.createElement('span');root.append(probe);
   const rgb=value=>{probe.style.color=value;sample.clearRect(0,0,1,1);sample.fillStyle=getComputedStyle(probe).color;sample.fillRect(0,0,1,1);return [...sample.getImageData(0,0,1,1).data].slice(0,3);};
   const mix=(a,b,k)=>a.map((v,i)=>Math.round(v+(b[i]-v)*k)),lum=a=>a.map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4).reduce((n,v,i)=>n+v*[.2126,.7152,.0722][i],0),ratio=(a,b)=>(Math.max(lum(a),lum(b))+.05)/(Math.min(lum(a),lum(b))+.05);
   const bg=rgb('var(--mx-bg)'),fg=rgb('var(--mx-ink)'),scene=mix(bg,fg,.03),step=mix(scene,fg,.22);
   const background=el=>{for(let n=el;n;n=n.parentElement){const c=getComputedStyle(n).backgroundColor;if(c!=='rgba(0, 0, 0, 0)'&&c!=='transparent')return rgb(c);}return bg;};
   const texts=[...root.querySelectorAll('.mx-caption,.mx-stat-label,.mx-value,.mx-status-label,.form-label,.btn,.mx-tab,summary,select,.mx-hud strong,.mx-key strong,.mx-brand h2,.mx-unit,.mx-part')].filter(e=>e.getBoundingClientRect().width&&!e.closest('[hidden]')&&getComputedStyle(e).visibility!=='hidden').map(e=>({text:e.textContent.trim().slice(0,65),ratio:ratio(rgb(getComputedStyle(e).color),background(e))}));
   const plots=[1,2,3,4].map(i=>({series:i,scene:ratio(rgb(`var(--mx-series-${i})`),scene),steps:ratio(rgb(`var(--mx-series-${i})`),step)}));
   const controls=[...root.querySelectorAll('button,input:not([type=hidden]),select,summary')].filter(e=>e.getBoundingClientRect().width&&!e.closest('[hidden]')&&getComputedStyle(e).visibility!=='hidden').map(e=>{const target=e.type==='checkbox'?e.closest('label'):e,b=target.getBoundingClientRect();return{id:e.id,tag:e.tagName,w:b.width,h:b.height,name:e.getAttribute('aria-label')||e.labels?.[0]?.textContent||e.textContent};});
   probe.remove();return{width:innerWidth,scroll:document.documentElement.scrollWidth,controls,texts,plots};
  });
  // Kontrast a cíle se kontrolují v každé záložce při otevřeném panelu i při sbaleném panelu.
  let metrics=await collect();
  if(kind==='3d')for(const tab of ['results','scenario','sources']){await reveal(tab);const m=await collect();metrics={...metrics,controls:metrics.controls.concat(m.controls),texts:metrics.texts.concat(m.texts),scroll:Math.max(metrics.scroll,m.scroll)};}
  await collapse();
  report.push({viewport:width,theme,kind,preopening:true,errors,requests,...metrics});
  assert.equal(metrics.scroll<=metrics.width,true,'Horizontální přetečení');
  assert(metrics.controls.every(c=>c.w>=44&&c.h>=44),'Dotykový cíl pod 44 px');
  assert(metrics.texts.every(t=>t.ratio>=4.5),'Nedostatečný kontrast textu');
  assert(metrics.plots.every(p=>p.scene>=3&&p.steps>=3),'Nedostatečný kontrast datových značek');
  assert.equal(requests.length,0,'Externí požadavky');assert.equal(errors.length,0,'Chyby JavaScriptu');
  const banner=await page.$eval('#preview-error',e=>e.hidden?'':e.textContent).catch(()=>'');assert.equal(banner,'','Viditelné hlášení chyby: '+banner);
  if(width===736&&theme==='light'){
   if(kind==='3d'){
    const canvas=await frame.$('#space-canvas');
    for(const deficiency of ['deuteranopia','protanopia']){
     await page.emulateVisionDeficiency(deficiency);await page.evaluate(()=>scrollTo(0,0));await frame.evaluate(()=>scrollTo(0,0));
     await page.screenshot({path:path.join(__dirname,'qa',output,`3d-detail-736-${deficiency}.png`),clip:await canvas.boundingBox(),captureBeyondViewport:true});
    }
    await page.emulateVisionDeficiency('none');
   }
   const prefix=kind==='3d'?'space':'menza',read=id=>frame.$eval('#'+prefix+'-'+id,e=>e.value);
   await reveal('scenario');await frame.focus('#'+prefix+'-cashier-4');await page.keyboard.press('Enter');assert.equal(await read('cashiers'),'4');
   const focus=await frame.$eval('#'+prefix+'-cashier-4',e=>({style:getComputedStyle(e).outlineStyle,width:parseFloat(getComputedStyle(e).outlineWidth)}));assert(focus.style!=='none'&&focus.width>=2);
   await frame.click('#'+prefix+'-wave-simultaneous');assert.equal(await read('waves'),'simultaneous');
   await frame.select('#'+prefix+'-trays','2');assert.equal(await read('trays'),'2');assert((await frame.$eval('#'+prefix+'-wait-parts',e=>e.textContent)).includes('Tácy'));
   await frame.$eval('#'+prefix+'-time',e=>{e.value=3;e.dispatchEvent(new Event('input',{bubbles:true}));});
   await page.evaluate(()=>scrollTo(0,0));await frame.evaluate(()=>scrollTo(0,0));await new Promise(r=>setTimeout(r,100));
   await page.screenshot({path:path.join(__dirname,'qa',output,kind+'-tacy2-736-light.png'),clip:await (await frame.$(kind==='3d'?'#space-canvas':'#menza-scene')).boundingBox(),captureBeyondViewport:true});
   const before=Number(await read('time'));await frame.focus('#'+prefix+'-play');await page.keyboard.press('Space');await new Promise(r=>setTimeout(r,550));assert(Number(await read('time'))>before);await page.keyboard.press('Space');
   const paused=Number(await read('time'));await new Promise(r=>setTimeout(r,150));assert.equal(Number(await read('time')),paused);
   await frame.focus('#'+prefix+'-time');await page.keyboard.press('ArrowRight');assert(Number(await read('time'))>paused);
   await frame.select('#'+prefix+'-day','friday');await frame.$eval('#'+prefix+'-time',e=>{e.value=149.9;e.dispatchEvent(new Event('input',{bubbles:true}));});
   await frame.click('#'+prefix+'-play');await new Promise(r=>setTimeout(r,150));await frame.click('#'+prefix+'-play');assert((await frame.$eval('#'+prefix+'-phase',e=>e.textContent)).startsWith('Zavřeno'));
   // Změna tématu a preference pohybu za běhu.
   await page.emulateMediaFeatures([{name:'prefers-color-scheme',value:'dark'},{name:'prefers-reduced-motion',value:'no-preference'}]);await new Promise(r=>setTimeout(r,300));
   const oldMean=await frame.$eval('#'+prefix+'-mean',e=>e.displayValue);await frame.click('#'+prefix+'-cashier-5');await new Promise(r=>setTimeout(r,80));
   const intermediate=await frame.$eval('#'+prefix+'-mean',e=>({target:e.displayValue,shown:Number(e.textContent.replace(/\s/g,'').replace(',','.'))}));
   assert(intermediate.shown>=Math.min(oldMean,intermediate.target)-.01&&intermediate.shown<=Math.max(oldMean,intermediate.target)+.01);
   await new Promise(r=>setTimeout(r,300));
   if(kind==='3d'){
    await collapse();await frame.click('#space-whole');await new Promise(r=>setTimeout(r,300));assert.equal(await frame.$eval('#space-whole',e=>e.getAttribute('aria-pressed')),'true');
    await frame.evaluate(()=>{globalThis.qaRaf=0;const raf=requestAnimationFrame;globalThis.requestAnimationFrame=cb=>{qaRaf++;return raf(cb);};});
    await frame.click('#space-detail');await new Promise(r=>setTimeout(r,300));assert((await frame.evaluate(()=>qaRaf))>0,'Plynulý přechod kamery');
    await page.emulateMediaFeatures([{name:'prefers-color-scheme',value:'dark'},{name:'prefers-reduced-motion',value:'reduce'}]);await new Promise(r=>setTimeout(r,100));await frame.evaluate(()=>{qaRaf=0;});await frame.click('#space-top');assert.equal(await frame.evaluate(()=>qaRaf),0,'Reduced motion');
    await reveal('sources');await frame.$eval('details',e=>{e.open=true;});await frame.focus('#space-yaw');const yaw=Number(await read('yaw'));await page.keyboard.press('ArrowRight');assert.equal(Number(await read('yaw')),yaw+1);
   }else{
    const graph=await frame.$('#menza-history');await graph.evaluate(e=>e.scrollIntoView({block:'center'}));await new Promise(r=>setTimeout(r,100));const box=await graph.boundingBox();await page.mouse.move(box.x+box.width*.45,box.y+50);assert((await frame.$eval('#menza-history-detail',e=>e.textContent)).includes('osob'));
   }
   report.at(-1).keyboardAndPlayback=true;report.at(-1).liveTheme=true;
   const saved=await frame.evaluate(()=>window.openai.widgetState.modelContent);await page.reload();
   const restoredFrame=await page.$('iframe'),restored=restoredFrame?await restoredFrame.contentFrame():page;await restored.waitForSelector('#'+prefix+'-time');await restored.waitForFunction(()=>document.querySelector('#space-phase,#menza-phase').textContent.length>0);
   assert.equal(await restored.$eval('#'+prefix+'-cashiers',e=>e.value),saved.pokladny);
   assert.equal(await restored.$eval('#'+prefix+'-day',e=>e.value),saved.den);assert.equal(Number(await restored.$eval('#'+prefix+'-trays',e=>e.value)),saved.tacy);
   const actualTime=Number(await restored.$eval('#'+prefix+'-time',e=>e.value));
   assert(Math.abs(actualTime-saved.cas_min)<.031,JSON.stringify({kind,saved:saved.cas_min,actualTime}));
   assert.equal(await restored.evaluate(()=>window.openai.widgetState.modelContent.cas_min),saved.cas_min);
   report.at(-1).stateRestored=true;
  }
  await browserContext.close();
 }
 }finally{await browser.close();fs.writeFileSync(path.join(__dirname,'qa',output,'browser-report.json'),JSON.stringify(report,null,2));}
 console.log(`QA ${output}: ${report.length} stránek; chyby JS ${report.reduce((n,r)=>n+r.errors.length,0)}; horizontální přetečení ${report.filter(r=>r.scroll>r.width).length}.`);
})().catch(e=>{console.error(e);process.exitCode=1;});
