// Read local credentials without logging them. Verify the fixed source/views.
import fs from 'node:fs';
const values=Object.fromEntries(fs.readFileSync('.env','utf8').split(/\r?\n/).filter(x=>/^SUPABASE_(URL|SECRET_KEY)=/.test(x)).map(x=>{const n=x.indexOf('=');return [x.slice(0,n),x.slice(n+1).trim().replace(/^['"]|['"]$/g,'')]}));
if(!values.SUPABASE_SECRET_KEY){console.log(JSON.stringify({configured:false}));process.exit(0)}
const key=values.SUPABASE_SECRET_KEY;
const views=['energy_world_demand','energy_regional_growth','energy_efficiency','energy_efficiency_change','energy_type_growth','energy_regional_reconciliation','energy_source_summary'];
const counts={};
for(const view of views){
 const r=await fetch(`${values.SUPABASE_URL}/rest/v1/${view}?source_id=eq.62a70368a227b913d8f7698c5b7947f73889c8f447acc536dd774edd712419d3&select=*`,{headers:{apikey:key,...(key.startsWith('eyJ')?{Authorization:`Bearer ${key}`}:{})}});
 if(!r.ok){console.log(JSON.stringify({configured:true,view,http_status:r.status}));process.exit(1)}
 const rows=await r.json();counts[view]=rows.length;
 if(!rows.length)throw Error('Empty analysis view');
}
fs.writeFileSync('.dev.vars',Object.entries(values).map(([k,v])=>`${k}=${JSON.stringify(v)}`).join('\n')+'\n');
console.log(JSON.stringify({configured:true,live:true,views:counts}));
