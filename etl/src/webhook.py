"""Durable local outbox for optional n8n notifications; never includes credentials."""
import json, os
from pathlib import Path
from urllib.request import Request, urlopen

def config(env_file):
 values=dict(os.environ)
 if env_file and Path(env_file).is_file():
  for line in Path(env_file).read_text(encoding='utf-8-sig').splitlines():
   if '=' in line and not line.lstrip().startswith('#'):
    k,v=line.split('=',1)
    if k.strip() in ('ENERGY_WEBHOOK_URL','ENERGY_WEBHOOK_TOKEN'):values[k.strip()]=v.strip().strip('\"\'')
 return values.get('ENERGY_WEBHOOK_URL'),values.get('ENERGY_WEBHOOK_TOKEN')

def deliver(event,state,env_file):
 """Persist before sending. Retrying the same event preserves its event_id."""
 state=Path(state);outbox=state/'webhook_outbox';outbox.mkdir(parents=True,exist_ok=True)
 path=outbox/(event['event_id']+'.json')
 path.write_text(json.dumps(event,indent=2),encoding='utf-8')
 try:
  url,token=config(env_file)
  if not url or not token:return 'queued: webhook not configured'
  # This integration is deliberately local; never forward metadata to an arbitrary URL.
  if url!='http://localhost:5678/webhook/energy-etl':return 'queued: unsupported webhook URL'
  request=Request(url,data=json.dumps(event).encode(),headers={'Content-Type':'application/json','X-Energy-Token':token})
  with urlopen(request,timeout=8) as response:
   result=json.loads(response.read())
   if result.get('event_id')!=event['event_id'] or result.get('accepted') is not True:
    return 'queued: acknowledgement missing'
  path.unlink()
  return 'delivered'
 except Exception:
  return 'queued: delivery unavailable'

def retry_pending(state,env_file):
 return [deliver(json.loads(p.read_text(encoding='utf-8')),state,env_file)
         for p in sorted((Path(state)/'webhook_outbox').glob('*.json'))]
