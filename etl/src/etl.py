"""Versioned IEA workbook ETL. SQLite rehearsal, optional PostgreSQL load."""
from __future__ import annotations
import argparse, hashlib, json, math, os, shutil, sqlite3, uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from openpyxl import load_workbook

REGIONS={'World':('world',None),'North America':('region','World'),'United States':('country','North America'),'Central and South America':('region','World'),'Europe':('region','World'),'Africa':('region','World'),'Middle East':('region','World'),'Asia Pacific':('region','World'),'China':('country','Asia Pacific')}
FUTURE_CASES={'Base','Lift-Off','High Efficiency','Headwinds'}
class ValidationError(ValueError): pass
def require(condition,message):
 if not condition:raise ValidationError(message)
def now():return datetime.now(timezone.utc).isoformat()
def numeric(value,cell):
 require(isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value),f'{cell}: expected a finite numeric value; found {value!r}')
 return float(value)
def normalise(path:Path,source_id:str,edition:str):
 with path.open('rb') as stream:
  wb=load_workbook(stream,data_only=False,read_only=True)
  try:return _normalise_workbook(wb,source_id,edition)
  finally:wb.close()

def _normalise_workbook(wb,source_id:str,edition:str):
 require({'World Data','Regional Data'}.issubset(wb.sheetnames),'Required source sheets are missing')
 facts=[];issues=[];checks=[];overlaps=0
 def fact(sheet,cell,area,metric,scope,kind,unit,year,case,value):
  level,parent=REGIONS[area]
  return dict(source_id=source_id,edition=edition,area=area,geo_level=level,parent_area=parent,metric=metric,equipment_scope=scope,dc_type=kind,unit=unit,year=year,scenario=case,period_type='historical_estimate' if case=='Historical' else ('exploratory_scenario' if year==2035 else 'scenario'),value=numeric(value,f'{sheet}!{cell}'),source_sheet=sheet,source_cell=cell)
 world=wb['World Data'];columns=[];case=None
 for col in range(4,world.max_column+1):
  header=world.cell(2,col).value
  if header is not None:
   require(header in FUTURE_CASES,f'Unknown case label {header!r}');case=header
  y=world.cell(3,col).value
  if y is None:continue
  year=int(str(y).rstrip('*'))
  require(2000<=year<=2100,'Unrecognised year')
  columns.append((col,year,'Historical' if year<2030 else case))
 require(len(columns)==11,'World table year layout changed; review before loading')
 metric=scope=unit=None;world_rows=0
 for row in range(4,world.max_row+1):
  label=world.cell(row,3).value
  if not isinstance(label,str):continue
  if label=='Installed capacity (GW)':metric,unit,scope='installed_capacity','GW','Facility';continue
  if label=='Power usage effectiveness':metric,unit,scope='pue','ratio','Facility';continue
  if label=='Load factor (%)':metric,unit,scope='load_factor','%','Facility';continue
  if label=='Electricity consumption (TWh)':metric,unit,scope='electricity_consumption','TWh','Facility';continue
  if label.startswith('*'):continue
  require(label in {'Total','IT','Hyperscale','Colocation and service provider','Enterprise'},f'Unexpected world row {row}: {label}')
  if label=='IT':scope='IT'
  if label=='Total':scope='Facility'
  kind='All' if label in {'Total','IT'} else label
  require(metric is not None,'Metric header missing')
  world_rows+=1
  for col,year,scenario in columns:
   cell=world.cell(row,col);facts.append(fact(world.title,cell.coordinate,'World',metric,scope,kind,unit,year,scenario,cell.value))
 require(world_rows==24,'World metric layout changed')
 regional=wb['Regional Data'];metric=scope=unit=None;years=[];regional_count=0
 key=lambda f:tuple(f[k] for k in ['area','metric','equipment_scope','dc_type','year','scenario'])
 index={key(f):f for f in facts}
 for row in range(1,regional.max_row+1):
  if regional.cell(row,3).value==2020 and regional.cell(row,4).value==2023:
   years=[(col,int(regional.cell(row,col).value),'Historical' if col!=7 else 'Base') for col in [3,4,5,7]]
  label=regional.cell(row,2).value
  if label=='Total installed capacity (GW)':metric,scope,unit='installed_capacity','Facility','GW';continue
  if label=='IT installed capacity (GW)':metric,scope,unit='installed_capacity','IT','GW';continue
  if label=='Power usage effectiveness':metric,scope,unit='pue','Facility','ratio';continue
  if label=='Load factor (%)':metric,scope,unit='load_factor','Facility','%';continue
  if label=='Total electricity consumption (TWh)':metric,scope,unit='electricity_consumption','Facility','TWh';continue
  if label=='IT electricity consumption (TWh)':metric,scope,unit='electricity_consumption','IT','TWh';continue
  if label not in REGIONS:continue
  require(metric is not None and len(years)==4,f'Regional header missing before row {row}')
  regional_count+=1
  for col,year,case in years:
   c=regional.cell(row,col);f=fact(regional.title,c.coordinate,label,metric,scope,'All',unit,year,case,c.value)
   if key(f) in index:
    previous=index[key(f)]
    require(previous['value']==f['value'],f'Conflicting World totals: {previous["source_cell"]} and {c.coordinate}')
    overlaps+=1
   else:facts.append(f);index[key(f)]=f
  # Column F has no year label. Never interpret its zeros/errors as observations.
  c=regional.cell(row,6)
  if c.value is not None:issues.append(dict(sheet=regional.title,cell=c.coordinate,raw_value=str(c.value),severity='warning',reason='Excluded: data in a column without a year header'))
 require(regional_count==54,'Regional metric layout changed')
 require(len(facts)==456 and overlaps==24,'Unexpected fact count or World overlap')
 keys=[key(f) for f in facts];require(len(keys)==len(set(keys)),'Duplicate canonical fact keys')
 for f in facts:
  require(f['value']>=0,f'Negative value: {f["source_cell"]}')
  if f['metric']=='pue':require(f['value']>=1,'PUE below 1')
  if f['metric']=='load_factor':require(f['value']<=100,'Load factor above 100%')
  require(f['scenario'] in FUTURE_CASES|{'Historical'},'Missing or unknown scenario')
 lookup={key(f):f['value'] for f in facts}
 for f in facts:
  if f['dc_type']!='All':continue
  if f['metric'] in {'installed_capacity','electricity_consumption'} and f['equipment_scope']=='Facility':
   k=list(key(f));k[2]='IT';it=lookup.get(tuple(k))
   require(it is None or it<=f['value'],'IT exceeds facility total')
  if f['area']=='World' and f['metric'] in {'installed_capacity','electricity_consumption'}:
   components=[]
   for kind in ['Hyperscale','Colocation and service provider','Enterprise']:
    k=list(key(f));k[3]=kind;components.append(lookup[tuple(k)])
   require(abs(sum(components)-f['value'])<=2,'Data-centre type components fail rounding tolerance')
 checks=[{'name':'canonical_fact_keys_unique','result':'PASS'},{'name':'all_labelled_numeric_cells_valid','result':'PASS'},{'name':'world_tables_agree','result':'PASS','overlap_cells':overlaps},{'name':'domain_and_it_scope_checks','result':'PASS'},{'name':'type_totals_within_2_units_source_rounding','result':'PASS'}]
 return facts,issues,checks

SQL='''
CREATE TABLE IF NOT EXISTS source_files(source_id TEXT PRIMARY KEY,edition TEXT NOT NULL,filename TEXT NOT NULL,sha256 TEXT NOT NULL,retrieved_utc TEXT NOT NULL,source_location TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS etl_runs(run_id TEXT PRIMARY KEY,source_id TEXT,status TEXT NOT NULL,started_utc TEXT NOT NULL,finished_utc TEXT,error TEXT,facts_loaded INTEGER NOT NULL DEFAULT 0,warnings INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS facts(source_id TEXT NOT NULL,edition TEXT NOT NULL,area TEXT NOT NULL,geo_level TEXT NOT NULL,parent_area TEXT,metric TEXT NOT NULL,equipment_scope TEXT NOT NULL,dc_type TEXT NOT NULL,unit TEXT NOT NULL,year INTEGER NOT NULL,scenario TEXT NOT NULL,period_type TEXT NOT NULL,value REAL NOT NULL,source_sheet TEXT NOT NULL,source_cell TEXT NOT NULL,PRIMARY KEY(source_id,area,metric,equipment_scope,dc_type,year,scenario));
CREATE TABLE IF NOT EXISTS source_issues(source_id TEXT NOT NULL,sheet TEXT NOT NULL,cell TEXT NOT NULL,raw_value TEXT,severity TEXT NOT NULL,reason TEXT NOT NULL,PRIMARY KEY(source_id,sheet,cell));
CREATE TABLE IF NOT EXISTS active_release(slot INTEGER PRIMARY KEY,source_id TEXT NOT NULL);
CREATE VIEW IF NOT EXISTS current_facts AS SELECT f.* FROM facts f JOIN active_release a ON a.source_id=f.source_id AND a.slot=1;
CREATE VIEW IF NOT EXISTS dashboard_demand AS SELECT * FROM current_facts WHERE metric='electricity_consumption' AND equipment_scope='Facility' AND dc_type='All';
CREATE VIEW IF NOT EXISTS dashboard_efficiency AS SELECT * FROM current_facts WHERE metric IN ('pue','load_factor') AND dc_type='All';
'''
def run(source:Path,edition:str,state:Path,refresh:bool=False):
 state.mkdir(parents=True,exist_ok=True);archive=state/'raw';archive.mkdir(exist_ok=True)
 db=sqlite3.connect(state/'iea_energy.sqlite');db.executescript(SQL)
 run_id=str(uuid.uuid4());started=now();source_id=hashlib.sha256(source.read_bytes()).hexdigest()
 db.execute('INSERT INTO etl_runs(run_id,source_id,status,started_utc) VALUES(?,?,?,?)',(run_id,source_id,'running',started));db.commit()
 prior=db.execute('SELECT 1 FROM source_files WHERE source_id=?',(source_id,)).fetchone()
 if prior and not refresh:
  db.execute('UPDATE etl_runs SET status=?,finished_utc=? WHERE run_id=?',('skipped',now(),run_id));db.commit();db.close()
  return dict(run_id=run_id,status='skipped',reason='Unchanged source hash',source_id=source_id)
 snapshot=archive/(source_id+'.xlsx')
 if not snapshot.exists():shutil.copy2(source,snapshot)
 try:
  facts,issues,checks=normalise(snapshot,source_id,edition)
  with db:
   db.execute('INSERT OR REPLACE INTO source_files VALUES(?,?,?,?,?,?)',(source_id,edition,source.name,source_id,started,str(source.resolve())))
   db.execute('DELETE FROM facts WHERE source_id=?',(source_id,));db.execute('DELETE FROM source_issues WHERE source_id=?',(source_id,))
   fields=list(facts[0]);db.executemany('INSERT INTO facts('+','.join(fields)+') VALUES('+','.join('?' for _ in fields)+')',[[f[k] for k in fields] for f in facts])
   db.executemany('INSERT INTO source_issues VALUES(?,?,?,?,?,?)',[(source_id,i['sheet'],i['cell'],i['raw_value'],i['severity'],i['reason']) for i in issues])
   db.execute('INSERT OR REPLACE INTO active_release VALUES(1,?)',(source_id,))
   db.execute('UPDATE etl_runs SET status=?,finished_utc=?,facts_loaded=?,warnings=? WHERE run_id=?',('completed',now(),len(facts),len(issues),run_id))
  result=dict(run_id=run_id,status='completed',source_id=source_id,edition=edition,facts_loaded=len(facts),warnings=len(issues),checks=checks)
 except Exception as exc:
  db.rollback();db.execute('UPDATE etl_runs SET status=?,finished_utc=?,error=? WHERE run_id=?',('failed',now(),str(exc),run_id));db.commit();db.close();raise
 db.close();(state/'last_success.json').write_text(json.dumps(result,indent=2),encoding='utf-8');return result
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--edition',required=True);p.add_argument('--state',type=Path,default=Path(__file__).resolve().parents[1]/'state');p.add_argument('--force',action='store_true');a=p.parse_args()
 print(json.dumps(run(a.source,a.edition,a.state,a.force),indent=2))
if __name__=='__main__':main()
