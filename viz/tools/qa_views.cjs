// Snímky scény z libovolných pohledů: node viz/tools/qa_views.cjs <složka> <šířka> <téma> <pohled:yaw:pitch:zoom:čas>...
// Pohledy: building | whole | entrance | detail | top. Číselné části jsou volitelné.
const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url');
const puppeteer=require(process.env.MENZA_PUPPETEER || 'puppeteer-core');
const [output='views',widthArg='736',theme='dark',...specs]=process.argv.slice(2);
(async()=>{
 const browser=await puppeteer.launch({headless:true,executablePath:process.env.MENZA_CHROME,args:['--no-first-run']});
 fs.mkdirSync(path.join(__dirname,'..','qa',output),{recursive:true});
 try{
  const page=await browser.newPage(),width=Number(widthArg);
  await page.setViewport({width,height:1000,deviceScaleFactor:Number(process.env.DSF||1)});
  await page.emulateMediaFeatures([{name:'prefers-color-scheme',value:theme},{name:'prefers-reduced-motion',value:'reduce'}]);
  await page.goto(pathToFileURL(path.join(__dirname,'..','dist','menza-3d-preview.html')).href);
  await page.waitForSelector('#space-canvas');await page.waitForFunction(()=>document.querySelector('#space-phase').textContent.length>0);
  const set=(id,v)=>page.$eval('#space-'+id,(e,v)=>{e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}));},v);
  await page.$eval('details',e=>{e.open=true;});
  for(const spec of specs){
   const [mode,yaw,pitch,zoom,time]=spec.split(':');
   await page.click('#space-'+mode);await new Promise(r=>setTimeout(r,250));
   if(time!==undefined&&time!=='')await set('time',time);
   if(yaw)await set('yaw',yaw);if(pitch)await set('pitch',pitch);if(zoom)await set('zoom',zoom);
   await new Promise(r=>setTimeout(r,250));
   const canvas=await page.$('#space-canvas');await page.evaluate(()=>scrollTo(0,0));
   const target=process.env.SEL?await page.$(process.env.SEL):canvas,box=await target.boundingBox(),crop=process.env.CLIP?process.env.CLIP.split(',').map(Number):null;
   await page.screenshot({path:path.join(__dirname,'..','qa',output,`${spec.replaceAll(':','_')}-${width}-${theme}.png`),clip:crop?{x:box.x+crop[0],y:box.y+crop[1],width:crop[2],height:crop[3]}:box,captureBeyondViewport:true});
  }
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
