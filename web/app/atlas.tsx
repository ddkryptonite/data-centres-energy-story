'use client';
import {useEffect,useRef,useState} from 'react';
import * as echarts from 'echarts';
type Row=Record<string,any>;
const anchors:Record<string,[number,number]>={'North America':[-105,47],'Central and South America':[-65,-15],'Europe':[17,54],'Africa':[20,2],'Middle East':[46,27],'Asia Pacific':[114,9],'United States':[-99,39],'China':[104,35]};
const fmt=(v:any,d=0)=>v==null?'—':Number(v).toLocaleString('en-GB',{maximumFractionDigits:d});
let geography:Promise<any>|null=null;
function loadMap(){
 if(!geography)geography=fetch('/maps/world-natural-earth.geojson').then(r=>{if(!r.ok)throw Error();return r.json()}).catch(e=>{geography=null;throw e});
 return geography;
}
const cameras:Record<string,{center:[number,number];zoom:number}>={
 world:{center:[8,17],zoom:1.04},'North America':{center:[-91,34],zoom:1.65},'Asia Pacific':{center:[108,20],zoom:1.65},Europe:{center:[18,45],zoom:2.35},Africa:{center:[21,5],zoom:1.85},countries:{center:[0,25],zoom:1.03}
};

function AtlasMap({rows,year=2030,focus='world',countries=false}:{rows:Row[];year?:number;focus?:string;countries?:boolean}){
 const el=useRef<HTMLDivElement>(null),chart=useRef<echarts.ECharts|null>(null);
 const [ready,setReady]=useState(false),[failed,setFailed]=useState(false);
 useEffect(()=>{let live=true;loadMap().then(g=>{if(live){echarts.registerMap('story-atlas',g);setReady(true)}}).catch(()=>{if(live)setFailed(true)});return()=>{live=false}},[]);
 useEffect(()=>{
  if(!ready||!el.current)return;
  const c=echarts.init(el.current,undefined,{renderer:'svg'});chart.current=c;
  const observer=new ResizeObserver(()=>c.resize());observer.observe(el.current);
  return()=>{observer.disconnect();c.dispose();chart.current=null};
 },[ready]);
 useEffect(()=>{
  const c=chart.current;if(!c)return;
  const camera=cameras[focus]||cameras.world;
  const visible=rows.filter(r=>r.year===year&&r.scenario===(year===2024?'Historical':'Base')&&r.geo_level===(countries?'country':'region'));
  const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
  c.setOption({backgroundColor:'transparent',animation:!reduced,animationDurationUpdate:reduced?0:850,
   tooltip:{trigger:'item',renderMode:'richText',backgroundColor:'#142839',borderColor:'#426075',textStyle:{color:'#edf2ed',fontSize:14},formatter:(p:any)=>p.seriesType==='scatter'?`${p.name}\n${fmt(p.value[2],1)} TWh`:''},
   geo:{map:'story-atlas',roam:false,center:camera.center,zoom:camera.zoom,left:'2%',right:'2%',top:20,bottom:35,silent:true,itemStyle:{areaColor:'#213b4d',borderColor:'#597080',borderWidth:.55},emphasis:{disabled:true},regions:countries?[{name:'United States of America',itemStyle:{areaColor:'#384e55'}},{name:'China',itemStyle:{areaColor:'#384e55'}}]:[]},
   series:[{id:'demand',name:'Electricity demand',type:'scatter',coordinateSystem:'geo',animationDurationUpdate:reduced?0:850,
    data:visible.map(r=>({id:r.area,name:r.area,value:[...anchors[r.area],Number(r.consumption_twh)],itemStyle:{color:focus==='world'||focus==='countries'||focus===r.area?'#ff895b':'#79b9dd',opacity:focus==='world'||focus==='countries'||focus===r.area ? .86 : .26,borderColor:'#e3e9e5',borderWidth:.8}})),
    symbolSize:(v:number[])=>Math.sqrt(v[2])*3.1,
    label:{show:true,formatter:'{b}',position:'bottom',distance:9,color:'#dbe5e8',fontSize:12,backgroundColor:'#0b1824c9',padding:[3,6],borderRadius:2},labelLayout:{hideOverlap:true},emphasis:{scale:1.12}}]
  });
 },[ready,rows,year,focus,countries]);
 return <div className="atlas-map-shell"><div ref={el} className="atlas-map" role="img" aria-label={`${year} ${countries?'country':'regional'} electricity demand, ${focus==='world'?'world overview':focus+' focus'}. Circle areas represent demand; anchors are approximate.`}/>{!ready&&<div className="atlas-map-status">{failed?'Basemap unavailable. The source figures remain available in the story.':'Preparing the map…'}</div>}<span className="atlas-north" aria-hidden="true">N<span/></span></div>;
}

export function AtlasOpening({rows,world}:{rows:Row[];world:Row[]}){
 const target=world.find(r=>r.year===2030&&r.scenario==='Base');
 return <div className="opening-atlas"><div className="atlas-overline"><span>THE WORLD, IN ELECTRICITY</span><span>2030 · BASE SCENARIO</span></div><AtlasMap rows={rows}/><div className="opening-map-caption"><div><span>Global data-centre demand</span><strong>{fmt(target?.consumption_twh)}<small>TWh</small></strong></div><p>Same planet.<br/>A larger appetite.</p></div><p className="opening-map-note">Regional totals · aggregate markers, not facility locations</p></div>;
}

export default function AtlasStory({rows,world,regions}:{rows:Row[];world:Row[];regions:Row[]}){
 const [active,setActive]=useState(0);const sections=useRef<(HTMLElement|null)[]>([]);
 const current=world.find(r=>r.year===2024&&r.scenario==='Historical');const future=world.find(r=>r.year===2030&&r.scenario==='Base');
 const location=(area:string,year=2030)=>rows.find(r=>r.area===area&&r.year===year&&r.scenario===(year===2024?'Historical':'Base'));
 const growth=(area:string)=>regions.find(r=>r.area===area&&r.year===2030&&r.scenario==='Base');
 const na=location('North America'),ap=location('Asia Pacific'),eu=location('Europe'),af=location('Africa'),us=location('United States'),cn=location('China');
 const steps=[
  {key:'baseline',label:'The starting point',focus:'world',year:2024,area:'World',value:current?.consumption_twh,caption:'2024 · HISTORICAL ESTIMATE',headline:<>Before the next<br/>wave of growth.</>,copy:<>In 2024, data centres used an estimated <strong>{fmt(current?.consumption_twh)} TWh</strong> of electricity worldwide. The map shows where the regional demand sits.</>,extra:'The source covers all data centres, including AI workloads. It does not isolate AI-only electricity use.',source:current},
  {key:'scale',label:'A bigger footprint',focus:'world',year:2030,area:'World',value:future?.consumption_twh,caption:'2030 · BASE SCENARIO',headline:<>Watch the<br/><em>appetite grow.</em></>,copy:<>The Base scenario reaches <strong>{fmt(future?.consumption_twh)} TWh</strong> in 2030, an increase of <strong>{fmt(future?.change_from_2024_pct,1)}%</strong> from 2024. The circles grow using the same demand-to-area scale.</>,extra:'A scenario endpoint, not a measured outcome. No annual values are inferred between the source observations.',source:future},
  {key:'north-america',label:'North America',focus:'North America',year:2030,area:'North America',value:na?.consumption_twh,caption:'2030 · BASE SCENARIO',headline:<>The largest<br/><em>addition.</em></>,copy:<>North America adds <strong>{fmt(na?.change_from_2024_twh)} TWh</strong> between 2024 and 2030. That accounts for <strong>{fmt(growth('North America')?.world_growth_share_pct,1)}%</strong> of the world increase.</>,extra:'A regional total. It includes the United States; adding the country figure again would double count it.',source:na},
  {key:'asia-pacific',label:'Asia Pacific',focus:'Asia Pacific',year:2030,area:'Asia Pacific',value:ap?.consumption_twh,caption:'2030 · BASE SCENARIO',headline:<>Another centre<br/>of <em>gravity.</em></>,copy:<>Asia Pacific reaches <strong>{fmt(ap?.consumption_twh)} TWh</strong>, adding <strong>{fmt(ap?.change_from_2024_twh)} TWh</strong>. Its increase represents <strong>{fmt(growth('Asia Pacific')?.world_growth_share_pct,1)}%</strong> of global growth.</>,extra:'The marker is a display anchor for a broad region. It is not the location of a data-centre cluster.',source:ap},
  {key:'europe',label:'Europe',focus:'Europe',year:2030,area:'Europe',value:eu?.consumption_twh,caption:'2030 · BASE SCENARIO',headline:<>Growth follows<br/>different paths.</>,copy:<>Europe grows from <strong>{fmt(eu?.baseline_2024_twh)} TWh</strong> in 2024 to <strong>{fmt(eu?.consumption_twh)} TWh</strong> in the 2030 Base scenario, a rise of <strong>{fmt(eu?.change_from_2024_pct,1)}%</strong>.</>,extra:'A smaller absolute increase than North America or Asia Pacific, despite substantial growth from its own baseline.',source:eu},
  {key:'africa',label:'Africa',focus:'Africa',year:2030,area:'Africa',value:af?.consumption_twh,caption:'2030 · BASE SCENARIO',headline:<>A small footprint.<br/><em>A fast change.</em></>,copy:<>Africa rises from <strong>{fmt(af?.baseline_2024_twh,1)} TWh</strong> to <strong>{fmt(af?.consumption_twh,1)} TWh</strong>. Growth of <strong>{fmt(af?.change_from_2024_pct,1)}%</strong> looks very different when the starting point is small.</>,extra:'The tiny marker is intentional. Circle area represents absolute demand, not the percentage growth rate.',source:af},
  {key:'countries',label:'Look within regions',focus:'countries',year:2030,area:'United States',value:us?.consumption_twh,caption:'2030 · COUNTRY OBSERVATIONS',headline:<>A closer look.<br/>Not another total.</>,copy:<>The annex also reports the United States at <strong>{fmt(us?.consumption_twh)} TWh</strong> and China at <strong>{fmt(cn?.consumption_twh)} TWh</strong>. These sit inside North America and Asia Pacific.</>,extra:'Only these two countries have separate observations in this annex. The country layer replaces the regional layer; the two are never added together.',source:us}
 ];
 useEffect(()=>{
  let pending=0;
  function update(){if(pending)return;pending=requestAnimationFrame(()=>{pending=0;let nearest=0,distance=Infinity;const line=innerHeight*(innerWidth<760?.73:.5);sections.current.forEach((el,i)=>{if(!el)return;const r=el.getBoundingClientRect();const d=Math.abs(r.top+r.height/2-line);if(d<distance){distance=d;nearest=i}});setActive(nearest)})}
  addEventListener('scroll',update,{passive:true});addEventListener('resize',update);update();
  return()=>{removeEventListener('scroll',update);removeEventListener('resize',update);cancelAnimationFrame(pending)};
 },[]);
 const step=steps[active];
 return <div className="atlas-story" aria-label="Map-led demand story"><div className="atlas-guide"><span>FOLLOW THE FOOTPRINT</span><p>Scroll through the locations. The map follows the story.</p><a href="#geography-explorer">Skip to the interactive explorer</a></div><div className="atlas-layout"><div className="atlas-stage" data-atlas-step={step.key}><div className="atlas-overline"><span>{step.focus==='world'?'THE GLOBAL PICTURE':step.focus==='countries'?'COUNTRIES WITHIN REGIONS':step.area.toUpperCase()}</span><span>{step.caption}</span></div><AtlasMap rows={rows} year={step.year} focus={step.focus} countries={step.focus==='countries'}/><div className="atlas-readout"><span>{step.focus==='countries'?'United States':step.area} · data-centre electricity</span><strong>{fmt(step.value,step.area==='Africa'?1:0)}<small>TWh</small></strong></div><div className="atlas-stage-foot"><span>Circle area = demand · camera zoom changes for emphasis</span><span>IEA 2025 ANNEX</span></div><p className="atlas-anchor-note">Regional / country aggregate anchors. Not facility locations.</p><nav className="atlas-waypoints" aria-label="Map story chapters">{steps.map((item,i)=><a key={item.key} href={'#atlas-'+item.key} aria-current={active===i?'step':undefined} title={item.label}><span/>{item.label}</a>)}</nav></div><div className="atlas-scenes">{steps.map((item,i)=><section className={'atlas-scene'+(active===i?' is-active':'')} id={'atlas-'+item.key} key={item.key} ref={el=>{sections.current[i]=el}}><div className="eyebrow">{item.label.toUpperCase()}</div><h3>{item.headline}</h3><p className="atlas-copy">{item.copy}</p><p className="atlas-context">{item.extra}</p><p className="atlas-source">{item.source?.source_sheet}!{item.source?.source_cell} · calculated in Supabase</p></section>)}</div></div></div>;
}
