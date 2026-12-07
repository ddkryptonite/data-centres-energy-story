"""Compare exported live SQL view results with independent Python findings."""
import json,math
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'analysis'
sql=json.loads((root/'sql_view_results.json').read_text())
py=json.loads((root/'findings.json').read_text())
checks=[]
def same(label,a,b):
 assert a is not None and b is not None and math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-8),(label,a,b)
 checks.append(label)
for p in py['scenarios']:
 s=next(r for r in sql['world'] if r['year']==2030 and r['scenario']==p['scenario'])
 for sk,pk in [('consumption_twh','twh_2030'),('change_from_2024_pct','growth_from_2024_pct'),('cagr_from_2024_pct','cagr_2024_2030_pct')]:same(p['scenario']+' '+sk,s[sk],p[pk])
for p in py['regions']:
 s=next(r for r in sql['regions'] if r['area']==p['area'])
 for sk,pk in [('consumption_twh','twh_2030'),('baseline_2024_twh','twh_2024'),('change_from_2024_twh','increase_twh'),('world_growth_share_pct','world_growth_share_pct'),('world_demand_share_pct','world_share_2030_pct')]:same(p['area']+' '+sk,s[sk],p[pk])
s=sql['efficiency'][0];p=py['efficiency']
for sk,pk in [('published_pue','pue_2030_base'),('baseline_published_pue','pue_2024'),('it_twh','it_twh_2030_base'),('non_it_overhead_twh','overhead_twh_2030_base'),('constant_2024_ratio_counterfactual_twh','constant_2024_ratio_counterfactual_twh'),('scale_effect_twh','scale_effect_twh'),('ratio_effect_twh','ratio_effect_twh')]:same('efficiency '+sk,s[sk],p[pk])
for p in py['data_centre_types']:
 s=next(r for r in sql['types'] if r['dc_type']==p['type'])
 same(p['type']+' increase',s['change_from_2024_twh'],p['increase_twh'])
for s in sql['reconciliation']:
 same(str(s['year'])+' reconciliation',s['unallocated_difference_twh'],py['regional_reconciliation']['unallocated_'+str(s['year'])+'_twh'])
security=sql.get('security',[])
if security:assert len(security)==8
for s in security:
 assert 'security_invoker=true' in s['options'] and not s['anon_select'] and not s['authenticated_select'] and s['service_select'],s
assert sql['sources'][0]['source_id']==py['source_id'] and sql['sources'][0]['observation_count']==456
result={'status':'PASS','numeric_comparisons':len(checks),'secured_views_checked':len(security),'observation_count':456,'checks':checks}
(root/'view_verification.json').write_text(json.dumps(result,indent=2))
print(f"PASS: {len(checks)} SQL/Python numeric comparisons; {len(security)} view security records checked; 456 observations.")

