import { env } from 'cloudflare:workers';
export const dynamic='force-dynamic';
const source='62a70368a227b913d8f7698c5b7947f73889c8f447acc536dd774edd712419d3';
const views={world:'energy_world_demand',regions:'energy_regional_growth',efficiency:'energy_efficiency',changes:'energy_efficiency_change',types:'energy_type_growth',reconciliation:'energy_regional_reconciliation',sources:'energy_source_summary',locations:'energy_location_demand',mix:'energy_type_mix'};
export async function GET(){
 const config=env as unknown as Record<string,string>;
 const url=config.SUPABASE_URL;
 const key=config.SUPABASE_SECRET_KEY;
 if(!url||!key)return Response.json({error:'The live database connection has not been configured yet.'},{status:503,headers:{'Cache-Control':'no-store'}});
 try{
  const rows=await Promise.all(Object.entries(views).map(async([name,view])=>{
   const response=await fetch(`${url}/rest/v1/${view}?source_id=eq.${source}&select=*`,{headers:{apikey:key,...(key.startsWith('eyJ')?{Authorization:`Bearer ${key}`}:{})},signal:AbortSignal.timeout(20000)});
   if(!response.ok)throw new Error('Database read failed');
   const data=await response.json();if(!Array.isArray(data)||!data.length)throw new Error('Missing source data');
   return [name,data];
  }));
  return Response.json({...Object.fromEntries(rows),read_at:new Date().toISOString(),source_id:source},{headers:{'Cache-Control':'private, no-store'}});
 }catch{return Response.json({error:'The database could not be read. Please retry shortly.'},{status:502,headers:{'Cache-Control':'no-store'}})}
}
