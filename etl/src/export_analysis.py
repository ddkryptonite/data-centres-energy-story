"""Read-only export for reproducing the independent Python analysis locally."""
import argparse,json
from pathlib import Path
from datetime import datetime,timezone
from urllib.request import Request,urlopen
from load_supabase import read_config

def main():
 p=argparse.ArgumentParser();p.add_argument('--env-file',type=Path,required=True);p.add_argument('--source-id',required=True);a=p.parse_args()
 if len(a.source_id)!=64 or any(c not in '0123456789abcdef' for c in a.source_id):raise SystemExit('Provide the reviewed source SHA-256.')
 url,key=read_config(a.env_file);headers={'apikey':key}
 if key.startswith('eyJ'):headers['Authorization']='Bearer '+key
 def get(view,extra=''):
  req=Request(f'{url}/rest/v1/{view}?source_id=eq.{a.source_id}&select=*&limit=1000'+extra,headers=headers)
  with urlopen(req,timeout=45) as response:rows=json.load(response)
  if not isinstance(rows,list) or len(rows)>=1000:raise ValueError('Unexpected response size; review export pagination.')
  return rows
 root=Path(__file__).resolve().parents[1]/'analysis';root.mkdir(exist_ok=True)
 facts=get('Energy');views={}
 for name,view,extra in [('world','energy_world_demand',''),('regions','energy_regional_growth','&year=eq.2030&scenario=eq.Base'),('efficiency','energy_efficiency_change','&area=eq.World&year=eq.2030&scenario=eq.Base'),('types','energy_type_growth','&year=eq.2030&scenario=eq.Base'),('reconciliation','energy_regional_reconciliation',''),('sources','energy_source_summary','')]:views[name]=get(view,extra)
 views['reconciliation']=[r for r in views['reconciliation'] if (r['year'],r['scenario']) in [(2024,'Historical'),(2030,'Base')]]
 # Security inspection is deliberately not fabricated by this REST export.
 (root/'supabase_snapshot.json').write_text(json.dumps({'exported_at':datetime.now(timezone.utc).isoformat(),'project':url,'table':'public.Energy','facts':facts},indent=2))
 (root/'sql_view_results.json').write_text(json.dumps(views,indent=2))
 print(f'Exported {len(facts)} observations and analysis views to the ignored analysis directory.')

if __name__=='__main__':main()
