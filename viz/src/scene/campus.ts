/* Architektonické okolí X. Půdorys je z mapy, vertikální rozměry jsou přibližné.
 * Samostatná prezentační vrstva: nemění zdroje, události ani počty osob SimPy. */
export function build(data,palette){
  const a=data.architecture;if(!a)return[];
  const meshes=[],mix=(x,y,k)=>x.map((v,i)=>Math.round(v+(y[i]-v)*k));
  const timber=palette.timber||mix(palette.cash,palette.fg,.25),grass=palette.grass||mix(palette.bg,palette.green,.28);
  const stone=mix(palette.bg,palette.fg,.16),metal=mix(palette.bg,palette.fg,.55),glass=palette.glass||mix(palette.bg,palette.line,.3);
  let part='site',cut=null,layer=0;
  // anchor = poloha samostatného předmětu v okolí (strom, lampa…); renderer podle ní rozhodne, zda je před budovou, nebo za ní.
  let anchor=null;
  // fade = body okolního objektu; renderer ho zprůhlední, pokud je blíž ke kameře než budova X a zakrývá ji.
  let fade=null;
  const add=(vertices,color,alpha=1)=>meshes.push({vertices,color,alpha,layer,group:part,cut,edge:false,anchor,fade});
  const prism=(poly,y,h,color,top=color)=>{
    add(poly.map(([x,z])=>[x,y+h,z]),mix(top,palette.bg,.13));
    poly.forEach((p,i)=>{const q=poly[(i+1)%poly.length],shade=.08+.22*(.5+.5*Math.sin(Math.atan2(q[1]-p[1],q[0]-p[0])));
      add([[p[0],y,p[1]],[q[0],y,q[1]],[q[0],y+h,q[1]],[p[0],y+h,p[1]]],mix(color,palette.fg,shade));});
  };
  const box=(x,z,w,d,y,h,color)=>prism([[x-w/2,z-d/2],[x+w/2,z-d/2],[x+w/2,z+d/2],[x-w/2,z+d/2]],y,h,color);
  const disk=(x,z,rx,rz,n=20)=>Array.from({length:n},(_,i)=>[x+rx*Math.cos(i/n*Math.PI*2),z+rz*Math.sin(i/n*Math.PI*2)]);
  const pole=(x,z,r,y,h,color)=>prism(disk(x,z,r,r,8),y,h,color);
  const strip=(points,width,y,color)=>points.slice(1).forEach((q,i)=>{const p=points[i],len=Math.hypot(q[0]-p[0],q[1]-p[1]),dx=(q[1]-p[1])/len*width/2,dz=-(q[0]-p[0])/len*width/2;
    add([[p[0]+dx,y,p[1]+dz],[q[0]+dx,y,q[1]+dz],[q[0]-dx,y,q[1]-dz],[p[0]-dx,y,p[1]-dz]],color);});
  const clip=poly=>{const out=[];poly.forEach((p,i)=>{const q=poly[(i+1)%poly.length],pin=p[0]<=19,qin=q[0]<=19;if(pin)out.push(p);if(pin!==qin){const t=(19-p[0])/(q[0]-p[0]);out.push([19,p[1]+t*(q[1]-p[1])]);}});return out;};
  const outline=clip(a.outline),ground=-a.floorHeight-.06;
  // Nenaměřené okolí: předprostor a zeleň podle fotografie, nikoliv katastrální mapa.
  // S ortofotem (`a.ground`) tvoří terén fotografie; kreslí se v `space.ts` pod vším ostatním. Zde zůstanou jen boky desky.
  // Bez něj se použije dřívější ilustrační terén (tráva, cesty, zeleň).
  const photo=a.ground;
  layer=-5;
  if(photo){
    const [rx0,rx1,rz0,rz1]=photo.rect,rim=[[rx0,rz0],[rx1,rz0],[rx1,rz1],[rx0,rz1]],earth=mix(palette.bg,palette.fg,.3);
    rim.forEach((p,i)=>{const q=rim[(i+1)%4],shade=.08+.22*(.5+.5*Math.sin(Math.atan2(q[1]-p[1],q[0]-p[0])));
      add([[p[0],ground-.7,p[1]],[q[0],ground-.7,q[1]],[q[0],ground,q[1]],[p[0],ground,p[1]]],mix(earth,palette.fg,shade));});
  }else{
  prism([[-42,-26],[-37,-31],[25,-31],[32,-23],[32,18],[25,23],[-37,23],[-42,18]],ground-.7,.7,grass);
  // Terén: dva odstíny trávy pro přirozenější plochu.
  layer=-4.8;
  const lawn=mix(grass,palette.green,.16);
  add([[-39,-22],[-24,-27],[-8,-24],[-14,-12],[-30,-9],[-38,-14]].map(([x,z])=>[x,ground+.01,z]),lawn);
  add([[14,-26],[28,-26],[29,2],[17,6],[12,-8]].map(([x,z])=>[x,ground+.01,z]),lawn);
  layer=-4;
  // Komunikace před budovou: asfalt, obrubníky, přerušovaná osa a přechod pro chodce.
  const avenue=[[-40,13],[-30,15],[-17,16],[-3,15],[12,13],[29,8]];
  const asphalt=mix(palette.bg,palette.fg,.26),curb=mix(palette.bg,palette.fg,.5),paint=mix(palette.bg,palette.fg,.82);
  const pave=mix(stone,palette.fg,.10),paveJoint=mix(stone,palette.fg,.3);
  strip(avenue,7,ground+.025,asphalt);
  layer=-3.9;
  strip(avenue.map(([x,z])=>[x,z-3.7]),.28,ground+.05,curb);
  strip(avenue.map(([x,z])=>[x,z+3.7]),.28,ground+.05,curb);
  strip(avenue.map(([x,z])=>[x,z-4.95]),2.2,ground+.045,pave);      // chodník podél budovy
  layer=-3.5;
  avenue.slice(1).forEach((q,i)=>{const s=avenue[i],len=Math.hypot(q[0]-s[0],q[1]-s[1]),ux=(q[0]-s[0])/len,uz=(q[1]-s[1])/len;
    for(let d=1;d+2<len;d+=4.5)strip([[s[0]+ux*d,s[1]+uz*d],[s[0]+ux*(d+2.2),s[1]+uz*(d+2.2)]],.16,ground+.06,paint);});
  for(let i=0;i<7;i++){const x=-16.7+i*.55;strip([[x,12.35],[x,19.2]],.3,ground+.06,paint);}   // přechod u schodů
  // Pěší předprostor a přístup k patě schodiště (podchod pod horním ramenem).
  layer=-3.8;
  strip([[-22,12.2],[-6,12.2]],2.6,ground+.05,pave);
  strip([[-13.3,12.2],[-13.3,7.6]],2.5,ground+.055,pave);
  strip([[-22,12.2],[-29,9.5],[-33,2],[-32,-9]],2.1,ground+.045,mix(stone,palette.bg,.18));     // obchozí cesta na západ
  strip([[25,-29],[24,-16],[25,-3],[29,8]],2.4,ground+.04,mix(stone,palette.bg,.15));
  // Spáry dlažby jsou jen materiál, nikoliv datová mřížka.
  layer=-3.4;
  for(let x=-21.6;x<=-6.4;x+=1.3)strip([[x,11.0],[x,13.4]],.03,ground+.07,paveJoint);
  for(let z=8.0;z<=12.0;z+=1.2)strip([[-14.55,z],[-12.05,z]],.03,ground+.07,paveJoint);
  }
  layer=-2;
  // Měkký obrys stínu pod převislým patrem; na fotografii je skutečný stín, ilustrační se nekreslí.
  if(!photo)add(outline.map(([x,z])=>[x+1.2,ground+.07,z+.9]),palette.fg,.13);
  // Spodní patro leží pod deskou patra, proto se kreslí před ní; jinak by prosvítalo přes podlahu jídelny.
  part='lower';layer=-1.7;
  const center=[-6,-3],lower=outline.map(([x,z])=>[center[0]+(x-center[0])*.82,center[1]+(z-center[1])*.82]);
  prism(lower,ground+.1,.18,stone);
  layer=-1.6;
  lower.forEach((p,i)=>{const q=lower[(i+1)%lower.length],len=Math.hypot(q[0]-p[0],q[1]-p[1]);
    add([[p[0],ground+.28,p[1]],[q[0],ground+.28,q[1]],[q[0],-.34,q[1]],[p[0],-.34,p[1]]],glass,.67);
    for(let j=0;j<Math.ceil(len/2.3);j++){const t=j/Math.ceil(len/2.3);pole(p[0]+(q[0]-p[0])*t,p[1]+(q[1]-p[1])*t,.045,ground+.2,a.floorHeight-.45,metal);}
  });
  // Nosné jádro, ustoupené skleněné přízemí a otevřený vstup ke schodišti.
  box(7,-4,10,12,ground+.2,a.floorHeight-.25,mix(stone,palette.fg,.08));
  for(const [x,z] of [[-24,-6],[-19,5],[-6,5]])pole(x,z,.20,ground+.2,a.floorHeight-.35,stone);
  // Schodiště je venkovní ocelobetonová konstrukce: sloupy pod podestami a rameny, bez pláště.
  const st=data.layout&&data.layout.stairs;
  if(st){
    part='stairsSupport';layer=0;
    const steel=mix(palette.bg,palette.fg,.5),baseY=ground+.02;
    const post=(x,z,top)=>{if(top-baseY>.15)pole(x,z,.085,baseY,top-baseY,steel);};
    for(const r of st.landings)for(const x of [r.x0+.14,r.x1-.14])for(const z of [r.z0+.14,r.z1-.14])post(x,z,r.y-st.slab_thickness);
    for(const f of st.flights){
      const dx=f.bottom[0]-f.top[0],dz=f.bottom[1]-f.top[1],len=Math.hypot(dx,dz),ux=dx/len,uz=dz/len;
      for(const k of [.2,.55,.9])for(const side of [-1,1])post(f.top[0]+dx*k-uz*side*(f.width/2-.1),f.top[1]+dz*k+ux*side*(f.width/2-.1),f.bottom_y-st.slab_thickness);
    }
    part='site';
  }
  // Deska patra je přesným obvodem mapového podlaží; výška je pracovní rekonstrukce.
  layer=-1.2;part='structure';prism(a.outline,-.32,.3,stone);
  // Celistvá podlaha druhého patra přes celý obvod: žádné díry mezi místnostmi, ať se dívám odkudkoli.
  const floorTone=mix(palette.bg,palette.fg,.27);
  layer=-1.1;add(a.outline.map(([x,z])=>[x,.004,z]),floorTone);
  // Zázemí má vlastní, o něco světlejší podlahu a světlejší příčky, aby se podlaha dala odlišit od stěn.
  layer=-1.05;a.serviceRooms.forEach(poly=>add(poly.map(([x,z])=>[x,.012,z]),mix(floorTone,palette.fg,.07)));
  layer=0;
  const partition=mix(palette.bg,palette.fg,.45);
  a.serviceRooms.forEach(poly=>poly.forEach((p,i)=>{const q=poly[(i+1)%poly.length],shade=.04+.16*(.5+.5*Math.sin(Math.atan2(q[1]-p[1],q[0]-p[0])));
    add([[p[0],0,p[1]],[q[0],0,q[1]],[q[0],.55,q[1]],[p[0],.55,p[1]]],mix(partition,palette.fg,shade));}));
  // Skleněný plášť a svislé dřevěné stínění. Řez odstraňuje přední polovinu
  // podle aktuální kamery, aby model uvnitř nikdy nezakryla fasáda.
  part='facade';
  const lobby=a.stairsExterior&&a.stairsExterior.lobby;
  const isDoor=(p,q)=>lobby&&Math.abs(p[1]-lobby[3])<.06&&Math.abs(q[1]-lobby[3])<.06&&Math.min(p[0],q[0])>=lobby[0]-.06&&Math.max(p[0],q[0])<=lobby[1]+.06;
  outline.forEach((p,i)=>{const q=outline[(i+1)%outline.length],len=Math.hypot(q[0]-p[0],q[1]-p[1]);if(len<.15)return;
    cut=[(p[0]+q[0])/2,(p[1]+q[1])/2];
    if(isDoor(p,q)){
      // Vstupní předsíň: celoskleněná stěna s rámem, bez dřevěných lamel.
      add([[p[0],-.2,p[1]],[q[0],-.2,q[1]],[q[0],a.upperHeight,q[1]],[p[0],a.upperHeight,p[1]]],glass,.34);
      for(const f of [0,.5,1])pole(p[0]+(q[0]-p[0])*f,p[1]+(q[1]-p[1])*f,.05,-.2,a.upperHeight+.2,metal);
      return;
    }
    add([[p[0],.05,p[1]],[q[0],.05,q[1]],[q[0],a.upperHeight,q[1]],[p[0],a.upperHeight,p[1]]],glass,.42);
    const count=Math.max(1,Math.ceil(len/1.0));
    for(let j=0;j<count;j++){
      const t=(j+.25)/count,x=p[0]+(q[0]-p[0])*t,z=p[1]+(q[1]-p[1])*t;
      // Rozteč a rozměr lamel nejsou převzaté z prováděcího výkresu.
      box(x,z,.14,.40,-.10,a.upperHeight+.36,mix(timber,palette.bg,(j%3)*.035));
    }
    const dx=(q[0]-p[0])/len*.035,dz=(q[1]-p[1])/len*.035;
    add([[p[0]-dz,a.upperHeight,p[1]+dx],[q[0]-dz,a.upperHeight,q[1]+dx],[q[0]+dz,a.upperHeight,q[1]-dx],[p[0]+dz,a.upperHeight,p[1]-dx]],metal);
  });
  cut=null;part='roof';layer=1;
  prism(outline,a.upperHeight+.03,.18,mix(palette.bg,palette.fg,.21));
  // Tři střešní světlíky jsou vizuální detail, ne doložená přesná poloha.
  for(const x of [-20,-12,-4])prism(disk(x,-5,1.6,1.2,16),a.upperHeight+.21,.12,mix(glass,palette.bg,.25));
  part='site';layer=0;
  if(!photo){
  for(const [x,z,r] of [[-35,-13,2.4],[-35,0,2.0],[-32,21,1.8],[-23,-24,2.1],[-9,-26,1.8],[26,-22,2.2],[28,-6,2.0],[22,19,2.4]]){
    anchor=[x,z];
    add(disk(x+.8,z+.5,r*1.15,r*.8,16).map(([u,v])=>[u,ground+.09,v]),palette.fg,.10);
    pole(x,z,.13,ground,2.5,timber);
    const rings=[{y:ground+1.6,r:r*.35},{y:ground+2.8,r},{y:ground+4.0,r:r*.65},{y:ground+4.5,r:.07}];
    for(let k=0;k<rings.length-1;k++)for(let i=0;i<8;i++){
      const t=i*Math.PI/4,u=(i+1)*Math.PI/4,b=rings[k],c=rings[k+1];
      add([[x+b.r*Math.cos(t),b.y,z+b.r*Math.sin(t)],[x+b.r*Math.cos(u),b.y,z+b.r*Math.sin(u)],[x+c.r*Math.cos(u),c.y,z+c.r*Math.sin(u)],[x+c.r*Math.cos(t),c.y,z+c.r*Math.sin(t)]],mix(grass,palette.green,.18+(i%3)*.1));
    }
  }
  for(const x of [-28,3,19]){
    anchor=[x,11.5];
    box(x,11.5,2.4,.55,ground+.5,.09,timber);
    for(const dx of [-.8,.8])box(x+dx,11.5,.10,.40,ground,.5,metal);
  }
  // Lampy podél chodníku a keře kolem předprostoru; polohy jsou ilustrační.
  for(const [x,z] of [[-34,10.4],[-27,11.3],[8,9.7],[17,8.6]]){
    anchor=[x,z];
    pole(x,z,.06,ground,4.2,metal);box(x+.55,z,1.1,.2,ground+4.15,.12,metal);
    add(disk(x+.8,z+.3,.5,.4,10).map(([u,v])=>[u,ground+.1,v]),palette.fg,.08);
  }
  for(const [x,z,r] of [[-23,12.4,.8],[-5,12.6,.7],[-5.2,8.9,.6],[-30,-3,1.0],[-31,6,.9],[27,-14,.9],[16,-27,1.1]]){
    anchor=[x,z];
    const leaf=mix(grass,palette.green,.32);
    prism(disk(x,z,r,r*.85,10).map(([u,v])=>[u,v]),ground+.02,.45,leaf);
    prism(disk(x,z,r*.6,r*.5,10),ground+.47,.3,mix(leaf,palette.bg,.1));
  }
  // Orientační pylon u pěšího přístupu; polohu a tvar jsme nezaměřovali.
  anchor=[-21.5,12.8];
  box(-21.5,12.8,.7,.45,ground,2.4,mix(timber,palette.bg,.3));
  anchor=null;
  }
  // Okolí z otevřených dat ČÚZK (viz/surroundings.py): budovy jako kvádry podle půdorysu ZABAGED a výšky z DMP, stromy podle DMP.
  // Jen s ortofotem, protože ilustrační terén výše má vlastní zeleň. Je to zjednodušený model, ne zaměření.
  const sur=photo&&a.surroundings;
  if(sur){
    part='surroundings';layer=0;
    const dark=(palette.bg[0]+palette.bg[1]+palette.bg[2])/3<128,wall=mix(stone,palette.fg,.05);
    const body=pts=>({c:[pts.reduce((n,p)=>n+p[0],0)/pts.length,pts.reduce((n,p)=>n+p[2],0)/pts.length],pts});
    for(const b of sur.buildings){
      const roof=mix(mix(wall,b.color,.55),palette.bg,dark?.5:.1);
      fade=body(b.poly.flatMap(([x,z])=>[[x,ground,z],[x,ground+b.h,z]]));
      anchor=fade.c;
      prism(b.poly,ground,b.h,wall,roof);
    }
    const leaf=mix([70,116,66],palette.bg,dark?.5:.08);
    sur.trees.forEach((t,i)=>{
      const corners=[[-1,-1],[1,-1],[1,1],[-1,1]].flatMap(([u,v])=>[[t.x+u*t.r,ground,t.z+v*t.r],[t.x+u*t.r,ground+t.h,t.z+v*t.r]]);
      fade=body(corners);anchor=fade.c;
      const tone=mix(leaf,palette.bg,.06+(i%4)*.05);
      pole(t.x,t.z,Math.max(.12,t.r*.05),ground,t.h*.3,timber);
      const rings=[{y:ground+t.h*.28,r:t.r*.45},{y:ground+t.h*.58,r:t.r},{y:ground+t.h*.85,r:t.r*.6},{y:ground+t.h,r:t.r*.08}];
      for(let k=0;k<rings.length-1;k++)for(let j=0;j<8;j++){
        const p=j*Math.PI/4,q=(j+1)*Math.PI/4,lo=rings[k],hi=rings[k+1];
        add([[t.x+lo.r*Math.cos(p),lo.y,t.z+lo.r*Math.sin(p)],[t.x+lo.r*Math.cos(q),lo.y,t.z+lo.r*Math.sin(q)],[t.x+hi.r*Math.cos(q),hi.y,t.z+hi.r*Math.sin(q)],[t.x+hi.r*Math.cos(p),hi.y,t.z+hi.r*Math.sin(p)]],mix(tone,palette.fg,.03+.1*(.5+.5*Math.sin(p))));
      }
    });
    anchor=null;fade=null;
  }
  return meshes;
}
