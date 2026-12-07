(async()=>{
// Kontrola skutečného skriptu v minimálním DOM; nejde o test prohlížečového layoutu.
const fs=require('fs'),vm=require('vm'),assert=require('assert'),{Space:M,Replay}=require('../viz/.build/lib.cjs');
const html=fs.readFileSync(__dirname+'/../viz/dist/menza-3d.html','utf8');
const payload=html.match(/id="space-dataset">([\s\S]*?)<\/script>/)[1],data=await Replay.load(JSON.parse(payload));
const script=html.match(/<script>([\s\S]*?)<\/script>/)[1];
const context={clearRect(){},fillRect(){},setTransform(){},beginPath(){},moveTo(){},lineTo(){},closePath(){},arc(){},fill(){},fillText(){},measureText:s=>({width:s.length*7}),stroke(){},getImageData:()=>({data:[100,130,170,255]})};
let width=736,animation,resize,globals,lastSaved=null,echoMode='sync',pendingStates=[],layoutMode='docked';
const echo=s=>globals?.({detail:{globals:{widgetState:s}}});
class Element{
 constructor(){this.listeners={};this.attrs={};this.value='';this.checked=true;this.style={};this.children=[];this.classList={add(){},remove(){}};this.textContent='';}
 addEventListener(k,f){this.listeners[k]=f;}
 setAttribute(k,v){this.attrs[k]=String(v);}
 getAttribute(k){return this.attrs[k];}
 append(n){this.children.push(n);}
 remove(){}
 setPointerCapture(){}
 getBoundingClientRect(){return{width};}
 getContext(){return context;}
}
const elements=Object.fromEntries([...html.matchAll(/id="(space-[^"]+)"/g)].map(m=>[m[1],new Element()]));
const root=new Element();root.querySelector=s=>{assert(elements[s.slice(1)],'Neexistující prvek '+s);return elements[s.slice(1)];};
elements['space-dataset'].textContent=payload;elements['space-cashiers'].value='2';elements['space-waves'].value='staggered';elements['space-speed'].value='3';
vm.runInNewContext(script,{
 Blob,Response,DecompressionStream,atob,
 document:{getElementById:()=>root,createElement:()=>new Element(),documentElement:new Element()},
 window:{matchMedia:()=>({matches:false,addEventListener(){}}),addEventListener:(_,f)=>{globals=f;},devicePixelRatio:1,openai:{setWidgetState:s=>{lastSaved=JSON.parse(JSON.stringify(s));if(echoMode==='sync')echo(lastSaved);else pendingStates.push(lastSaved);return Promise.resolve();}}},
 getComputedStyle:()=>({color:'rgb(100,130,170)',fontSize:'14px',fontFamily:'Arial',getPropertyValue:()=>layoutMode}),
 performance:{now:()=>0},requestAnimationFrame:f=>{animation=f;return 1;},cancelAnimationFrame:()=>{animation=null;},
 ResizeObserver:class{constructor(f){resize=f;}observe(){}},MutationObserver:class{observe(){}},setTimeout:f=>1,clearTimeout(){},
});
// Aplikace je po načtení dat asynchronní; značka data-ready říká, že je napojená.
for(let i=0;i<2000&&root.attrs['data-ready']!=='true';i++)await new Promise(r=>setTimeout(r,5)); // čeká na rozbalení dat reálný čas (až 10 s), ne pevný počet cyklů smyčky
assert.equal(root.attrs['data-ready'],'true','Aplikace se nespustila');
const el=k=>elements['space-'+k],control=(k,v,event='change')=>{el(k).value=v;el(k).listeners[event]();};
for(const w of [320,736]){
 width=w;resize();
 for(const [key,s] of Object.entries(data.scenarios)){
  const [day,variant]=key.split(':');el('day').value=day;const [c,waves,b,tray]=variant.split('_');el('trays').value=tray.slice(1);el('cashiers').value=c;el('waves').value=waves;el('balk').checked=b==='1';el('cashiers').listeners.change();
  for(const t of [s.start,-.05,0,25,s.horizon-.01,s.horizon,s.end]){
   control('time',t,'input');
   assert.equal(el('clock').textContent,Replay.clock(data,s,t,true));
   assert.equal(el('phase').textContent.startsWith('Zavřeno'),t>=s.horizon);
   const records=s.records.filter(r=>r[0]<=t);
   assert.equal(Number(el('lost').textContent),records.filter(r=>r.length===1).length);
   assert.equal(Number(el('done').textContent),records.filter(r=>r.length>1&&r[4]<=t).length);
   assert.equal(Number(el('q1').textContent),records.filter(r=>r.length>1&&r[0]<=t&&t<r[1]).length);
   assert.equal(Number(el('q2').textContent),records.filter(r=>r.length>1&&r[2]<=t&&t<r[3]).length);
   assert.equal(Number(el('stair-count').textContent),M.positions(data,s,M.stateAt(s,t),t).stairCount);
  }
 }
}
control('time',20,'input');el('play').listeners.click();assert(animation);animation(50);assert(Number(el('time').value)>20);el('play').listeners.click();assert.equal(el('play').textContent,'Přehrát');
el('whole').listeners.click();assert.equal(el('whole').attrs['aria-pressed'],'true');el('top').listeners.click();assert.equal(Number(el('pitch').value),89);
el('detail').listeners.click();assert.equal(Number(el('pitch').value),48);control('yaw',100,'input');assert.equal(el('yaw-value').textContent,'100°');
el('canvas').listeners.pointerdown({clientX:10,clientY:20,pointerId:1});el('canvas').listeners.pointermove({clientX:50,clientY:20});el('canvas').listeners.pointerup();assert.equal(Number(el('yaw').value),120);assert(lastSaved);
el('canvas').listeners.wheel({preventDefault(){},deltaY:-100});assert(Number(el('zoom').value)>1);
el('entrance').listeners.click();assert.equal(el('entrance').attrs['aria-pressed'],'true');assert.equal(el('detail').attrs['aria-pressed'],'false');assert.equal(lastSaved.privateContent.view.entrance,true);
globals({detail:{globals:{widgetState:{modelContent:{pokladny:'2',vlny:'staggered',odmitani:true,cas_min:42},privateContent:{version:1,speed:'6',view:{yaw:10,pitch:70,zoom:1.4,whole:true}}}}}});
assert.equal(Number(el('time').value),42);assert.equal(el('speed').value,'6');assert.equal(Number(el('zoom').value),1.4);
// Starý pohled „celá jídelna“ se přenese na řez s okolím, ne na holý interiér; tlačítko Budova X zůstává dostupné.
assert.equal(el('whole').attrs['aria-pressed'],'true');assert.equal(el('building').attrs['aria-pressed'],'false');assert(typeof el('building').listeners.click==='function','Tlačítko Budova X musí zůstat dostupné');
globals({detail:{globals:{widgetState:{modelContent:{pokladny:'2',vlny:'staggered',odmitani:true,cas_min:-.05},privateContent:{version:2,speed:'3',view:{yaw:-22,pitch:48,zoom:1,whole:false,entrance:true}}}}}});
assert.equal(el('entrance').attrs['aria-pressed'],'true');assert(Number(el('stair-count').textContent)>0);
// Potvrzení uloženého stavu mohou přijít ihned, opožděně i v jiném pořadí.
echoMode='deferred';el('play').listeners.click();assert(animation);animation(50);
control('speed','6');el('whole').listeners.click();animation(100);
const progressed=Number(el('time').value);assert(progressed>-.05);
for(const s of pendingStates.splice(0).reverse()){echo(s);assert.equal(el('play').textContent,'Pozastavit');assert.equal(Number(el('time').value),progressed);}
globals({detail:{globals:{theme:'dark'}}});resize();assert(animation);animation(150);assert(Number(el('time').value)>progressed);
el('play').listeners.click();assert.equal(animation,null);const paused=Number(el('time').value);
pendingStates.splice(0).forEach(echo);assert.equal(animation,null);assert.equal(Number(el('time').value),paused);
el('play').listeners.click();pendingStates.splice(0).forEach(echo);assert(animation);animation(50);assert(Number(el('time').value)>paused);
// Nový stav zvenčí se obnoví jednou; další oznámení téhož stavu nevrací čas zpět.
const external={modelContent:{pokladny:'2',vlny:'staggered',odmitani:true,cas_min:40},privateContent:{version:2,speed:'3'}};
echo(external);assert.equal(Number(el('time').value),40);assert.equal(animation,null);
el('play').listeners.click();animation(50);echo(external);assert(Number(el('time').value)>40);assert(animation);
// Přehrání od konce musí znovu začít od začátku příchodů, nikoli obnovit uložený konec.
control('time',Number(el('time').max),'input');echoMode='sync';el('play').listeners.click();
assert(animation);animation(50);assert(Number(el('time').value)>data.arrivalStart&&Number(el('time').value)<data.arrivalStart+1);el('play').listeners.click();
// Skutečný civilní čas, přechod přes zavření za běhu a obnova páteční varianty.
control('day','mon_thu');control('time',230,'input');control('day','friday');
assert(Number(el('time').value)<=Number(el('time').max));assert.equal(lastSaved.modelContent.den,'friday');
control('time',149.99,'input');assert.equal(el('clock').textContent,'13:29:59');
assert(el('phase').textContent.startsWith('Otevřeno'));el('play').listeners.click();animation(50);
assert(el('phase').textContent.startsWith('Zavřeno'));assert(Number(el('time').value)>=150);
const closingState=lastSaved;control('day','mon_thu');
echo({...closingState,privateContent:{version:2,speed:'3'}});assert.equal(el('day').value,'friday');
control('time',0,'input');assert.equal(el('clock').textContent,'11:00:00');
control('day','mon_thu');control('time',240,'input');assert.equal(el('clock').textContent,'15:00:00');
assert(el('phase').textContent.startsWith('Zavřeno'));
// Rozvržení: panel se záložkami (ARIA tabs), sbalení, Esc v překryvu, uložení a zpětně kompatibilní obnova.
{
 const tabIds=['results','scenario','sources'],ui=()=>lastSaved.privateContent.ui,prevented=[];
 const key=k=>el('tabs').listeners.keydown({key:k,preventDefault(){prevented.push(k);}}),selected=()=>tabIds.filter(t=>el('tab-'+t).attrs['aria-selected']==='true');
 globals({detail:{globals:{widgetState:{modelContent:{pokladny:'2',vlny:'staggered',odmitani:true,cas_min:30},privateContent:{version:4,speed:'3',ui:{tab:'results',panel:null}}}}}});
 assert.equal(el('app').attrs['data-mode'],'docked');assert.equal(el('app').attrs['data-panel'],'open','Široký kontejner: panel ve výchozím stavu otevřený');
 assert.equal(el('panel').attrs.role,'complementary');assert.deepEqual(selected(),['results']);assert.equal(el('tabpanel-results').hidden,false);assert.equal(el('tabpanel-scenario').hidden,true);
 el('tab-scenario').listeners.click();assert.deepEqual(selected(),['scenario']);assert.equal(el('tab-scenario').attrs.tabindex,'0');assert.equal(el('tab-results').attrs.tabindex,'-1');
 assert.equal(el('tabpanel-scenario').hidden,false);assert.equal(el('tabpanel-results').hidden,true);assert.equal(el('app').attrs['data-tab'],'scenario');assert.equal(ui().tab,'scenario');
 for(const [k,expected] of [['ArrowRight','sources'],['ArrowRight','results'],['ArrowLeft','sources'],['Home','results'],['End','sources']]){key(k);assert.deepEqual(selected(),[expected],k);}
 prevented.length=0;key('x');assert.deepEqual(selected(),['sources']);assert.equal(prevented.length,0,'Ostatní klávesy se nepřebírají');
 // Ovládání z jiných záložek zůstává funkční: scéna i klíčové výsledky se mění zároveň.
 const meanBefore=el('key-mean').textContent;control('cashiers','4');assert.equal(el('cashier-4').attrs['aria-pressed'],'true');assert.notEqual(el('key-mean').textContent,meanBefore,'Klíčový výsledek se změní i mimo záložku Výsledky');assert.equal(el('key-mean').textContent,el('mean').textContent);
 assert.equal(ui().panel,null,'Nezměněný panel se ukládá jako výchozí');
 el('panel-toggle').listeners.click();assert.equal(el('app').attrs['data-panel'],'closed');assert.equal(el('panel-toggle').attrs['aria-expanded'],'false');assert.equal(ui().panel,false);assert.equal(ui().tab,'sources');
 el('panel-toggle').listeners.click();assert.equal(el('app').attrs['data-panel'],'open');assert.equal(el('panel-toggle').attrs['aria-expanded'],'true');assert.equal(ui().panel,true);
 // Esc zavírá jen překryv; v širokém režimu je panel součást stránky.
 let escaped=0;root.listeners.keydown({key:'Escape',preventDefault(){escaped++;}});assert.equal(escaped,0);assert.equal(el('app').attrs['data-panel'],'open');
 layoutMode='overlay';resize();assert.equal(el('app').attrs['data-mode'],'overlay');assert.equal(el('panel').attrs.role,'dialog');assert.equal(el('panel').attrs['aria-modal'],'false');assert.equal(el('app').attrs['data-panel'],'open','Výslovná volba uživatele zůstává');
 root.listeners.keydown({key:'Enter',preventDefault(){escaped++;}});assert.equal(el('app').attrs['data-panel'],'open');
 root.listeners.keydown({key:'Escape',preventDefault(){escaped++;}});assert.equal(escaped,1);assert.equal(el('app').attrs['data-panel'],'closed');assert.equal(ui().panel,false);
 // Bez uložené volby panelu rozhoduje režim: překryv a telefon začínají sbalené.
 globals({detail:{globals:{widgetState:{modelContent:{pokladny:'2',vlny:'staggered',odmitani:true,cas_min:31},privateContent:{version:4,speed:'3',ui:{tab:'scenario',panel:null}}}}}});
 assert.equal(el('app').attrs['data-panel'],'closed');assert.deepEqual(selected(),['scenario']);
 layoutMode='sheet';resize();assert.equal(el('app').attrs['data-mode'],'sheet');assert.equal(el('panel').attrs.role,'complementary');assert.equal(el('app').attrs['data-panel'],'closed');
 el('panel-toggle').listeners.click();assert.equal(el('app').attrs['data-panel'],'open');assert.equal(el('panel-toggle').attrs['aria-label'],'Sbalit panel');
 layoutMode='docked';resize();assert.equal(el('app').attrs['data-panel'],'open','Návrat do širokého režimu zachová výslovnou volbu');
 // Starší uložení bez `ui` a neplatné hodnoty nic nerozbijí.
 globals({detail:{globals:{widgetState:{modelContent:{pokladny:'2',vlny:'staggered',odmitani:true,cas_min:32},privateContent:{version:3,speed:'3'}}}}});
 assert.deepEqual(selected(),['scenario']);assert.equal(el('app').attrs['data-panel'],'open');
 globals({detail:{globals:{widgetState:{modelContent:{pokladny:'2',vlny:'staggered',odmitani:true,cas_min:33},privateContent:{version:4,speed:'3',ui:{tab:'neexistuje',panel:'ano'}}}}}});
 assert.deepEqual(selected(),['scenario']);assert.equal(el('app').attrs['data-panel'],'open');
 // Obnova uložené záložky a sbaleného panelu.
 globals({detail:{globals:{widgetState:{modelContent:{pokladny:'2',vlny:'staggered',odmitani:true,cas_min:34},privateContent:{version:4,speed:'3',ui:{tab:'sources',panel:false}}}}}});
 assert.deepEqual(selected(),['sources']);assert.equal(el('app').attrs['data-panel'],'closed');assert.equal(el('tabpanel-sources').hidden,false);
 // Bezpečná oblast kamery se předává kreslení: popisky zůstanou ve volné části plátna.
 const camera=M.camera(736,490,{yaw:-22,pitch:48,zoom:1,whole:true,entrance:false,campus:true,shell:false,safe:{top:120,right:300,bottom:0,left:0}});
 const centre=camera.project([-17,0,-3]);assert(centre[0]<736-300&&centre[1]>120,'Obsah se vystředí do volné části: '+centre);
 const plain=M.camera(736,490,{yaw:-22,pitch:48,zoom:1,whole:true,entrance:false,campus:true,shell:false});assert(camera.scale<plain.scale,'Volná část je menší, měřítko se přepočítá');
}
console.log('OK: 2688 stavů UI ve dvou provozních dnech; přehrání, pauza, pokračování a restart; synchronní, opožděná i opakovaná potvrzení stavu; kamera, obnova voleb a rozvržení (panel, záložky, Esc, bezpečná oblast).');

})().catch(error=>{console.error(error);process.exitCode=1;});
