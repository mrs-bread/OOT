CREATE TABLE IF NOT EXISTS weather_fact (
    region_code String, region_name String, recorded_at DateTime,
    temp_2m Float64, precipitation Float64, wind_speed Float64, soil_temp Float64, source String
) ENGINE = MergeTree() ORDER BY (region_code, recorded_at);

CREATE TABLE IF NOT EXISTS yield_forecast (
    region_code String, variety String, year UInt16,
    forecast_yield Float64, model_version String, created_at DateTime DEFAULT now()
) ENGINE = MergeTree() ORDER BY (region_code, variety, year);

CREATE TABLE IF NOT EXISTS varieties_dim (
    name String, frost_resistance Int32, heat_sum_required Int32, drought_tolerance String
) ENGINE = MergeTree() ORDER BY name;