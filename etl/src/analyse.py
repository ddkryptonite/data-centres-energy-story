"""Reproduce story calculations from a connector-exported Supabase snapshot."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
snapshot=json.loads((ROOT/'analysis/supabase_snapshot.json').read_text())
facts=snapshot['facts']
assert len(facts)==456
keys=['area','metric','equipment_scope','dc_type','year','scenario']
index={tuple(f[k] for k in keys):f for f in facts}
assert len(index)==len(facts)
def obs(year,scenario='Historical',area='World',metric='electricity_consumption',scope='Facility',kind='All'):
 return index[area,metric,scope,kind,year,scenario]
def val(*args,**kwargs):return obs(*args,**kwargs)['value']
def ref(f):return f"{f['source_sheet']}!{f['source_cell']}"
base=val(2024);future=val(2030,'Base');growth=future-base
regions=[]
for area in sorted({f['area'] for f in facts if f['geo_level']=='region'}):
 a=obs(2024,area=area);b=obs(2030,'Base',area=area)
 regions.append(dict(area=area,twh_2024=a['value'],twh_2030=b['value'],increase_twh=b['value']-a['value'],growth_pct=(b['value']/a['value']-1)*100,world_growth_share_pct=(b['value']-a['value'])/growth*100,world_share_2024_pct=a['value']/base*100,world_share_2030_pct=b['value']/future*100,source_cells=[ref(a),ref(b)]))
regions.sort(key=lambda r:r['increase_twh'],reverse=True)
scenarios=[]
for case in ['Base','Lift-Off','High Efficiency','Headwinds']:
 f=obs(2030,case)
 scenarios.append(dict(scenario=case,twh_2030=f['value'],growth_from_2024_pct=(f['value']/base-1)*100,cagr_2024_2030_pct=((f['value']/base)**(1/6)-1)*100,source_cell=ref(f)))
it24=val(2024,scope='IT');it30=val(2030,'Base',scope='IT')
pue24=val(2024,metric='pue');pue30=val(2030,'Base',metric='pue')
# Exact arithmetic identity using consumption-implied ratios rather than rounded PUE.
# Hold the 2024 facility/IT ratio fixed at 2030 IT demand; then apply ratio change.
counterfactual=it30*(base/it24)
types=[]
for kind in ['Hyperscale','Colocation and service provider','Enterprise']:
 a=obs(2024,kind=kind);b=obs(2030,'Base',kind=kind)
 types.append(dict(type=kind,twh_2024=a['value'],twh_2030=b['value'],increase_twh=b['value']-a['value'],source_cells=[ref(a),ref(b)]))
out=dict(source_id=facts[0]['source_id'],edition=facts[0]['edition'],exported_at=snapshot['exported_at'],demand=dict(twh_2020=val(2020),twh_2024=base,twh_2030_base=future,increase_twh=growth,growth_pct=(future/base-1)*100,cagr_2024_2030_pct=((future/base)**(1/6)-1)*100),regions=regions,scenarios=scenarios,efficiency=dict(pue_2024=pue24,pue_2030_base=pue30,it_twh_2024=it24,it_twh_2030_base=it30,overhead_twh_2024=base-it24,overhead_twh_2030_base=future-it30,constant_2024_ratio_counterfactual_twh=counterfactual,scale_effect_twh=counterfactual-base,ratio_effect_twh=future-counterfactual,arithmetic_method='Scale first: 2030 IT demand at the 2024 facility/IT consumption ratio; ratio effect is the residual. Not a causal estimate or an IEA published savings figure.'),data_centre_types=types,regional_reconciliation=dict(sum_2024=sum(r['twh_2024'] for r in regions),world_2024=base,sum_2030=sum(r['twh_2030'] for r in regions),world_2030=future))
out['regional_reconciliation']['unallocated_2024_twh']=base-sum(r['twh_2024'] for r in regions)
out['regional_reconciliation']['unallocated_2030_twh']=future-sum(r['twh_2030'] for r in regions)
out['regional_reconciliation']['note']='Listed regions do not reconcile to the published World total. Cause not established from this annex; retain World as denominator and show the unallocated difference.'
assert abs(out['efficiency']['scale_effect_twh']+out['efficiency']['ratio_effect_twh']-growth)<1e-8
(ROOT/'analysis/findings.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
print(json.dumps(out,indent=2))
