"""Publish and verify a validated workbook edition in the existing Energy table."""
import argparse,json,os,sqlite3,math,uuid
from pathlib import Path
from datetime import datetime,timezone
from urllib.request import Request,urlopen
from urllib.error import HTTPError,URLError

PROJECT_URL='https://xjupoljxweiqpfbogqiy.supabase.co'
KEY_FIELDS=('area','metric','equipment_scope','dc_type','year','scenario')
class PublishError(ValueError): pass

def read_config(env_file=None):
 values=dict(os.environ)
 if env_file:
  for line in Path(env_file).read_text(encoding='utf-8-sig').splitlines():
   line=line.strip()
   if not line or line.startswith('#') or '=' not in line:continue
   name,value=line.split('=',1)
   if name in {'SUPABASE_URL','SUPABASE_SERVICE_ROLE_KEY','SUPABASE_SECRET_KEY','SUPABASE_PROJECT_REF'}:
    values[name]=value.strip().strip('\"\'')
 url=values.get('SUPABASE_URL','').rstrip('/')
 key=values.get('SUPABASE_SECRET_KEY') or values.get('SUPABASE_SERVICE_ROLE_KEY')
 expected_ref=values.get('SUPABASE_PROJECT_REF','xjupoljxweiqpfbogqiy')
 if url!='https://'+expected_ref+'.supabase.co':raise PublishError('The Supabase URL must match SUPABASE_PROJECT_REF.')
 if not key or not (key.startswith('sb_secret_') or key.startswith('eyJ')):raise PublishError('A server-only Supabase secret/service-role key is required.')
 return url,key

def build_payload(state:Path,source_id=None):
 db=sqlite3.connect(state/'iea_energy.sqlite');db.row_factory=sqlite3.Row
 try:
  if source_id is None:
   release=db.execute('SELECT source_id FROM active_release WHERE slot=1').fetchone()
   if not release:raise PublishError('No validated local release. Run extraction first.')
   source_id=release['source_id']
  row=db.execute('SELECT * FROM source_files WHERE source_id=?',(source_id,)).fetchone()
  if row is None:raise PublishError('The selected source has not passed local validation.')
  source=dict(row);source['source_location']='IEA workbook supplied by project owner'
  facts=[dict(x) for x in db.execute('SELECT * FROM facts WHERE source_id=?',(source_id,))]
  issues=[{**dict(x),'source_id':source_id} for x in db.execute('SELECT * FROM source_issues WHERE source_id=?',(source_id,))]
  if not facts:raise PublishError('No validated facts found.')
  return dict(source=source,facts=facts,issues=issues)
 finally:db.close()

def publish(payload,state,env_file=None):
 state=Path(state);state.mkdir(parents=True,exist_ok=True)
 report=dict(run_id=str(uuid.uuid4()),started_utc=datetime.now(timezone.utc).isoformat(),source_id=payload['source']['source_id'],status='running',table='Energy')
 def log():
  report['finished_utc']=datetime.now(timezone.utc).isoformat()
  with (state/'publish_runs.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(report)+'\n')
 try:
  url,key=read_config(env_file)
  def api(path,body=None):
   headers={'apikey':key,'Content-Type':'application/json'}
   if key.startswith('eyJ'):headers['Authorization']='Bearer '+key
   if body is not None:headers['Prefer']='resolution=ignore-duplicates,return=minimal'
   req=Request(url+'/rest/v1/'+path,data=json.dumps(body,allow_nan=False).encode() if body is not None else None,headers=headers)
   with urlopen(req,timeout=45) as response:
    raw=response.read();return json.loads(raw) if raw else None
  sid=payload['source']['source_id']
  if len(sid)!=64 or any(c not in '0123456789abcdef' for c in sid):raise PublishError('Invalid source hash.')
  expected={tuple(f[k] for k in KEY_FIELDS):f for f in payload['facts']}
  if len(expected)!=len(payload['facts']):raise PublishError('Duplicate local observation keys.')
  def read():
   rows=api('Energy?source_id=eq.'+sid+'&select=*&limit=1000')
   if not isinstance(rows,list) or len(rows)>=1000:raise PublishError('Unexpected verification response or row limit.')
   return rows
  def compare(rows,complete):
   if complete and len(rows)!=len(expected):raise PublishError('Remote row count does not match the validated edition.')
   for row in rows:
    match=expected.get(tuple(row[k] for k in KEY_FIELDS))
    if match is None:raise PublishError('Remote edition contains an unexpected observation.')
    for field,value in match.items():
     actual=row.get(field)
     if field=='value':
      if not math.isclose(float(actual),float(value),rel_tol=1e-10,abs_tol=1e-9):raise PublishError('Remote values do not match the validated edition.')
     elif actual!=value:raise PublishError('Remote metadata does not match the validated edition.')
  before=read();compare(before,False)
  api('Energy?on_conflict=source_id,area,metric,equipment_scope,dc_type,year,scenario',payload['facts'])
  after=read();compare(after,True)
  report.update(status='verified',facts_submitted=len(expected),remote_rows=len(after),rows_before=len(before),row_count_increase=len(after)-len(before),warnings=len(payload['issues']),website_edition_changed=False)
 except (HTTPError,URLError,TimeoutError) as exc:
  report.update(status='failed',error=f'HTTP {exc.code}' if isinstance(exc,HTTPError) else 'Network request failed; remote state must be checked before retrying.')
  log();raise PublishError(report['error']) from None
 except Exception as exc:
  report.update(status='failed',error=str(exc) if isinstance(exc,PublishError) else 'Unexpected validation or configuration error.')
  log();raise PublishError(report['error']) from None
 log();return report

def main():
 p=argparse.ArgumentParser();p.add_argument('--state',type=Path,required=True);p.add_argument('--env-file',type=Path);p.add_argument('--source-id');p.add_argument('--payload-out',type=Path);a=p.parse_args()
 try:
  payload=build_payload(a.state,a.source_id)
  if a.payload_out:a.payload_out.write_text(json.dumps(payload,indent=2),encoding='utf-8');print('Validated payload exported:',len(payload['facts']),'facts');return
  print(json.dumps(publish(payload,a.state,a.env_file),indent=2))
 except PublishError as exc:raise SystemExit(str(exc)) from None
if __name__=='__main__':main()

