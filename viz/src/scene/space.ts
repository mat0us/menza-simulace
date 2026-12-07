/* Prostorová prezentace událostí. Vlastní ortografická kamera a třídění ploch
 * dovolují běh bez WebGL, síťových knihoven a změn statistického modelu. */
import {stateAt as replayStateAt} from '../replay';
import {build as buildCampus} from './campus';

const visual={moveMs:180,pathSpeed:.05,edgeWidth:.55,markerRadius:2.8};
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const lerp=(a,b,k)=>a+(b-a)*k;
const mix=(a,b,k)=>a.map((v,i)=>Math.round(lerp(v,b[i],k)));
const rgb=c=>`rgb(${c.map(Math.round).join(',')})`;
const dist=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z);
const inside=(p,poly)=>{
  let yes=false;
  for(let i=0,j=poly.length-1;i<poly.length;j=i++){
    const [xi,zi]=poly[i],[xj,zj]=poly[j];
    if((zi>p.z)!==(zj>p.z)&&p.x<(xj-xi)*(p.z-zi)/(zj-zi)+xi)yes=!yes;
  }return yes;
};
function stateAt(s,t){
  return replayStateAt(s,t);
}
function stairSurface(data,p){
  for(const f of data.layout.stairs.flights){
    const dx=f.bottom[0]-f.top[0],dz=f.bottom[1]-f.top[1],length=Math.hypot(dx,dz);
    const along=((p.x-f.top[0])*dx+(p.z-f.top[1])*dz)/(length*length);
    const across=Math.abs((p.x-f.top[0])*dz-(p.z-f.top[1])*dx)/length;
    if(along>=0&&along<1&&across<=f.width/2)return{y:lerp(f.top_y,f.bottom_y,(Math.floor(along*f.steps)+1)/f.steps),zone:'stairs'};
  }
  for(const r of data.layout.stairs.landings)if(p.x>=r.x0&&p.x<=r.x1&&p.z>=r.z0&&p.z<=r.z1)return{y:r.y,zone:'landing'};
  return{y:0,zone:'floor'};
}
function queuePath(data){
  let length=0;return data.layout.entrance_queue.path.map(([x,z],i,pts)=>{
    if(i)length+=Math.hypot(x-pts[i-1][0],z-pts[i-1][1]);return{x,z,distance:length};
  });
}
function queuePoint(data,distance){
  const path=queuePath(data);distance=clamp(distance,0,path[path.length-1].distance);
  let i=1;while(i<path.length-1&&path[i].distance<distance)i++;
  const a=path[i-1],b=path[i],k=(distance-a.distance)/(b.distance-a.distance);
  const p={x:lerp(a.x,b.x,k),z:lerp(a.z,b.z,k)};
  return{...p,...stairSurface(data,p),queueDistance:distance};
}
function walkable(data,p){
  return Object.values(data.rooms).some(poly=>inside(p,poly))||stairSurface(data,p).zone!=='floor';
}
function positions(data,s,state,t){
  const people=[];
  const stations=data.layout.fixtures.filter(f=>f.kind==='hot').map(f=>({x:1.6,z:f.z}));
  const trays=Array.from({length:s.trayStations},(_,i)=>({x:-4.9-i*.9,z:i===0?1.3:.1}));
  const desks=checkoutDesks(data,s),cash=desks.map(d=>({x:d.x+1.1,z:d.z}));
  const [limit1,limit2]=data.layout.queue_display_limits;
  const path=queuePath(data),branch=s.trayStations>1?2:0,offset=branch?4:0;
  const capacity=Math.min(limit1,branch*s.trayStations+Math.floor((path[path.length-1].distance-offset)/data.layout.entrance_queue.spacing)+1);
  const add=(id,p,stage)=>people.push({id,...p,stage});
  // Před oddělenými tácy se fronty barevně nerozlišují. V předsíni mají
  // vlastní řazení, schodiště je společný schematický přístupový prostor.
  const trayQueues=trays.map((_,i)=>state.q1.filter(id=>(s.records[id][14]??0)===i));
  const ordered=[];for(let rank=0;ordered.length<state.q1.length;rank++)for(const q of trayQueues)if(q[rank]!==undefined)ordered.push(q[rank]);
  let shared=0;
  ordered.slice(0,capacity).forEach((id,i)=>{
    const tray=s.records[id][14]??0,rank=trayQueues[tray].indexOf(id);
    const p=rank<branch?{x:trays[tray].x,z:trays[tray].z+.65+rank*.42,y:0,zone:'floor'}:queuePoint(data,offset+shared++*data.layout.entrance_queue.spacing);
    add(id,{...p,queueDistance:i*data.layout.entrance_queue.spacing},'q1');
  });
  state.q2.slice(0,limit2).forEach((id,i)=>{const row=Math.floor(i/2),col=i%2;add(id,{x:-2.4+col*.60,z:-2.0+row*.43},'q2');});
  state.detail.tray.forEach(id=>add(id,trays[s.records[id][14]],'tray'));
  state.detail.food.forEach(id=>add(id,stations[s.records[id][6]],'food'));
  let hiddenInside=0;
  stations.forEach((p,index)=>{
    const q=state.detail.foodq.filter(id=>s.records[id][6]===index);hiddenInside+=Math.max(0,q.length-4);
    q.slice(0,4).forEach((id,i)=>add(id,{x:1.05,z:p.z+.35+i*.42},'foodq'));
  });
  state.detail.salad.forEach(id=>add(id,{x:-1.45,z:-5},'salad'));
  state.detail.drink.forEach(id=>add(id,{x:-.7,z:2.25},'drink'));
  state.detail.saladq.slice(0,5).forEach((id,i)=>add(id,{x:-1.45,z:-4.5+i*.4},'saladq'));
  state.detail.drinkq.slice(0,3).forEach((id,i)=>add(id,{x:-.15+i*.45,z:2.25},'drinkq'));
  hiddenInside+=Math.max(0,state.detail.saladq.length-5)+Math.max(0,state.detail.drinkq.length-3);
  state.cash.forEach(id=>add(id,cash[s.records[id][5]],'cash'));
  state.leaving.slice(-12).forEach(id=>{const k=clamp((t-s.records[id][4])/1.2,0,1);add(id,{x:lerp(-5,-10,k),z:-6.4+(id%3-1)*.3},'done');});
  state.rejected.slice(-12).forEach(id=>{const k=clamp((t-s.records[id][0])/.8,0,1);add(id,{x:lerp(-6,-10,k),z:4},'lost');});
  return{people,stations,trays,cash,stairCount:people.filter(p=>p.stage==='q1'&&p.zone==='stairs').length,hiddenTrays:Math.max(0,state.q1.length-capacity),hiddenLine:Math.max(0,state.q1.length-capacity)+hiddenInside,hiddenCash:Math.max(0,state.q2.length-limit2)};
}
function checkoutDesks(data,s,includeClosed=false){
  // Dvě doložené polohy; další pracoviště jsou explicitní experimentální návrh.
  return [...data.layout.checkout_desks,...data.layout.hypothetical_desks].slice(0,Math.max(includeClosed?data.layout.plan_cashiers:0,s.cashiers+s.selfCheckouts));
}
function extraTrayDesks(s){return Array.from({length:s.trayStations-1},(_,i)=>({kind:'tray',x:-5.8-i*.9,z:-.7,w:.55,d:.55,h:.85}));}
function obstacles(data,s){return [...data.layout.fixtures,...extraTrayDesks(s),...checkoutDesks(data,s,true)].map(d=>({x0:d.x-d.w/2-.24,x1:d.x+d.w/2+.24,z0:d.z-d.d/2-.24,z1:d.z+d.d/2+.24}));}
function pathfinder(data,s){
  const blocks=obstacles(data,s);
  const contains=(p,r)=>p.x>r.x0+1e-5&&p.x<r.x1-1e-5&&p.z>r.z0+1e-5&&p.z<r.z1-1e-5;
  const visible=(a,b)=>!blocks.some(r=>{
    let lo=0,hi=1;
    for(const [v,d,min,max] of [[a.x,b.x-a.x,r.x0+1e-5,r.x1-1e-5],[a.z,b.z-a.z,r.z0+1e-5,r.z1-1e-5]]){
      if(Math.abs(d)<1e-10){if(v<=min||v>=max)return false;}
      else{const t1=(min-v)/d,t2=(max-v)/d;lo=Math.max(lo,Math.min(t1,t2));hi=Math.min(hi,Math.max(t1,t2));}
    }return hi>lo&&hi>0&&lo<1;
  });
  const vertices=blocks.flatMap(r=>[{x:r.x0,z:r.z0},{x:r.x0,z:r.z1},{x:r.x1,z:r.z0},{x:r.x1,z:r.z1}]).filter(p=>!blocks.some(r=>contains(p,r))&&(inside(p,data.rooms.food_serving)||inside(p,data.rooms.dining_room)));
  const base=vertices.map((a,i)=>vertices.flatMap((b,j)=>i!==j&&visible(a,b)?[[j,dist(a,b)]]:[]));
  const route=(a,b)=>{
    if(visible(a,b))return[a,b];
    const nodes=[...vertices,a,b],start=nodes.length-2,end=start+1;
    const links=base.map(v=>v.slice());links.push([],[]);
    for(const k of [start,end])for(let i=0;i<k;i++)if(visible(nodes[k],nodes[i])){const d=dist(nodes[k],nodes[i]);links[k].push([i,d]);links[i].push([k,d]);}
    const costs=nodes.map(()=>Infinity),prev=nodes.map(()=>-1),seen=new Set();costs[start]=0;
    while(seen.size<nodes.length){let at=-1;for(let i=0;i<nodes.length;i++)if(!seen.has(i)&&(at<0||costs[i]<costs[at]))at=i;
      if(at<0||!Number.isFinite(costs[at]))return null;if(at===end)break;seen.add(at);
      for(const [j,d] of links[at])if(costs[at]+d<costs[j]){costs[j]=costs[at]+d;prev[j]=at;}
    }
    const result=[];for(let at=end;at>=0;at=prev[at]){result.unshift(nodes[at]);if(at===start)break;}return result;
  };
  return{route,visible,blocks};
}
function camera(width,height,view){
  if(view.transition){
    const {transition,...endView}=view,a=camera(width,height,transition.from),b=camera(width,height,endView),k=transition.progress;
    return{scale:lerp(a.scale,b.scale,k),raw:p=>a.raw(p).map((v,i)=>lerp(v,b.raw(p)[i],k)),project:p=>a.project(p).map((v,i)=>lerp(v,b.project(p)[i],k))};
  }
  const angle=view.yaw*Math.PI/180,elev=view.pitch*Math.PI/180,ca=Math.cos(angle),sa=Math.sin(angle),ce=Math.cos(elev),se=Math.sin(elev);
  const whole=view.whole,entrance=view.entrance&&!whole;
  // Obal sledovaného obsahu ve světových souřadnicích; osa otáčení je jeho střed.
  const focus=entrance?[-23.5,-5,3.6,13.8]:view.campus?[-40,29,-28,21]:whole?[-31,5.5,-19,12]:[-6.9,4.9,-10.8,4];
  const world=[];
  for(const x of [focus[0],focus[1]])for(const z of [focus[2],focus[3]])world.push([x,entrance?-3.2:view.campus?-3.5:0,z]);
  if(view.campus&&!entrance)world.push([-12,3.8,-4]);
  if(entrance){for(const p of [[-20.5,-3.6,6.2],[-12.5,-3.6,6.2],[-9.85,2.4,7.4],[-5.3,1.7,.25],[-21.8,1,10.9]])world.push(p);}
  else for(const p of [[4.7,2,-10],[-5,2,-6],[1.6,1.8,2],[-24,2.7,-14]])if(whole||p[0]>-7)world.push(p);
  const cx=(Math.min(...world.map(p=>p[0]))+Math.max(...world.map(p=>p[0])))/2,cz=(Math.min(...world.map(p=>p[2]))+Math.max(...world.map(p=>p[2])))/2;
  const raw=([x,y,z])=>{x-=cx;z-=cz;const f=x*sa+z*ca;return[x*ca-z*sa,f*se-y*ce,f*ce+y*se];};
  // Rozměry obalu nesmí záviset na natočení: jinak by se měřítko a vystředění při tažení myší měnily
  // a scéna by „dýchala“. Vodorovně proto platí poloměr kolem osy, svisle jen sklon kamery.
  let radius=0,lowY=Infinity,highY=-Infinity;
  for(const p of world){radius=Math.max(radius,Math.hypot(p[0]-cx,p[2]-cz));lowY=Math.min(lowY,p[1]);highY=Math.max(highY,p[1]);}
  radius*=.92;
  const loX=-radius,hiX=radius,loY=-radius*se-highY*ce,hiY=radius*se-lowY*ce;
  // Bezpečná oblast: okraje, které zabírají panely a HUD. Obsah se vystředí do zbylé volné části plátna.
  const safe=view.safe||{},sl=safe.left||0,st=safe.top||0,fw=Math.max(80,width-sl-(safe.right||0)),fh=Math.max(80,height-st-(safe.bottom||0));
  const margin=fw<450?18:28,scale=Math.min((fw-margin*2)/(hiX-loX),(fh-40)/(hiY-loY))*view.zoom;
  const ox=sl+fw/2-(loX+hiX)/2*scale+(view.panX||0),oy=st+fh/2-(loY+hiY)/2*scale+(view.panY||0);
  return{scale,raw,project:p=>{const q=raw(p);return[ox+q[0]*scale,oy+q[1]*scale,q[2]];}};
}
function sceneGeometry(data,s,palette){
  const meshes=[];let group;
  const add=(vertices,color,alpha=1,layer=0,edge=false)=>meshes.push({vertices,color,alpha,layer,edge,group});
  const prism=(poly,y,h,color,layer=0)=>{
    add(poly.map(([x,z])=>[x,y+h,z]),mix(color,palette.bg,.08),1,layer,true);
    for(let i=0;i<poly.length;i++){
      const a=poly[i],b=poly[(i+1)%poly.length];
      const shade=.12+.22*(.5+.5*Math.sin(Math.atan2(b[1]-a[1],b[0]-a[0])));
      add([[a[0],y,a[1]],[b[0],y,b[1]],[b[0],y+h,b[1]],[a[0],y+h,a[1]]],mix(color,palette.fg,shade),1,layer);
    }
  };
  const box=(x,z,w,d,y,h,color)=>prism([[x-w/2,z-d/2],[x+w/2,z-d/2],[x+w/2,z+d/2],[x-w/2,z+d/2]],y,h,color);
  const cylinder=(x,z,r,y,h,color,n=8)=>prism(Array.from({length:n},(_,i)=>[x+r*Math.cos(i/n*Math.PI*2),z+r*Math.sin(i/n*Math.PI*2)]),y,h,color);
  const stone=mix(palette.bg,palette.fg,.22),metal=mix(palette.bg,palette.fg,.33),leg=mix(palette.bg,palette.fg,.64);
  // Obrysy místností z mapy; polohy zařízení přibližně zarovnány dle výkresu 101.
  prism(data.rooms.dining_room,-.3,.3,mix(palette.bg,palette.fg,.2),-1);
  prism(data.rooms.food_serving,-.3,.3,mix(palette.bg,palette.fg,.26),-1);
  prism(data.rooms.entry_lobby,-.2,.2,mix(palette.bg,palette.fg,.3),-1);
  // Schodiště u vstupu je celé venkovní: obrys z mapy, rozdělení ramen a výšky ilustrační.
  group='stairs';
  const stairs=data.layout.stairs;
  const rail=(a,b)=>{
    const dx=b[0]-a[0],dz=b[2]-a[2],length=Math.hypot(dx,dz),sx=-dz/length*.035,sz=dx/length*.035;
    const q=[[a[0]+sx,a[1]-.035,a[2]+sz],[b[0]+sx,b[1]-.035,b[2]+sz],[b[0]-sx,b[1]-.035,b[2]-sz],[a[0]-sx,a[1]-.035,a[2]-sz]];
    add(q.map(p=>[p[0],p[1]+.07,p[2]]),leg);
    for(let j=0;j<4;j++){const u=q[j],v=q[(j+1)%4];add([u,v,[v[0],v[1]+.07,v[2]],[u[0],u[1]+.07,u[2]]],leg);}
  };
  for(const r of stairs.landings)box((r.x0+r.x1)/2,(r.z0+r.z1)/2,r.x1-r.x0,r.z1-r.z0,r.y-stairs.slab_thickness,stairs.slab_thickness,stone);
  for(const f of stairs.flights){
    const dx=f.bottom[0]-f.top[0],dz=f.bottom[1]-f.top[1],length=Math.hypot(dx,dz),ux=dx/length,uz=dz/length;
    for(let i=0;i<f.steps;i++){
      const y=lerp(f.top_y,f.bottom_y,(i+1)/f.steps),x=f.top[0]+dx*(i+.5)/f.steps,z=f.top[1]+dz*(i+.5)/f.steps;
      box(x,z,Math.abs(ux)*length/f.steps+Math.abs(uz)*f.width,Math.abs(uz)*length/f.steps+Math.abs(ux)*f.width,f.bottom_y-stairs.slab_thickness,y-f.bottom_y+stairs.slab_thickness,mix(stone,palette.fg,i%2?.025:0));
      if(i%3===0||i===f.steps-1)for(const side of [-1,1])cylinder(x-uz*side*(f.width/2-.06),z+ux*side*(f.width/2-.06),.028,y,stairs.rail_height,leg,5);
    }
    for(const side of [-1,1]){const ox=-uz*side*(f.width/2-.06),oz=ux*side*(f.width/2-.06);rail([f.top[0]+ox,f.top_y+stairs.rail_height,f.top[1]+oz],[f.bottom[0]+ox,f.bottom_y+stairs.rail_height,f.bottom[1]+oz]);}
  }
  // Vstup v mapě 479990; zjednodušený otevřený portál do předsíně.
  for(const x of [-10.66,-9.04])box(x,7.4,.09,.12,0,2.25,metal);
  box(-9.85,7.4,1.7,.12,2.25,.10,metal);
  group='interiorGlass';
  // Prosklená křivá fasáda: pouze část obvodu jídelny, bez střechy (v pohledech s okolím ji kreslí vrstva okolí).
  const dining=data.rooms.dining_room;
  for(let i=0;i<dining.length-1;i++){
    const a=dining[i],b=dining[i+1];if(a[0]>-20||b[0]>-20)continue;
    add([[a[0],.1,a[1]],[b[0],.1,b[1]],[b[0],2.65,b[1]],[a[0],2.65,a[1]]],mix(palette.bg,palette.line,.17),.42);
    if(i%3===0)cylinder(a[0],a[1],.045,0,2.75,metal,5);
  }
  group=undefined;
  // Nízký řez stěnou na straně kuchyně ponechává výdej viditelný.
  box(4.8,-3.5,.16,15.4,0,.8,stone);
  for(const d of [...data.layout.fixtures,...checkoutDesks(data,s,true)])add([[d.x-d.w/2-.12,.01,d.z-d.d/2-.12],[d.x+d.w/2+.12,.01,d.z-d.d/2-.12],[d.x+d.w/2+.12,.01,d.z+d.d/2+.12],[d.x-d.w/2-.12,.01,d.z+d.d/2+.12]],palette.fg,.10,-.8);
  for(const d of [...data.layout.fixtures,...extraTrayDesks(s)]){
    box(d.x,d.z,d.w,d.d,0,d.h,palette.green);
    box(d.x,d.z,d.w+.07,d.d+.07,d.h,.08,metal);
    if(['hot','salad','dessert','grill'].includes(d.kind)){
      const horizontal=d.w>d.d,count=d.kind==='hot'?3:d.kind==='salad'?7:d.kind==='grill'?8:3;
      for(let j=0;j<count;j++){
        const x=d.x+(horizontal?(j-(count-1)/2)*d.w/(count+.4):0),z=d.z+(!horizontal?(j-(count-1)/2)*d.d/(count+.4):0);
        const w=horizontal?d.w/(count+.8):d.w*.76,depth=horizontal?d.d*.7:d.d/(count+.8);
        box(x,z,w,depth,d.h+.085,.025,mix(palette.bg,palette.fg,.34));
        box(x,z,w*.8,depth*.8,d.h+.112,.012,mix(palette.bg,palette.green,.58));
      }
      for(const dz of [-d.d*.43,d.d*.43])box(d.x+d.w*.37,d.z+dz,.04,.04,d.h+.08,.57,leg);
      add([[d.x-d.w/2,d.h+.65,d.z-d.d/2],[d.x+d.w/2,d.h+.65,d.z-d.d/2],[d.x+d.w/2,d.h+.65,d.z+d.d/2],[d.x-d.w/2,d.h+.65,d.z+d.d/2]],mix(palette.bg,palette.line,.15),.4);
    }
    if(d.kind==='drink')for(const dx of [-.75,0,.75])box(d.x+dx,d.z,.4,.4,d.h+.08,.65,metal);
    if(d.kind==='tray')for(let j=0;j<5;j++)box(d.x,d.z,Math.min(.55,d.w),Math.min(1.1,d.d),d.h+.08+j*.055,.035,metal);
    if(d.kind==='fridge')box(d.x+d.w/2+.01,d.z,.02,d.d*.87,.2,d.h*.8,mix(palette.bg,palette.line,.25));
  }
  checkoutDesks(data,s,true).forEach((d,i)=>{
    const {x,z,w,d:depth,h}=d,color=i<2&&i<s.cashiers+s.selfCheckouts?palette.green:mix(palette.bg,palette.fg,.24);
    box(x,z,w,depth,0,h,color);box(x,z,w+.05,depth+.05,h,.09,metal);
    box(x-.18,z,.07,.12,h+.09,.35,leg);
    box(x-.18,z,.055,.38,h+.38,.24,mix(palette.bg,palette.fg,.70));
    box(x+.4,z,.42,.42,h+.10,.06,metal);
    if(i>=s.cashiers&&i<s.cashiers+s.selfCheckouts)box(x+.42,z,.05,.32,h+.25,.3,palette.cash);
  });
  // Stoly v navazující jídelně, mimo ilustrační fronty.
  for(const x of [-24,-19,-14])for(const z of [-12,-7,-2]){
    if(!inside({x:x-1.5,z:z-1.3},dining))continue;
    box(x,z,1.8,1.3,.78,.09,mix(palette.bg,palette.fg,.05));
    for(const dx of [-.65,.65])for(const dz of [-.42,.42])box(x+dx,z+dz,.06,.06,0,.78,leg);
    for(const dx of [-.55,.55])for(const dz of [-1.02,1.02]){
      const chair=(dx+dz)>0?palette.green:palette.cash;
      box(x+dx,z+dz,.48,.44,.43,.055,mix(palette.bg,chair,.7));
      box(x+dx,z+dz+(dz>0?.2:-.2),.48,.045,.46,.38,mix(palette.bg,chair,.7));
      for(const a of [-.17,.17])box(x+dx+a,z+dz,.035,.035,0,.43,leg);
    }
  }
  // Nosné sloupy jsou pouze vizuální orientační prvky v jídelně.
  cylinder(-12,-13.5,.24,0,2.6,stone,12);cylinder(-24,-4.5,.24,0,2.6,stone,12);
  return meshes.concat(buildCampus(data,palette));
}
// Ortofoto je vodorovná plocha, ortografická kamera ji tedy mapuje afinně: stačí tři rohy a jedno drawImage.
function drawGround(ctx,cam,data,palette,cache,view){
  const g=data.architecture?.ground,image=cache.ground;
  if(!g||!image||!view.campus)return;
  const [x0,x1,z0,z1]=g.rect,y=-data.architecture.floorHeight-.06,[w,h]=g.pixels;
  const a=cam.project([x0,y,z0]),b=cam.project([x1,y,z0]),c=cam.project([x0,y,z1]),d=cam.project([x1,y,z1]);
  ctx.save();ctx.imageSmoothingQuality='high';
  ctx.transform((b[0]-a[0])/w,(b[1]-a[1])/w,(c[0]-a[0])/h,(c[1]-a[1])/h,a[0],a[1]);
  ctx.drawImage(image,0,0,w,h);
  ctx.restore();
  // Fotografie je jasná i v tmavém motivu; překryv barvou scény ji tlumí, aby nepřebíjela provoz.
  const dark=(palette.bg[0]+palette.bg[1]+palette.bg[2])/3<128;
  ctx.globalAlpha=dark?.5:.14;ctx.fillStyle=rgb(palette.bg);
  ctx.beginPath();ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);ctx.lineTo(d[0],d[1]);ctx.lineTo(c[0],c[1]);ctx.closePath();ctx.fill();
  ctx.globalAlpha=1;
}
function draw(ctx,width,height,data,s,t,view,palette,cache,dt=0){
  const cam=camera(width,height,view),state=stateAt(s,t),placement=positions(data,s,state,t);
  ctx.clearRect(0,0,width,height);
  drawGround(ctx,cam,data,palette,cache,view);
  const faces=[],labels=[];
  const face=(vertices,color,alpha=1,layer=0,edge=false)=>{
    const points=vertices.map(cam.project),depth=points.reduce((n,p)=>n+p[2],0)/points.length;
    faces.push({points,color,alpha,depth,layer,edge});
  };
  const centerDepth=cam.raw([-6,0,-3])[2];
  // Paprsek od předmětu ke kameře: vodorovně míří k (sin yaw, cos yaw), svisle stoupá s tg sklonu.
  // Předmět je skrytý, pokud paprsek vstoupí do půdorysu budovy ještě pod horní hranou desky patra.
  const outline=data.architecture?.outline,slabTop=.05,groundY=-data.architecture?.floorHeight-.06,rayX=Math.sin(view.yaw*Math.PI/180),rayZ=Math.cos(view.yaw*Math.PI/180),rise=Math.tan(view.pitch*Math.PI/180),hidden=new Map();
  const insideOutline=(x,z)=>{let c=false;for(let i=0,j=outline.length-1;i<outline.length;j=i++){const a=outline[i],b=outline[j];if((a[1]>z)!==(b[1]>z)&&x<(b[0]-a[0])*(z-a[1])/(b[1]-a[1])+a[0])c=!c;}return c;};
  const hiddenBehindBuilding=anchor=>{
    let result=hidden.get(anchor);
    if(result===undefined){result=false;
      if(outline)for(let d=0;groundY+d*rise<=slabTop&&d<90;d+=.75)if(insideOutline(anchor[0]+d*rayX,anchor[1]+d*rayZ)){result=true;break;}
      hidden.set(anchor,result);}
    return result;
  };
  // Okolní objekt (budova, strom) blíž ke kameře než X, který ji na obrazovce překrývá, se zprůhlední, aby budova zůstala čitelná.
  const box=points=>{const p=points.map(v=>cam.project(v));return[Math.min(...p.map(v=>v[0])),Math.max(...p.map(v=>v[0])),Math.min(...p.map(v=>v[1])),Math.max(...p.map(v=>v[1]))];};
  const shell=outline&&[...outline.map(([x,z])=>[x,groundY,z]),...outline.map(([x,z])=>[x,data.architecture.upperHeight,z])];
  let shellBox=null;const ghosts=new Map();
  const ghosted=fade=>{
    let result=ghosts.get(fade);
    if(result===undefined){result=false;
      if(shell&&cam.raw([fade.c[0],0,fade.c[1]])[2]>centerDepth){
        shellBox=shellBox||box(shell);const b=box(fade.pts);
        result=b[0]<shellBox[1]&&b[1]>shellBox[0]&&b[2]<shellBox[3]&&b[3]>shellBox[2];}
      ghosts.set(fade,result);}
    return result;
  };
  for(const mesh of cache.meshes){
    const g=mesh.group;
    if(g==='stairs'){}                                 // venkovní schodiště je vidět vždy
    else if(g==='interiorGlass'){if(view.campus)continue;}
    else if(g){if(!view.campus)continue;}              // vrstva okolí jen v pohledech s okolím
    else if(view.campus&&view.shell)continue;          // interiér při zavřené budově
    if(g==='roof'&&!view.shell)continue;
    if(g==='facade'&&!view.shell&&cam.raw([mesh.cut[0],0,mesh.cut[1]])[2]>centerDepth-4)continue;
    // Samostatné předměty v okolí (stromy, lavičky, lampy) za budovou musí být pod její podlahou a deskou;
    // vrstva 0 by je kreslila navrch. Zda je budova mezi předmětem a kamerou, ověří paprsek.
    const ghost=mesh.fade&&ghosted(mesh.fade);
    const behind=!ghost&&mesh.anchor&&mesh.layer===0&&hiddenBehindBuilding(mesh.anchor);
    face(mesh.vertices,mesh.color,ghost?mesh.alpha*.28:mesh.alpha,behind?-2.5:mesh.layer,mesh.edge);
  }
  const length=queuePath(data).at(-1).distance;
  for(let d=2;d<length-1;d+=4.5){const a=queuePoint(data,d),b=queuePoint(data,d-.5),dx=b.x-a.x,dz=b.z-a.z,n=Math.hypot(dx,dz),ux=dx/n,uz=dz/n,cx=a.x-uz*.43,cz=a.z+ux*.43;
    face([[cx+ux*.24,a.y+.035,cz+uz*.24],[cx-ux*.17-uz*.14,a.y+.035,cz-uz*.17+ux*.14],[cx-ux*.17+uz*.14,a.y+.035,cz-uz*.17-ux*.14]],mix(palette.bg,palette.fg,.65),1,a.y===0?-.6:0);
  }
  const old=cache.people||new Map(),newPeople=new Map();
  const mixPoint=(a,b,k)=>({x:lerp(a.x,b.x,k),z:lerp(a.z,b.z,k)});
  const route=(a,b)=>{
    if(a.stage==='q1'&&b.stage!=='q1'&&Number.isFinite(a.queueDistance)){
      const path=queuePath(data),back=path.filter(p=>p.distance<a.queueDistance).reverse();
      const tail=cache.paths.route(path[0],b);return tail?[a,...back,...tail.slice(1)]:null;
    }return cache.paths.route(a,b);
  };
  for(const person of view.campus&&view.shell?[]:placement.people){
    let p={...person};const prev=old.get(p.id);
    if(dt>0&&prev&&prev.stage==='q1'&&p.stage==='q1'&&s.trayStations===1){
      p={...p,...queuePoint(data,lerp(prev.queueDistance,p.queueDistance,clamp(dt/visual.moveMs,0,1)))};
    }else if(dt>0&&prev){
      let points=prev.stage!==p.stage?route(prev,p):(prev.route||null);
      if(points&&points.length>1){
        points=points.map(q=>({...q}));points[points.length-1]=p;
        let current={x:prev.x,z:prev.z},remaining=dt*visual.pathSpeed;
        while(points.length>1&&remaining>0){const target=points[1],length=dist(current,target);if(length<=remaining){current=target;remaining-=length;points.shift();}else{current=mixPoint(current,target,remaining/length);remaining=0;}}
        p={...p,...current,route:points.length>1?points:null};
      }else if(cache.paths.visible(prev,p))p={...p,...mixPoint(prev,p,clamp(dt/visual.moveMs,0,1))};
    }
    p.y=stairSurface(data,p).y;newPeople.set(p.id,p);
    const color=['q2','cash'].includes(p.stage)?palette.cash:p.stage==='lost'?palette.lost:p.stage==='done'?palette.done:palette.line;
    const cx=p.x,cz=p.z,py=p.y;
    // Měkký půdorysný stín v souřadnicích místnosti.
    face(Array.from({length:10},(_,i)=>[cx+.24*Math.cos(i/10*Math.PI*2),py+.015,cz+.19*Math.sin(i/10*Math.PI*2)]),palette.fg,.10,py===0?-.5:0);
    const torso=[];
    for(let i=0;i<8;i++){
      const a=i*Math.PI/4,b=(i+1)*Math.PI/4;
      torso.push([cx+.20*Math.cos(a),py+.57,cz+.15*Math.sin(a)]);
      face([[cx+.20*Math.cos(a),py+.57,cz+.15*Math.sin(a)],[cx+.20*Math.cos(b),py+.57,cz+.15*Math.sin(b)],[cx+.22*Math.cos(b),py+1.19,cz+.17*Math.sin(b)],[cx+.22*Math.cos(a),py+1.19,cz+.17*Math.sin(a)]],mix(color,palette.fg,.06+.08*(.5+.5*Math.sin(a))));
    }
    face(torso.map(v=>[v[0],py+1.19,v[2]]),color);
    for(const dx of [-.11,.11]){
      const a=cx+dx;face([[a-.065,py+.06,cz-.06],[a+.065,py+.06,cz-.06],[a+.065,py+.62,cz-.06],[a-.065,py+.62,cz-.06]],mix(palette.bg,palette.fg,.60));
      face([[a+.065,py+.06,cz-.06],[a+.065,py+.06,cz+.08],[a+.065,py+.62,cz+.08],[a+.065,py+.62,cz-.06]],mix(palette.bg,palette.fg,.70));
    }
    const head=cam.project([cx,py+1.43,cz]);faces.push({circle:head,radius:Math.max(visual.markerRadius,cam.scale*.22),color,shape:["q2","cash"].includes(p.stage)?"square":p.stage==="lost"?"triangle":p.stage==="done"?"diamond":"circle",active:["tray","food","salad","drink","cash"].includes(p.stage),depth:head[2],alpha:1,layer:0});
    if(!['q1','tray','lost'].includes(p.stage))face([[cx-.23,py+.95,cz-.36],[cx+.23,py+.95,cz-.36],[cx+.23,py+.95,cz-.08],[cx-.23,py+.95,cz-.08]],mix(palette.bg,palette.fg,.10));
  }
  cache.people=newPeople;
  faces.sort((a,b)=>a.layer-b.layer||a.depth-b.depth);
  for(const f of faces){
    ctx.globalAlpha=f.alpha;ctx.fillStyle=rgb(f.color);ctx.beginPath();
    if(f.circle){const [x,y]=f.circle,r=f.radius;
      if(f.shape==='circle')ctx.arc(x,y,r,0,Math.PI*2);
      else{const points=f.shape==='square'?[[x-r,y-r],[x+r,y-r],[x+r,y+r],[x-r,y+r]]:f.shape==='triangle'?[[x,y-r*1.2],[x+r,y+r],[x-r,y+r]]:[[x,y-r*1.3],[x+r,y],[x,y+r*1.3],[x-r,y]];points.forEach((p,i)=>i?ctx.lineTo(...p):ctx.moveTo(...p));ctx.closePath();}
    }
    else{f.points.forEach((p,i)=>i?ctx.lineTo(p[0],p[1]):ctx.moveTo(p[0],p[1]));ctx.closePath();}
    ctx.fill();
    if(f.edge){ctx.strokeStyle=rgb(mix(palette.bg,palette.fg,.55));ctx.lineWidth=visual.edgeWidth;ctx.stroke();}
    if(f.active){ctx.fillStyle=rgb(palette.bg);ctx.beginPath();ctx.arc(f.circle[0],f.circle[1],Math.max(1,f.radius*.43),0,Math.PI*2);ctx.fill();}
  }
  ctx.globalAlpha=1;
  // Popisky mají pevnou velikost, vodítko a úplnou kontrolu kolizí obdélníků.
  const anchors=view.campus&&view.shell?[
    {p:[-17,3.5,-8],value:'X · menza v patře'},{p:[-13.3,-2,10],value:'Vstup a schodiště'},{p:[-20,-2,-4],value:'Prosklené přízemí'}
  ]:view.whole?[
    {p:[-18,.2,-12],value:'Jídelna'},{p:[2,1.8,-5],value:'Výdej'},{p:[-16,-1.2,8.7],value:`Schody · ${placement.stairCount} čeká`}
  ]:view.entrance?[
    {p:[-16,-1.2,8.7],value:`Schody · ${placement.stairCount} čeká`},
    {p:[-9.85,.3,7.4],value:'Vstup'},
    {p:[-5.3,.5,.25],value:`Tácy ${s.trayStations}× · čeká ${state.q1.length}`}
  ]:[
    {p:[-5.5,1,-5],value:`Pokladny · ${state.cash.length}/${placement.cash.length}`},
    {p:[1.6,1.4,-7.8],value:`5 jídel · čeká ${state.detail.foodq.length}`},
    {p:[-2.1,.6,-.5],value:`K platbě · ${state.q2.length}`},
    {p:[-.4,1,-5],value:`Saláty · čeká ${state.detail.saladq.length}`},{p:[-5,1,1.3],value:`Tácy ${s.trayStations}×`},{p:[-.7,1,3.15],value:`Pití · čeká ${state.detail.drinkq.length}`}
  ];
  ctx.font=`500 ${palette.font}px ${palette.fontFamily}`;ctx.textAlign='center';ctx.textBaseline='middle';
  // Popisky zůstávají ve volné části plátna a nezasahují do rezervovaných obdélníků (HUD, legenda, ovladače).
  const safe=view.safe||{},reserved=view.reserved||[],area={x0:safe.left||0,x1:width-(safe.right||0),y0:safe.top||0,y1:height-(safe.bottom||0)};
  for(const anchor of anchors){
    if(width<440&&labels.length>=3)continue;
    const p=cam.project(anchor.p),size=ctx.measureText(anchor.value).width,halfH=13,padding=6;
    const candidates=[];
    for(const dy of [-36,36,-66,66,-96,96])for(const dx of [0,-48,48]){
      const x=clamp(p[0]+dx,area.x0+size/2+padding,area.x1-size/2-padding),y=clamp(p[1]+dy,area.y0+halfH+padding,area.y1-halfH-padding);
      const collision=labels.some(q=>Math.abs(q.x-x)<(q.width+size)/2+14&&Math.abs(q.y-y)<halfH*2+8)
        ||reserved.some(q=>x-size/2-padding<q.x1&&x+size/2+padding>q.x0&&y-halfH<q.y1&&y+halfH>q.y0);
      if(!collision)candidates.push({x,y,score:Math.hypot(x-p[0],y-p[1])});
    }
    candidates.sort((a,b)=>a.score-b.score);if(!candidates.length)continue;
    const {x,y}=candidates[0],ax=clamp(p[0],4,width-4),ay=clamp(p[1],4,height-4);
    ctx.strokeStyle=rgb(mix(palette.bg,palette.fg,.62));ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(ax,ay);ctx.lineTo(x,y+(p[1]>y?halfH:-halfH));ctx.stroke();
    ctx.fillStyle=rgb(palette.fg);ctx.beginPath();ctx.arc(ax,ay,2,0,Math.PI*2);ctx.fill();
    ctx.globalAlpha=.96;ctx.fillStyle=rgb(palette.bg);ctx.fillRect(x-size/2-padding,y-halfH,size+padding*2,halfH*2);ctx.globalAlpha=1;
    ctx.fillStyle=rgb(palette.fg);ctx.fillText(anchor.value,x,y);labels.push({x,y,width:size,height:halfH*2,anchor:[ax,ay]});
  }
  return{state,placement,camera:cam,labels,faces:faces.length};
}
export const api={clamp,mix,rgb,inside,stateAt,positions,stairSurface,queuePath,queuePoint,walkable,checkoutDesks,pathfinder,obstacles,camera,sceneGeometry,draw};
export {clamp,mix,rgb,inside,stateAt,positions,stairSurface,queuePath,queuePoint,walkable,checkoutDesks,pathfinder,obstacles,camera,sceneGeometry,draw};
