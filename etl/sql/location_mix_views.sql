CREATE VIEW public.energy_location_demand WITH (security_invoker=true) AS
SELECT r.*,w.consumption_twh AS world_consumption_twh,
 100*r.consumption_twh/nullif(w.consumption_twh,0) AS world_demand_share_pct
FROM public.energy_consumption_growth r
JOIN public.energy_world_demand w ON w.source_id=r.source_id AND w.year=r.year AND w.scenario=r.scenario
WHERE r.geo_level IN ('region','country') AND r.equipment_scope='Facility' AND r.dc_type='All';
COMMENT ON VIEW public.energy_location_demand IS 'Region and country observations for a schematic location map. Country observations are nested in regions; layers must not be added together. Coordinates are display anchors, not data-centre sites.';

CREATE VIEW public.energy_type_mix WITH (security_invoker=true) AS
SELECT t.*,w.consumption_twh AS world_consumption_twh,
 100*t.consumption_twh/nullif(w.consumption_twh,0) AS world_demand_share_pct
FROM public.energy_type_growth t
JOIN public.energy_world_demand w ON w.source_id=t.source_id AND w.year=t.year AND w.scenario=t.scenario;
COMMENT ON VIEW public.energy_type_mix IS 'Data-centre type mix, with each share calculated against the same source/year/scenario world facility demand. Historical and projected endpoints remain distinct.';
REVOKE ALL ON public.energy_location_demand,public.energy_type_mix FROM PUBLIC,anon,authenticated;
GRANT SELECT ON public.energy_location_demand,public.energy_type_mix TO service_role;
