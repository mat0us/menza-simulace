/* Sdílené čtení průběhů a civilní čas. */
import type {Dataset, EncodedDataset, Scenario} from './types';

export async function load(raw: Dataset | EncodedDataset): Promise<Dataset> {
  let data: any = raw;
  if (data.encoding === 'gzip-base64') {
    const bytes=Uint8Array.from(atob(data.payload),c=>c.charCodeAt(0));
    data=JSON.parse(await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).text());
  }
  return decode(data);
}
export function decode(data: any): Dataset {
  if(data.timeEncoding === 'shared-network-centiminutes'){
    for(const s of Object.values<Scenario>(data.scenarios)){
      let j=0;
      s.records=data.upstreams[s.upstream].map(u=>{
        if(u.length===1)return[u[0]/100];
        const p=s.payments[j++],t=i=>u[i]===null?null:u[i]/100;
        return[t(0),t(1),t(2),(u[2]+p[0])/100,(u[2]+p[0]+p[1])/100,p[2],u[3],
               t(4),t(5),t(6),t(7),t(8),t(9),t(10),u[11]];
      });
      delete s.payments;delete s.upstream;
    }
    delete data.upstreams;delete data.timeEncoding;return data;
  }
  if (data.timeEncoding !== 'centiminute-deltas') return data;
  for (const scenario of Object.values<Scenario>(data.scenarios)) {
    scenario.records = scenario.records.map(record => {
      let total = 0;
      return record.map((value, i) => i < 5 ? (total += value) / 100 : value);
    });
  }
  delete data.timeEncoding;
  return data;
}
export function clock(data: Dataset, scenario: Pick<Scenario, 'day'>, time: number, seconds = false): string {
  const total = Math.floor((data.openingHours[scenario.day].open + time) * 60 + 1e-7);
  const hh = String(Math.floor(total / 3600)).padStart(2, '0');
  const mm = String(Math.floor(total / 60) % 60).padStart(2, '0');
  return `${hh}:${mm}` + (seconds ? ':' + String(total % 60).padStart(2, '0') : '');
}
export function phase(scenario: Scenario, time: number): string {
  return time < 0 ? 'Před otevřením · čekání na vstup'
    : time < scenario.horizon ? 'Otevřeno · probíhají příchody'
    : time < scenario.end ? 'Zavřeno · dokončování obsluhy'
    : 'Zavřeno · obsluha dokončena';
}
export function stateAt(s: Scenario, t: number) {
  const r={arrived:0,done:0,lost:0,q1:[],q2:[],line:[],cash:[],leaving:[],rejected:[],
           detail:{tray:[],foodq:[],food:[],saladq:[],salad:[],drinkq:[],drink:[]}};
  s.records.forEach((p,id)=>{
    if(p[0]>t)return;r.arrived++;
    if(p.length===1){r.lost++;if(t-p[0]<.8)r.rejected.push(id);}
    else if(t<p[1])r.q1.push(id);
    else if(t<p[2]){
      r.line.push(id);
      if(p.length>7){const k=t<p[7]?'tray':t<p[8]?'foodq':t<p[9]?'food':p[10]!==null&&t<p[11]?(t<p[10]?'saladq':'salad'):p[12]!==null&&t<p[13]?(t<p[12]?'drinkq':'drink'):'food';r.detail[k].push(id);}
      else r.detail.food.push(id);
    }
    else if(t<p[3])r.q2.push(id);else if(t<p[4])r.cash.push(id);
    else{r.done++;if(t-p[4]<1.2)r.leaving.push(id);}
  });
  r.q2.sort((a,b)=>s.records[a][2]-s.records[b][2]||a-b);
  r.detail.foodq.sort((a,b)=>s.records[a][7]-s.records[b][7]||a-b);
  r.detail.saladq.sort((a,b)=>s.records[a][9]-s.records[b][9]||a-b);
  r.detail.drinkq.sort((a,b)=>(s.records[a][11]??s.records[a][9])-(s.records[b][11]??s.records[b][9])||a-b);
  return r;
}
