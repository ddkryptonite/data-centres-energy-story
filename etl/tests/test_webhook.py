import io,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import webhook
import refresh

class WebhookTests(unittest.TestCase):
 def event(self):return {'event_id':'11111111-1111-4111-8111-111111111111','status':'verified'}

 def test_offline_event_survives_and_retry_preserves_id(self):
  with tempfile.TemporaryDirectory() as d:
   with patch.object(webhook,'config',return_value=('http://localhost:5678/webhook/energy-etl','test-secret')),patch.object(webhook,'urlopen',side_effect=OSError('offline')):
    self.assertTrue(webhook.deliver(self.event(),d,None).startswith('queued'))
   sent=[]
   def ack(request,timeout):
    sent.append(json.loads(request.data))
    return io.BytesIO(json.dumps({'accepted':True,'event_id':self.event()['event_id']}).encode())
   with patch.object(webhook,'config',return_value=('http://localhost:5678/webhook/energy-etl','test-secret')),patch.object(webhook,'urlopen',side_effect=ack):
    self.assertEqual(webhook.retry_pending(d,None),['delivered'])
   self.assertEqual(sent,[self.event()])
   self.assertEqual(list((Path(d)/'webhook_outbox').glob('*.json')),[])

 def test_wrong_ack_keeps_event(self):
  with tempfile.TemporaryDirectory() as d,patch.object(webhook,'config',return_value=('http://localhost:5678/webhook/energy-etl','test-secret')),patch.object(webhook,'urlopen',return_value=io.BytesIO(b'{"accepted":true,"event_id":"wrong"}')):
   self.assertIn('acknowledgement missing',webhook.deliver(self.event(),d,None))
   self.assertEqual(len(list((Path(d)/'webhook_outbox').glob('*.json'))),1)

 def test_notification_storage_failure_preserves_verified_refresh(self):
  result={'status':'verified','completed_utc':'test','source_id':'a'*64,'remote_rows':456,'row_count_increase':0,'source_warnings':54,'website_edition_changed':False}
  with tempfile.TemporaryDirectory() as d,patch.object(refresh,'_refresh',return_value=result),patch.object(refresh,'deliver',side_effect=OSError('disk')):
   out=refresh.refresh('input.xlsx','test',None,d,progress=lambda _:None)
   self.assertEqual(out['status'],'verified')
   self.assertIn('not delivered',out['webhook_status'])

 def test_failure_event_excludes_exception_message(self):
  with tempfile.TemporaryDirectory() as d,patch.object(refresh,'_refresh',side_effect=ValueError('private path and token')),patch.object(refresh,'deliver',return_value='delivered') as send:
   with self.assertRaises(ValueError):refresh.refresh('input.xlsx','test',None,d)
   event=send.call_args.args[0]
   self.assertEqual(event['status'],'failed')
   self.assertEqual(event['error_type'],'ValueError')
   self.assertNotIn('private',json.dumps(event))
