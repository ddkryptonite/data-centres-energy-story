import importlib.util,sqlite3,tempfile,unittest,os
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('etl',ROOT/'src/etl.py');etl=importlib.util.module_from_spec(spec);spec.loader.exec_module(etl)
SOURCE=Path(os.environ.get('IEA_WORKBOOK',str(ROOT/'data/Data_annex_Energy_and_AI.xlsx')))
def mutate(source,target,cell,value):
 with ZipFile(source) as src,ZipFile(target,'w') as dst:
  for name in src.namelist():
   data=src.read(name)
   if name=='xl/worksheets/sheet1.xml':
    xml=ET.fromstring(data);ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    node=xml.find(f'.//m:c[@r="{cell}"]/m:v',ns);assert node is not None;node.text=str(value);data=ET.tostring(xml)
   dst.writestr(name,data)
@unittest.skipUnless(SOURCE.is_file(),'Set IEA_WORKBOOK to run the source-workbook checks')
class PipelineTests(unittest.TestCase):
 def test_idempotency_and_failed_release(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);state=root/'state'
   first=etl.run(SOURCE,'IEA 2025',state)
   self.assertEqual(first['facts_loaded'],456);self.assertEqual(first['warnings'],54)
   self.assertEqual(etl.run(SOURCE,'IEA 2025',state)['status'],'skipped')
   db=sqlite3.connect(state/'iea_energy.sqlite');before=db.execute('SELECT source_id FROM active_release').fetchone()[0];db.close()
   broken=root/'broken.xlsx';mutate(SOURCE,broken,'F24',-100)
   with self.assertRaises(etl.ValidationError):etl.run(broken,'Invalid test',state)
   db=sqlite3.connect(state/'iea_energy.sqlite')
   self.assertEqual(db.execute('SELECT source_id FROM active_release').fetchone()[0],before)
   self.assertEqual(db.execute('SELECT count(*) FROM facts').fetchone()[0],456)
   self.assertEqual(db.execute("SELECT count(*) FROM etl_runs WHERE status='failed'").fetchone()[0],1)
   self.assertEqual(db.execute("SELECT count(*) FROM source_issues WHERE raw_value='#REF!'").fetchone()[0],18)
   db.close()
 def test_world_conflict_rejected(self):
  with tempfile.TemporaryDirectory() as t:
   source=Path(t)/'conflict.xlsx';mutate(SOURCE,source,'H24',999)
   with self.assertRaisesRegex(etl.ValidationError,'Conflicting World totals'):etl.normalise(source,'test','Invalid test')
if __name__=='__main__':unittest.main()

