'use client';
import { useEffect,useRef } from 'react';
import * as echarts from 'echarts';
export default function Chart({option,label}:{option:echarts.EChartsOption;label:string}){
 const el=useRef<HTMLDivElement>(null);
 useEffect(()=>{if(!el.current)return;const chart=echarts.init(el.current,undefined,{renderer:'svg'});
  function draw(){const narrow=(el.current?.clientWidth||800)<450;const x=option.xAxis as any;const y=option.yAxis as any;
   const adapted=narrow?{...option,grid:{...(option.grid as any),left:y?.type==='category'?115:45,right:y?.type==='category'?45:18},xAxis:{...x,splitNumber:3,...(x?.min===2020?{interval:5}:{}),axisLabel:{...x?.axisLabel,fontSize:11,hideOverlap:true}},yAxis:{...y,axisLabel:{...y?.axisLabel,fontSize:11,...(y?.type==='category'?{formatter:(v:string)=>v==='Central and South America'?'Central & South\nAmerica':v}:{} )}}}:option;
   chart.setOption({...adapted,animation:!matchMedia('(prefers-reduced-motion: reduce)').matches},{notMerge:true});chart.resize();
  }draw();const resize=new ResizeObserver(draw);resize.observe(el.current);return()=>{resize.disconnect();chart.dispose()}},[option]);
 return <div ref={el} className="chart" role="img" aria-label={label}/>;
}
