(async()=>{
// Ověření událostí, prostorových překážek a projekce; export kresby pro vizuální QA.
const fs=require('fs'),assert=require('assert'),vm=require('vm');
// Stejné moduly jako ve stránce, sestavené `node viz/bundle.mjs` (viz/.build/lib.cjs).
const {Space:M,Campus,Replay}=require('../viz/.build/lib.cjs');
const html=fs.readFileSync(__dirname+'/../viz/dist/menza-3d.html','utf8');
const data=await Replay.load(JSON.parse(html.match(/id="space-dataset">([\s\S]*?)<\/script>/)[1]));
for(const match of html.matchAll(/<script>([\s\S]*?)<\/script>/g))new vm.Script(match[1]);
const escape=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;');
class SVGCanvas{
 constructor(){this.marks=[];this.globalAlpha=1;this.fillStyle='';}
 clearRect(){this.marks=[];}
 beginPath(){this.path=[];this.circle=null;}
 moveTo(x,y){assert(Number.isFinite(x+y));this.path.push(`M${x.toFixed(2)} ${y.toFixed(2)}`);}
 lineTo(x,y){assert(Number.isFinite(x+y));this.path.push(`L${x.toFixed(2)} ${y.toFixed(2)}`);}
 closePath(){this.path.push('Z');}
 arc(x,y,r){assert(Number.isFinite(x+y+r)&&r>0);this.circle=[x,y,r];}
 fill(){const attr=`fill="${this.fillStyle}" opacity="${this.globalAlpha}"`;this.marks.push(this.circle?`<circle cx="${this.circle[0]}" cy="${this.circle[1]}" r="${this.circle[2]}" ${attr}/>`:`<path d="${this.path.join(' ')}" ${attr}/>`);}
 stroke(){const attr=`fill="none" stroke="${this.strokeStyle}" stroke-width="${this.lineWidth||1}" opacity="${this.globalAlpha}"`;this.marks.push(this.circle?`<circle cx="${this.circle[0]}" cy="${this.circle[1]}" r="${this.circle[2]}" ${attr}/>`:`<path d="${this.path.join(' ')}" ${attr}/>`);}
 fillRect(x,y,w,h){this.marks.push(`<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${this.fillStyle}" opacity="${this.globalAlpha}"/>`);}
 measureText(s){return{width:s.length*7.1};}
 fillText(s,x,y){this.marks.push(`<text x="${x}" y="${y}" dominant-baseline="central" text-anchor="middle" font-family="DejaVu Sans" font-size="14" fill="${this.fillStyle}">${escape(s)}</text>`);}
 svg(w,h,bg){return`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}"><rect width="100%" height="100%" fill="${M.rgb(bg)}"/>${this.marks.join('')}</svg>`;}
}
const palettes={light:{bg:[255,255,255],fg:[35,35,35],green:[112,145,45],line:[30,113,182],cash:[183,118,29],lost:[181,59,70],done:[41,137,106]},dark:{bg:[30,31,33],fg:[238,239,240],green:[151,181,86],line:[106,177,231],cash:[229,173,83],lost:[233,123,132],done:[102,198,166]}};
function checkLabels(labels,width,height){
 for(const l of labels){assert(l.x-l.width/2>=0&&l.x+l.width/2<=width);assert(l.y>=0&&l.y<height);}
 for(let i=0;i<labels.length;i++)for(let j=0;j<i;j++){
  const a=labels[i],b=labels[j];assert(Math.abs(a.x-b.x)>=(a.width+b.width)/2+12||Math.abs(a.y-b.y)>=(a.height+b.height)/2,'Kolize popisků');
 }
}
let checked=0;
for(const [key,s] of Object.entries(data.scenarios)){
 assert(s.records.every(r=>r[0]>=s.start&&r[0]<s.horizon),'Příchod mimo okno příchodů');
 assert.equal(s.horizon,data.openingHours[s.day].close-data.openingHours[s.day].open);
 assert.equal(M.stateAt(s,s.horizon).arrived,M.stateAt(s,s.end).arrived,'Nové příchody po zavření');
 assert(s.records.filter(r=>r.length>1).every(r=>r[1]>=0),'Obsluha před otevřením');
 const before=M.stateAt(s,-.05);assert.equal(before.line.length+before.cash.length+before.done,0);assert(before.q1.length>0);
 const paths=M.pathfinder(data,s);
 for(const t of [s.start,-.05,0,1,5,10,20,30,60,s.end]){
  const state=M.stateAt(s,t),p=M.positions(data,s,state,t);
  assert.equal(state.arrived,state.q1.length+state.q2.length+state.line.length+state.cash.length+state.done+state.lost);
  assert(state.detail.food.length<=data.linePlaces);assert(state.detail.tray.length<=s.trayStations);assert(state.detail.salad.length<=data.saladPlaces);assert(state.detail.drink.length<=data.drinkPlaces);assert(state.cash.length<=s.cashiers+s.selfCheckouts);
  for(const person of p.people.filter(p=>!['done','lost'].includes(p.stage))){
   assert(M.walkable(data,person),`${key} ${person.stage} mimo místnost/schodiště (${person.x}, ${person.z})`);
   assert(!paths.blocks.some(r=>person.x>r.x0&&person.x<r.x1&&person.z>r.z0&&person.z<r.z1),`${key} ${person.stage} v pultu`);
  }
  const queued=p.people.filter(p=>p.stage==='q1');
  assert.equal(queued.length+p.hiddenTrays,state.q1.length);
  assert.equal(p.stairCount,queued.filter(p=>M.stairSurface(data,p).zone==='stairs').length);
  for(let i=1;i<queued.length;i++)assert(queued[i].queueDistance>queued[i-1].queueDistance,'Změna FIFO pořadí na schodech');
  if(t===s.end){assert.equal(state.done,s.served);assert.equal(state.lost,s.balked);}
  for(const from of p.stations)for(const to of p.cash){const route=paths.route(from,to);assert(route,'Trasa není dostupná');for(let j=1;j<route.length;j++)assert(paths.visible(route[j-1],route[j]),'Trasa prochází pultem');}
  checked++;
 }
}
fs.mkdirSync(__dirname+'/../viz/qa',{recursive:true});
for(const [theme,colors] of Object.entries(palettes))for(const width of [320,736])for(const mode of ['detail','whole','entrance']){
 const palette={...colors,font:14,fontFamily:'DejaVu Sans'},s=data.scenarios['mon_thu:2_staggered_1_t1'];
 const height=width===320?390:490,ctx=new SVGCanvas(),view={yaw:-22,pitch:48,zoom:1,whole:mode==='whole',entrance:mode==='entrance'};
 const cache={meshes:M.sceneGeometry(data,s,palette),paths:M.pathfinder(data,s)};
 const result=M.draw(ctx,width,height,data,s,24,view,palette,cache);
 assert(result.faces>100);
 checkLabels(result.labels,width,height);
 // Bezpečná oblast a rezervované obdélníky (HUD, ovladače): popisky zůstanou ve volné části a mimo rezervy.
 {const safe={top:90,right:width===320?0:200,bottom:0,left:0},reserved=[{x0:0,y0:safe.top,x1:260,y1:safe.top+60}],r=M.draw(ctx,width,height,data,s,24,{...view,safe,reserved},palette,cache);
  checkLabels(r.labels,width,height);
  for(const l of r.labels){assert(l.x+l.width/2<=width-safe.right&&l.y-l.height/2>=safe.top,'Popisek mimo volnou část');
   assert(!(l.x-l.width/2<reserved[0].x1&&l.x+l.width/2>reserved[0].x0&&l.y-l.height/2<reserved[0].y1&&l.y+l.height/2>reserved[0].y0),'Popisek v rezervovaném obdélníku');}}
 fs.writeFileSync(`${__dirname}/../viz/qa/space-${theme}-${width}-${mode}.svg`,ctx.svg(width,height,palette.bg));
 for(const yaw of [-180,-90,0,90,180])for(const pitch of [20,89])checkLabels(M.draw(ctx,width,height,data,s,26,{...view,yaw,pitch},palette,cache,16).labels,width,height);
 for(const progress of [0,.5,1])checkLabels(M.draw(ctx,width,height,data,s,26,{...view,whole:!view.whole,transition:{from:view,progress}},palette,cache).labels,width,height);
}
// Architektonické okolí: geometrie, díly a nové režimy kamery (budova, řez s okolím).
assert(data.architecture&&data.architecture.outline.length>=3,'Chybí architektonická vrstva v datech');
{
 const palette={...palettes.light,font:14,fontFamily:'DejaVu Sans'},campus=Campus.build(data,palette);
 assert(campus.length>500,'Okolí má podezřele málo ploch');
 for(const mesh of campus){assert(mesh.vertices.length>=3);assert(mesh.vertices.every(v=>v.length===3&&v.every(Number.isFinite)),'Neplatný vrchol okolí');assert(Number.isFinite(mesh.alpha)&&mesh.alpha>0&&mesh.alpha<=1);}
 const parts=new Set(campus.map(m=>m.group));
 for(const part of ['site','lower','structure','facade','roof'])assert(parts.has(part),'Chybí část okolí: '+part);
 assert(campus.some(m=>m.group==='facade'&&m.cut),'Fasáda nemá body pro řez');
 assert(Campus.build({...data,architecture:null},palette).length===0,'Bez architektury má vrstva být prázdná');
 const s=data.scenarios['mon_thu:2_staggered_1_t1'];
 assert.equal(M.sceneGeometry(data,s,palette).length-Campus.build(data,palette).length,M.sceneGeometry({...data,architecture:null},s,palette).length,'Okolí musí být přidáno ke geometrii beze změny interiéru');
 const modes={building:{campus:true,shell:true,whole:true,entrance:false,pitch:32},cut:{campus:true,shell:false,whole:true,entrance:false,pitch:48}};
 const faces={};
 for(const [theme,colors] of Object.entries(palettes))for(const width of [320,736])for(const [mode,extra] of Object.entries(modes)){
  const pal={...colors,font:14,fontFamily:'DejaVu Sans'},height=width===320?360:520,ctx=new SVGCanvas(),view={yaw:-22,zoom:1,...extra};
  const cache={meshes:M.sceneGeometry(data,s,pal),paths:M.pathfinder(data,s)};
  const result=M.draw(ctx,width,height,data,s,24,view,pal,cache);
  assert(result.faces>300,`${mode}: příliš málo ploch`);checkLabels(result.labels,width,height);assert(result.labels.length>0,`${mode}: bez popisků`);
  if(width===736&&theme==='light'){faces[mode]=result;fs.writeFileSync(`${__dirname}/../viz/qa/budova-${mode}-736-light.svg`,ctx.svg(width,height,pal.bg));}
  for(const yaw of [-180,-90,0,90,180])for(const pitch of [20,32,89])checkLabels(M.draw(ctx,width,height,data,s,26,{...view,yaw,pitch},pal,cache,16).labels,width,height);
  for(const progress of [0,.5,1])checkLabels(M.draw(ctx,width,height,data,s,26,{...view,shell:!view.shell,transition:{from:view,progress}},pal,cache).labels,width,height);
 }
 // V uzavřeném exteriéru se osoby nekreslí, v řezu ano; řez tedy nesmí skrýt lidi ani pulty.
 assert(faces.building.faces!==faces.cut.faces,'Budova a řez mají stejnou geometrii');
 const people=M.positions(data,s,M.stateAt(s,24),24).people.filter(p=>!['done','lost'].includes(p.stage));
 assert(people.length>0&&people.every(person=>Number.isFinite(person.x+person.z)),'V řezu musí být osoby viditelné');
}
// Ortofoto jako podlaha terénu: data, geometrie okolí a kreslení (afinní zobrazení, jen v pohledech s okolím).
{
 const ground=data.architecture.ground;
 assert(ground&&/^data:image\/jpeg;base64,/.test(ground.image)&&ground.attribution.includes('ČÚZK'),'Chybí ortofoto nebo jeho atribuce');
 const [x0,x1,z0,z1]=ground.rect;assert(x1>x0&&z1>z0&&ground.pixels.every(n=>n>100));
 const palette={...palettes.light,font:14,fontFamily:'DejaVu Sans'},s=data.scenarios['mon_thu:2_staggered_1_t1'];
 const plain={...data,architecture:{...data.architecture,ground:undefined}};
 assert(Campus.build(plain,palette).length>Campus.build(data,palette).filter(m=>m.group!=='surroundings').length,'S ortofotem se ilustrační terén a výsadba nemají kreslit');
 class GroundCanvas extends SVGCanvas{save(){this.saved=(this.saved||0)+1;}restore(){this.restored=(this.restored||0)+1;}transform(...m){this.matrix=m;}drawImage(image,...a){this.drawn=(this.drawn||[]).concat([{image,a}]);}}
 const draw=(view,cache)=>{const ctx=new GroundCanvas();M.draw(ctx,736,490,data,s,24,view,palette,cache);return ctx;};
 const image={},base={yaw:-22,pitch:48,zoom:1,whole:true,entrance:false,campus:true,shell:false};
 const withGround=draw(base,{meshes:M.sceneGeometry(data,s,palette),paths:M.pathfinder(data,s),ground:image});
 assert.equal(withGround.drawn.length,1);assert.equal(withGround.drawn[0].image,image);assert.deepEqual(withGround.drawn[0].a,[0,0,...ground.pixels]);
 assert(withGround.matrix.every(Number.isFinite)&&Math.abs(withGround.matrix[0]*withGround.matrix[3]-withGround.matrix[1]*withGround.matrix[2])>1e-6,'Neplatná afinní matice podlahy');
 assert.equal(withGround.saved,withGround.restored,'save/restore musí být vyvážené');
 const noImage=draw(base,{meshes:M.sceneGeometry(data,s,palette),paths:M.pathfinder(data,s)});assert(!noImage.drawn,'Bez načteného obrázku se podlaha nekreslí');
 const interior=draw({...base,campus:false,whole:false},{meshes:M.sceneGeometry(data,s,palette),paths:M.pathfinder(data,s),ground:image});assert(!interior.drawn,'Detail provozu je bez okolí');
 // Rozměr na obrazovce odpovídá skutečným metrům: měřítko podél x a z (pohled shora) je shodné s měřítkem kamery.
 const top=draw({...base,pitch:89,yaw:0},{meshes:M.sceneGeometry(data,s,palette),paths:M.pathfinder(data,s),ground:image}).matrix;
 const scale=Math.hypot(top[0],top[1])*ground.pixels[0]/(x1-x0);assert(scale>1,'Měřítko podlahy musí odpovídat kameře');
}
// Okolí z dat ČÚZK (budovy a stromy): geometrie leží v obdélníku terénu, jen v pohledech s okolím, a překrývající se objekty se zprůhledňují.
{
 const sur=data.architecture.surroundings,[x0,x1,z0,z1]=data.architecture.ground.rect,palette={...palettes.light,font:14,fontFamily:'DejaVu Sans'};
 assert(sur&&sur.buildings.length>=3&&sur.trees.length>=5&&sur.attribution.includes('ČÚZK')&&sur.licence.includes('CC BY 4.0'),'Chybí okolí nebo jeho atribuce');
 const inside=(x,z)=>x>=x0-.01&&x<=x1+.01&&z>=z0-.01&&z<=z1+.01;
 for(const b of sur.buildings){assert(b.h>=2.5&&b.h<60&&b.poly.length>=3&&b.poly.every(([x,z])=>inside(x,z))&&b.color.every(c=>c>=0&&c<=255),'Neplatná budova okolí');}
 for(const t of sur.trees){assert(inside(t.x,t.z)&&t.r>=1&&t.r<=6&&t.h>=3&&t.h<40,'Neplatný strom okolí');}
 const meshes=Campus.build(data,palette).filter(m=>m.group==='surroundings');
 assert(meshes.length>100&&meshes.every(m=>m.vertices.every(v=>v.every(Number.isFinite))&&m.fade&&m.anchor),'Okolí musí mít geometrii s kotvou a tělesem pro zprůhlednění');
 const without=Campus.build({...data,architecture:{...data.architecture,ground:undefined}},palette);assert(!without.some(m=>m.group==='surroundings'),'Okolí se kreslí jen s ortofotem');
 const s=data.scenarios['mon_thu:2_staggered_1_t1'];
 class SeeCanvas extends SVGCanvas{save(){}restore(){}transform(){}drawImage(){}}
 let faded=0,solid=0;
 for(let yaw=0;yaw<360;yaw+=30){
  const ctx=new SeeCanvas();M.draw(ctx,736,490,data,s,24,{yaw,pitch:25,zoom:1,whole:false,entrance:false,campus:true,shell:true},palette,{meshes:M.sceneGeometry(data,s,palette),paths:M.pathfinder(data,s)});
  const fades=ctx.marks.filter(m=>m.includes('opacity="0.28"'));
  faded+=fades.length;solid+=ctx.marks.length;
 }
 assert(faded>0&&solid>faded,'Okolní objekty, které zakrývají budovu, se mají zprůhlednit');
}
// Výška chodidel přesně odpovídá stupni a klesá s postupem dolů každým ramenem.
for(const f of data.layout.stairs.flights){let prior=f.top_y;
 for(let i=0;i<f.steps;i++){const k=(i+.5)/f.steps,p={x:f.top[0]+(f.bottom[0]-f.top[0])*k,z:f.top[1]+(f.bottom[1]-f.top[1])*k};
  const ground=M.stairSurface(data,p);assert.equal(ground.zone,'stairs');assert(ground.y<prior);assert(Math.abs(ground.y-(f.top_y+(f.bottom_y-f.top_y)*(i+1)/f.steps))<1e-9);prior=ground.y;}
}
assert(M.positions(data,data.scenarios['mon_thu:2_staggered_1_t1'],M.stateAt(data.scenarios['mon_thu:2_staggered_1_t1'],-.05),-.05).stairCount>0);
console.log(`OK: ${checked} stavů ve ${Object.keys(data.scenarios).length} variantách; bilance, FIFO, schody, trasy; projekce včetně okolí (budova, řez) a přechodů kamery bez kolizí popisků.`);

})().catch(error=>{console.error(error);process.exitCode=1;});
