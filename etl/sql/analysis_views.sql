-- Ordinary views: results calculate from Energy on every query.
-- Every join includes source_id. Consumers MUST select a source_id/edition.
-- Growth comparisons intentionally use the 2024 Historical baseline.
CREATE VIEW public.energy_consumption_growth WITH (security_invoker=true) AS
SELECT f.source_id,f.edition,f.area,f.geo_level,f.parent_area,
 f.equipment_scope,f.dc_type,f.year,f.scenario,f.period_type,f.unit,
 f.value AS consumption_twh,b.value AS baseline_2024_twh,
 f.value-b.value AS change_from_2024_twh,
 100*(f.value/b.value-1) AS change_from_2024_pct,
 CASE WHEN f.year>2024 THEN 100*(power(f.value/b.value,1::numeric/(f.year-2024))-1) END AS cagr_from_2024_pct,
 f.source_sheet,f.source_cell,b.source_sheet AS baseline_source_sheet,b.source_cell AS baseline_source_cell
FROM public."Energy" f
LEFT JOIN public."Energy" b ON b.source_id=f.source_id AND b.area=f.area
 AND b.metric=f.metric AND b.equipment_scope=f.equipment_scope AND b.dc_type=f.dc_type
 AND b.year=2024 AND b.scenario='Historical' AND b.value>0
WHERE f.metric='electricity_consumption';

CREATE VIEW public.energy_world_demand WITH (security_invoker=true) AS
SELECT * FROM public.energy_consumption_growth
WHERE area='World' AND equipment_scope='Facility' AND dc_type='All';

CREATE VIEW public.energy_regional_growth WITH (security_invoker=true) AS
SELECT r.*,
 w.consumption_twh AS world_consumption_twh,
 100*r.consumption_twh/nullif(w.consumption_twh,0) AS world_demand_share_pct,
 100*r.change_from_2024_twh/nullif(w.change_from_2024_twh,0) AS world_growth_share_pct
FROM public.energy_consumption_growth r
JOIN public.energy_world_demand w ON w.source_id=r.source_id AND w.year=r.year AND w.scenario=r.scenario
WHERE r.geo_level='region' AND r.equipment_scope='Facility' AND r.dc_type='All';

CREATE VIEW public.energy_efficiency WITH (security_invoker=true) AS
SELECT f.source_id,f.edition,f.area,f.geo_level,f.year,f.scenario,f.period_type,
 f.value AS facility_twh,it.value AS it_twh,f.value-it.value AS non_it_overhead_twh,
 f.value/nullif(it.value,0) AS consumption_implied_pue,p.value AS published_pue,
 f.source_sheet AS facility_source_sheet,f.source_cell AS facility_source_cell,
 it.source_sheet AS it_source_sheet,it.source_cell AS it_source_cell,
 p.source_sheet AS pue_source_sheet,p.source_cell AS pue_source_cell
FROM public."Energy" f
LEFT JOIN public."Energy" it ON it.source_id=f.source_id AND it.area=f.area
 AND it.year=f.year AND it.scenario=f.scenario AND it.dc_type='All'
 AND it.metric='electricity_consumption' AND it.equipment_scope='IT'
LEFT JOIN public."Energy" p ON p.source_id=f.source_id AND p.area=f.area
 AND p.year=f.year AND p.scenario=f.scenario AND p.dc_type='All'
 AND p.metric='pue' AND p.equipment_scope='Facility'
WHERE f.metric='electricity_consumption' AND f.equipment_scope='Facility' AND f.dc_type='All';

CREATE VIEW public.energy_efficiency_change WITH (security_invoker=true) AS
SELECT f.*,b.facility_twh AS baseline_facility_twh,b.it_twh AS baseline_it_twh,
 b.published_pue AS baseline_published_pue,b.non_it_overhead_twh AS baseline_non_it_overhead_twh,
 f.it_twh*b.facility_twh/nullif(b.it_twh,0) AS constant_2024_ratio_counterfactual_twh,
 f.it_twh*b.facility_twh/nullif(b.it_twh,0)-b.facility_twh AS scale_effect_twh,
 f.facility_twh-f.it_twh*b.facility_twh/nullif(b.it_twh,0) AS ratio_effect_twh,
 100*(f.non_it_overhead_twh/nullif(b.non_it_overhead_twh,0)-1) AS overhead_change_pct
FROM public.energy_efficiency f
LEFT JOIN public.energy_efficiency b ON b.source_id=f.source_id AND b.area=f.area
 AND b.year=2024 AND b.scenario='Historical'
WHERE f.year>2024;
COMMENT ON VIEW public.energy_efficiency_change IS 'Scale-first arithmetic decomposition, not a causal savings estimate. Consumption-implied ratios avoid rounded published-PUE mismatch. Non-IT overhead is not cooling alone.';

CREATE VIEW public.energy_type_growth WITH (security_invoker=true) AS
SELECT * FROM public.energy_consumption_growth
WHERE area='World' AND equipment_scope='Facility' AND dc_type<>'All';

CREATE VIEW public.energy_regional_reconciliation WITH (security_invoker=true) AS
SELECT w.source_id,w.edition,w.year,w.scenario,w.period_type,
 w.consumption_twh AS world_twh,count(r.area) AS regions_available,
 sum(r.consumption_twh) AS listed_regions_twh,
 w.consumption_twh-sum(r.consumption_twh) AS unallocated_difference_twh,
 'Cause of difference not established from annex; countries excluded from regional sum.'::text AS interpretation
FROM public.energy_world_demand w
LEFT JOIN public.energy_regional_growth r ON r.source_id=w.source_id AND r.year=w.year AND r.scenario=w.scenario
GROUP BY w.source_id,w.edition,w.year,w.scenario,w.period_type,w.consumption_twh;

CREATE VIEW public.energy_source_summary WITH (security_invoker=true) AS
SELECT source_id,edition,count(*) AS observation_count,count(DISTINCT area) AS geographies,
 min(year) AS first_year,max(year) AS last_year,max(created_at) AS last_loaded_at
FROM public."Energy" GROUP BY source_id,edition;
COMMENT ON VIEW public.energy_source_summary IS 'last_loaded_at is the database load timestamp, not the source publication date. Source hash identifies a workbook, not a verification of publisher identity.';

REVOKE ALL ON public.energy_consumption_growth,public.energy_world_demand,
 public.energy_regional_growth,public.energy_efficiency,public.energy_efficiency_change,
 public.energy_type_growth,public.energy_regional_reconciliation,public.energy_source_summary
 FROM PUBLIC,anon,authenticated;
GRANT SELECT ON public."Energy",public.energy_consumption_growth,public.energy_world_demand,
 public.energy_regional_growth,public.energy_efficiency,public.energy_efficiency_change,
 public.energy_type_growth,public.energy_regional_reconciliation,public.energy_source_summary
 TO service_role;
