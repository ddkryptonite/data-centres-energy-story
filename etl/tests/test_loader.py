import io,json,tempfile,unittest,sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import load_supabase as loader

class LoaderTests(unittest.TestCase):
 def payload(self):
  fact=dict(source_id='a'*64,edition='Test edition',area='World',metric='electricity_consumption',equipment_scope='Facility',dc_type='All',year=2030,scenario='Base',value=946)
  return {'source':{'source_id':'a'*64},'facts':[fact],'issues':[]}

 def test_new_secret_header_and_idempotent_insert(self):
  remote=[];writes=[];payload=self.payload()
  def fake_open(req,timeout):
   self.assertEqual(req.get_header('Apikey'),'sb_secret_test')
   self.assertIsNone(req.get_header('Authorization'))
   if req.data:
    writes.append(True)
    for fact in json.loads(req.data):
     if not remote:remote.append(fact)
    return io.BytesIO(b'')
   return io.BytesIO(json.dumps(remote).encode())
  with tempfile.TemporaryDirectory() as t,patch.object(loader,'read_config',return_value=(loader.PROJECT_URL,'sb_secret_test')),patch.object(loader,'urlopen',side_effect=fake_open):
   first=loader.publish(payload,Path(t));second=loader.publish(payload,Path(t))
   self.assertEqual(first['row_count_increase'],1)
   self.assertEqual(second['row_count_increase'],0)
   self.assertEqual(len(remote),1);self.assertEqual(len(writes),2)
   self.assertEqual(len((Path(t)/'publish_runs.jsonl').read_text().splitlines()),2)

 def test_existing_value_conflict_blocks_write(self):
  payload=self.payload();remote=[dict(payload['facts'][0],value=100)]
  def fake_open(req,timeout):
   self.assertIsNone(req.data,'A conflicting edition must not be written')
   return io.BytesIO(json.dumps(remote).encode())
  with tempfile.TemporaryDirectory() as t,patch.object(loader,'read_config',return_value=(loader.PROJECT_URL,'sb_secret_test')),patch.object(loader,'urlopen',side_effect=fake_open):
   with self.assertRaisesRegex(loader.PublishError,'Remote values'):loader.publish(payload,Path(t))
   self.assertEqual(json.loads((Path(t)/'publish_runs.jsonl').read_text())['status'],'failed')

if __name__=='__main__':unittest.main()
