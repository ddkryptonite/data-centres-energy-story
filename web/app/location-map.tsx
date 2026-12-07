'use client';
import {useEffect,useRef,useState} from 'react';
import * as echarts from 'echarts';
type Row=Record<string,any>;
const anchors:Record<string,[number,number]>={'North America':[-105,47],'Central and South America':[-65,-15],'Europe':[17,54],'Africa':[20,2],'Middle East':[46,27],'Asia Pacific':[114,9],'United States':[-99,39],'China':[104,35]};
const fmt=(n:any,d=1)=>n==null?'—':Number(n).toLocaleString('en-GB',{maximumFractionDigits:d});
export default function LocationMap({rows}:{rows:Row[]}){
 const el=useRef<HTMLDivElement>(null),chart=useRef<echarts.ECharts|null>(null);
 const [year,setYear]=useState(2030),[layer,setLayer]=useState('region'),[area,setArea]=useState('North America'),[ready,setReady]=useState(false),[error,setError]=useState('');
 const available=rows.filter(r=>r.year===year&&r.geo_level===layer&&r.scenario===(year===2024?'Historical':'Base')).sort((a,b)=>b.consumption_twh-a.consumption_twh);
 const selected=available.find(r=>r.area===area)||available[0];
 useEffect(()=>{let cancelled=false;
  fetch('/maps/world-natural-earth.geojson').then(r=>{if(!r.ok)throw Error();return r.json()}).then((geo:any)=>{if(cancelled)return;echarts.registerMap('energy-world',geo);setReady(true)}).catch(()=>{if(!cancelled)setError('The basemap could not load. Use the location selector and table below to explore the data.')});
  return()=>{cancelled=true};
 },[]);
 useEffect(()=>{
  if(!ready||!el.current)return;
  const c=echarts.init(el.current,undefined,{renderer:'svg'});chart.current=c;
  const draw=()=>{
   const narrow=(el.current?.clientWidth||800)<480;
   c.setOption({backgroundColor:'transparent',animation:false,
    tooltip:{renderMode:'richText',backgroundColor:'#162a34',borderColor:'#4d6470',textStyle:{color:'#edf5f3'},formatter:(p:any)=>p.seriesType==='scatter'?`${p.name}\n${fmt(p.value[2])} TWh`:'',trigger:'item'},
    geo:{map:'energy-world',roam:true,scaleLimit:{min:1,max:5},zoom:1.08,center:[5,12],left:'2%',right:'2%',top:20,bottom:20,silent:false,itemStyle:{areaColor:'#203740',borderColor:'#52656b',borderWidth:.5},emphasis:{disabled:true},regions:[{name:'Antarctica',itemStyle:{opacity:0}}]},
    series:[{type:'scatter',coordinateSystem:'geo',name:'Data-centre demand',
     data:available.map(r=>({name:r.area,value:[...anchors[r.area],Number(r.consumption_twh)],itemStyle:{color:r.area===selected?.area?'#a4f28a':'#7eacff',opacity:.85,borderColor:'#dbe9e4',borderWidth:1}})),
     symbolSize:(v:number[])=>Math.sqrt(v[2])*3.1,
     label:{show:!narrow,position:'bottom',formatter:'{b}',color:'#e2ecea',fontSize:12,backgroundColor:'#0b151cbb',padding:[3,5],borderRadius:3},labelLayout:{hideOverlap:true},emphasis:{scale:1.15}}]
   },{notMerge:true});c.resize();
  };draw();c.on('click',(p:any)=>{if(p.seriesType==='scatter')setArea(p.name)});
  const observer=new ResizeObserver(draw);observer.observe(el.current);
  return()=>{observer.disconnect();c.dispose();chart.current=null};
 },[ready,year,layer,selected?.area,rows]);
 return <div className="panel map-panel"><div className="panel-top"><div><h3>Demand has a geography.</h3><p>Explore locations · circle area represents electricity demand</p></div><div className="map-controls"><label>Period<select value={year} onChange={e=>setYear(Number(e.target.value))}><option value={2024}>2024 estimate</option><option value={2030}>2030 Base</option></select></label><label>Coverage<select value={layer} onChange={e=>{setLayer(e.target.value);setArea(e.target.value==='country'?'United States':'North America')}}><option value="region">Regions</option><option value="country">Available countries</option></select></label></div></div>
 <div className="map-layout"><div className="map-wrap"><div ref={el} className="world-map" role="img" aria-label={`${year} ${layer} data-centre electricity demand map; select a location for exact values`}/>{!ready&&<div className="map-loading" role="status">{error||'Loading the world map…'}</div>}<button className="map-reset" onClick={()=>chart.current?.dispatchAction({type:'restore'})}>Reset map</button><div className="map-key"><span/> Selected location <i/> Other available locations</div></div>
 <aside className="map-inspector"><label>Explore a location<select value={selected?.area||''} onChange={e=>setArea(e.target.value)}>{available.map(r=><option key={r.area}>{r.area}</option>)}</select></label><div className="eyebrow">{layer==='region'?'REGIONAL TOTAL':'COUNTRY TOTAL'} · {year===2024?'ESTIMATE':'BASE SCENARIO'}</div><h4>{selected?.area}</h4><div className="map-value">{fmt(selected?.consumption_twh)}<small>TWh</small></div><dl><div><dt>Share of world demand</dt><dd>{fmt(selected?.world_demand_share_pct)}%</dd></div><div><dt>{year===2030?'Added since 2024':'2024 baseline'}</dt><dd>{year===2030?'+':''}{fmt(year===2030?selected?.change_from_2024_twh:selected?.baseline_2024_twh)} TWh</dd></div>{year===2030&&<div><dt>Growth since 2024</dt><dd>+{fmt(selected?.change_from_2024_pct)}%</dd></div>}</dl><p className="map-cell">Source: {selected?.source_sheet}!{selected?.source_cell}</p></aside></div>
 <p className="map-disclaimer">Markers identify approximate display positions for regional or country totals, not individual data centres. Only the United States and China have separate country observations. Country and region layers overlap and must not be added together.</p>
 <details className="sources"><summary>Map data & accessible table</summary><p>Values and shares: energy_location_demand, calculated in Supabase. Basemap: <a href="https://www.naturalearthdata.com/about/terms-of-use/" target="_blank" rel="noreferrer">Natural Earth</a>, public domain. Borders provide geographic context; they do not define the IEA regional groupings. Drag to pan, scroll to zoom, or use the selectors for exact values.</p><div className="table-scroll"><table><thead><tr><th>Location</th><th>Demand (TWh)</th><th>World share</th></tr></thead><tbody>{available.map(r=><tr key={r.area}><td>{r.area}</td><td>{fmt(r.consumption_twh)}</td><td>{fmt(r.world_demand_share_pct)}%</td></tr>)}</tbody></table></div></details></div>;
}
