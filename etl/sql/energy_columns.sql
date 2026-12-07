-- Extend the existing empty Energy table; preserve its identity and RLS.
ALTER TABLE public."Energy"
 ADD COLUMN source_id text NOT NULL,
 ADD COLUMN edition text NOT NULL,
 ADD COLUMN area text NOT NULL,
 ADD COLUMN geo_level text NOT NULL CHECK (geo_level IN ('world','region','country')),
 ADD COLUMN parent_area text,
 ADD COLUMN metric text NOT NULL CHECK (metric IN ('installed_capacity','pue','load_factor','electricity_consumption')),
 ADD COLUMN equipment_scope text NOT NULL CHECK (equipment_scope IN ('Facility','IT')),
 ADD COLUMN dc_type text NOT NULL,
 ADD COLUMN unit text NOT NULL CHECK (unit IN ('GW','ratio','%','TWh')),
 ADD COLUMN year integer NOT NULL CHECK (year BETWEEN 2000 AND 2100),
 ADD COLUMN scenario text NOT NULL CHECK (scenario IN ('Historical','Base','Lift-Off','High Efficiency','Headwinds')),
 ADD COLUMN period_type text NOT NULL CHECK (period_type IN ('historical_estimate','scenario','exploratory_scenario')),
 ADD COLUMN value numeric NOT NULL CHECK (value >= 0 AND value::text NOT IN ('NaN','Infinity','-Infinity')),
 ADD COLUMN source_sheet text NOT NULL,
 ADD COLUMN source_cell text NOT NULL,
 ADD CONSTRAINT energy_observation_unique UNIQUE (source_id,area,metric,equipment_scope,dc_type,year,scenario),
 ADD CONSTRAINT energy_pue_valid CHECK (metric <> 'pue' OR value >= 1),
 ADD CONSTRAINT energy_load_factor_valid CHECK (metric <> 'load_factor' OR value <= 100);
COMMENT ON TABLE public."Energy" IS 'IEA Energy and AI annex observations. Edition-specific data; data centres are not equivalent to AI-only demand. Geography includes nested countries; do not sum countries with their parent regions. 2035 scenarios are exploratory.';
