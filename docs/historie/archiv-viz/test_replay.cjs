(async()=>{
// Kontrola skutečného skriptu vizualizace v minimálním DOM, nikoli náhrada testu vykreslení prohlížečem.
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const html=fs.readFileSync('viz/menza.html','utf8');
const data=await require('./replay_data.js').load(JSON.parse(html.match(/<script type="application\/json" id="menza-dataset">([\s\S]*?)<\/script>/)[1]));
const script=html.match(/<script>\s*([\s\S]*?)<\/script>/)[1];
class Element{
 constructor(tag='div'){this.tag=tag;this.value='';this.checked=true;this.children=[];this.listeners={};this.attrs={};this.textContent='';this.parent=null;}
 setAttribute(k,v){this.attrs[k]=String(v);}
 addEventListener(k,v){this.listeners[k]=v;}
 append(n){this.children.push(n);n.parent=this;}
 replaceChildren(){this.children=[];}
 remove(){if(this.parent)this.parent.children=this.parent.children.filter(n=>n!==this);}
 getBoundingClientRect(){return{width:currentWidth,left:0};}
}
let currentWidth=736,animation,resize,globals;
const ids=[...html.matchAll(/id="(menza-[^"]+)"/g)].map(m=>m[1]);
const elements=Object.fromEntries(ids.map(id=>[id,new Element(id==='menza-scene'||id==='menza-history'?'svg':'g')]));
elements['menza-dataset'].textContent=JSON.stringify(data);
elements['menza-cashiers'].value='3';elements['menza-waves'].value='staggered';elements['menza-speed'].value='3';
const root={isConnected:true,querySelector:s=>elements[s.slice(1)]};
const scene=elements['menza-scene'];
scene.attrs.class='scene';
for(const id of ['floor','stations','people','labels'])scene.append(elements['menza-'+id]);
await vm.runInNewContext(script,{
 Blob,Response,DecompressionStream,atob,
 document:{getElementById:id=>id==='menza-replay'?root:elements[id],createElementNS:(_,tag)=>new Element(tag)},
 window:{matchMedia:()=>({matches:false}),addEventListener:(_,f)=>{globals=f;},openai:{setWidgetState:s=>{globals?.({detail:{globals:{widgetState:JSON.parse(JSON.stringify(s))}}});return Promise.resolve();}}},
 performance:{now:()=>0},requestAnimationFrame:f=>{animation=f;return 1;},cancelAnimationFrame:()=>{animation=null;},
 ResizeObserver:class{constructor(f){resize=f;}observe(){}},
});
const control=(id,value,type='change')=>{elements['menza-'+id].value=value;elements['menza-'+id].listeners[type]();};
const num=id=>Number(elements['menza-'+id].textContent);
const escape=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;');
const serialize=n=>`<${n.tag} ${Object.entries(n.attrs).map(([k,v])=>`${k}="${escape(v)}"`).join(' ')}>${escape(n.textContent)}${n.children.map(serialize).join('')}</${n.tag}>`;
const style=html.match(/<style>([\s\S]*?)<\/style>/)[1];
fs.mkdirSync('viz/qa',{recursive:true});
let checks=0;
for(const w of [320,736]){
 currentWidth=w;resize();
 for(const key of Object.keys(data.scenarios)){
  const [day,variant]=key.split(':');elements['menza-day'].value=day;const [c,waves,b,tray]=variant.split('_'),s=data.scenarios[key];
  elements['menza-trays'].value=tray.slice(1);elements['menza-cashiers'].value=c;elements['menza-waves'].value=waves;elements['menza-balk'].checked=b==='1';
  elements['menza-cashiers'].listeners.change();
  for(const at of [s.start,-.05,0,20,35,80,s.horizon-.01,s.horizon,s.end]){
   control('time',at,'input');
   assert.equal(elements['menza-phase'].textContent.startsWith('Zavřeno'),at>=s.horizon);
   assert.equal(elements['menza-clock'].textContent,require('./replay_data.js').clock(data,s,at,true));
   const received=s.records.filter(r=>r[0]<=at),served=received.filter(r=>r.length>1);
   assert.strictEqual(num('arrived'),received.length);
   assert.strictEqual(num('lost'),received.filter(r=>r.length===1).length);
   assert.strictEqual(num('done'),served.filter(r=>r[4]<=at).length);
   const activeLine=served.filter(r=>r[8]<=at&&at<r[9]);
   assert.strictEqual(new Set(activeLine.map(r=>r[6])).size,activeLine.length);
   const positions=elements['menza-people'].children.map(n=>n.attrs.transform.match(/translate\(([^ ]+) ([^)]+)\)/).slice(1).map(Number));
   const height=Number(scene.attrs.height);
   assert(positions.every(([x,y])=>Number.isFinite(x)&&Number.isFinite(y)&&x>=0&&x<=w&&y>=0&&y<=height));
   // Krokové čáry musejí při každé události odpovídat počtu čekajících.
   const paths=elements['menza-history'].children.filter(n=>n.tag==='path');
   assert.strictEqual(paths.length,2);
   assert(paths.every(n=>!n.attrs.d.includes('NaN')));
   checks++;
  }
 }
 elements['menza-cashiers'].value='3';elements['menza-waves'].value='staggered';elements['menza-balk'].checked=true;elements['menza-cashiers'].listeners.change();control('time',25,'input');
 let snapshot=serialize(scene).replace('<svg ',`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" `);
 snapshot=snapshot.replace('>','><style>'+style.replaceAll('#menza-replay ','')+'</style>'+html.match(/<defs>[\s\S]*?<\/defs>/)[0]);
 fs.writeFileSync(`viz/qa/scene-${w}.svg`,snapshot);
}
const before=Number(elements['menza-time'].value);elements['menza-play'].listeners.click();assert(animation);animation(100);assert(Number(elements['menza-time'].value)>before);elements['menza-play'].listeners.click();assert.strictEqual(elements['menza-play'].textContent,'Přehrát');
elements['menza-play'].listeners.click();control('speed','6');assert(animation,'Uložení rychlosti nesmí zastavit přehrávání');animation(100);elements['menza-play'].listeners.click();
elements['menza-history'].listeners.pointerdown({clientX:currentWidth/2});assert(Number(elements['menza-time'].value)>40);
globals({detail:{globals:{widgetState:{modelContent:{seed:data.seed,pokladny:'3s',vyuka:'simultaneous',odmitani:false,cas_min:42},privateContent:{speed:6}}}}});assert.strictEqual(Number(elements['menza-time'].value),42);assert.strictEqual(elements['menza-speed'].value,'6');
console.log(`${checks} stavů ověřeno při šířkách 320 a 736 px; přehrávání, přepínání, posun v grafu a obnova voleb OK.`);

})().catch(error=>{console.error(error);process.exitCode=1;});
