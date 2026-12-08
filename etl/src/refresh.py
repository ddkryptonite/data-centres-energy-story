"""Manual source refresh: validate, publish, verify, and retain review metadata."""
import argparse,json,uuid
from pathlib import Path
from datetime import datetime,timezone
import etl
from load_supabase import build_payload,publish
from webhook import deliver

def _refresh(source,edition,env_file,state,progress=print):
 source=Path(source);state=Path(state)
 if not source.is_file() or source.suffix.lower()!='.xlsx':raise ValueError('Choose an existing .xlsx workbook downloaded from IEA.')
 if not edition.strip():raise ValueError('Enter the workbook edition.')
 progress('Extracting and validating the workbook…')
 extraction=etl.run(source,edition.strip(),state)
 # Select the requested workbook hash explicitly: an unchanged older workbook
 # must never cause the loader to publish a different locally active release.
 payload=build_payload(state,extraction['source_id'])
 progress('Checking Supabase, loading the edition and verifying every record…')
 loaded=publish(payload,state,env_file)
 result={'status':'verified','completed_utc':datetime.now(timezone.utc).isoformat(),'filename':source.name,'edition':payload['source']['edition'],'source_id':extraction['source_id'],'extraction_status':extraction['status'],'remote_rows':loaded['remote_rows'],'row_count_increase':loaded['row_count_increase'],'source_warnings':len(payload['issues']),'website_edition_changed':False,'review_required':'Compare the new edition and source warnings before switching the story source hash.'}
 (state/'last_refresh.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
 progress('Verified. The published story still uses its reviewed source edition.')
 return result

def refresh(source,edition,env_file,state,progress=print):
 event={'schema_version':1,'event_id':str(uuid.uuid4()),'event_type':'energy.refresh.completed','edition':edition.strip()[:120],'is_test':False}
 try:
  result=_refresh(source,edition,env_file,state,progress)
 except Exception as exc:
  event.update(status='failed',completed_utc=datetime.now(timezone.utc).isoformat(),error_type=type(exc).__name__,review_required=True)
  # Exception messages can contain paths or upstream data, so send only the class.
  try:deliver(event,state,env_file)
  except OSError:pass
  raise
 event.update({k:result[k] for k in ('status','completed_utc','source_id','remote_rows','row_count_increase','source_warnings','website_edition_changed')})
 event['review_required']=True
 try:result['webhook_status']=deliver(event,state,env_file)
 except OSError:result['webhook_status']='not delivered: local outbox unavailable'
 result['event_id']=event['event_id']
 (Path(state)/'last_refresh.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
 progress('n8n notification: '+result['webhook_status'])
 return result

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--edition',required=True);p.add_argument('--env-file',type=Path,required=True);p.add_argument('--state',type=Path,default=Path(__file__).resolve().parents[1]/'state');a=p.parse_args()
 print(json.dumps(refresh(a.source,a.edition,a.env_file,a.state),indent=2))
