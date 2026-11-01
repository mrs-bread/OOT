import pandas as pd
import boto3
import io
import datetime
from clickhouse_driver import Client

CH_HOST = "<YOUR_FQDN_CLICKHOUSE>"
CH_USER = "admin"
CH_PASS = "<YOUR_PASSWORD>"
CH_DB = "vineyard"
S3_KEY = "<YOUR_S3_KEY>"
S3_SECRET = "<YOUR_S3_SECRET>"
BUCKET = "vineyard-weather-archive-balashov"

print("Подключаемся к ClickHouse...")
client = Client(host=CH_HOST, port=9440, user=CH_USER, password=CH_PASS, database=CH_DB, secure=True, ca_certs="/tmp/YandexCA.pem")

client.execute("""CREATE TABLE IF NOT EXISTS weather_fact (region_code String, region_name String, recorded_at DateTime, temp_2m Float64, precipitation Float64, wind_speed Float64, soil_temp Float64, source String) ENGINE = MergeTree() ORDER BY (region_code, recorded_at);""")
client.execute("""CREATE TABLE IF NOT EXISTS yield_forecast (region_code String, variety String, year UInt16, forecast_yield Float64, model_version String, created_at DateTime DEFAULT now()) ENGINE = MergeTree() ORDER BY (region_code, variety, year);""")
client.execute("""CREATE TABLE IF NOT EXISTS varieties_dim (name String, frost_resistance Int32, heat_sum_required Int32, drought_tolerance String) ENGINE = MergeTree() ORDER BY name;""")

varieties = [('Cabernet Sauvignon', -22, 2900, 'Средняя'), ('Merlot', -22, 2700, 'Средняя'), ('Riesling', -24, 2500, 'Низкая'), ('Chardonnay', -20, 2600, 'Низкая'), ('Pinot Noir', -22, 2400, 'Низкая')]
client.execute('INSERT INTO varieties_dim VALUES', varieties)

s3 = boto3.client('s3', endpoint_url='https://storage.yandexcloud.net', aws_access_key_id=S3_KEY, aws_secret_access_key=S3_SECRET)
obj = s3.get_object(Bucket=BUCKET, Key='models/dataset.csv')
df = pd.read_csv(io.BytesIO(obj['Body'].read()))

forecasts = [(str(row['region_code']), str(row['variety']), int(row['year']), float(row['yield_t_ha']), 'v1') for _, row in df.iterrows()]
client.execute('INSERT INTO yield_forecast (region_code, variety, year, forecast_yield, model_version) VALUES', forecasts)

weather_data = df.groupby(['region_code', 'year']).first().reset_index()
weather_rows = []
for _, row in weather_data.iterrows():
    dt = datetime.datetime(int(row['year']), 6, 1, 12, 0, 0)
    weather_rows.append((str(row['region_code']), str(row['region_code']), dt, float(row['avg_temp_veg']), float(row['sum_precip']), float(row['wind_avg']), float(row['soil_temp_avg']), 'openmeteo'))
client.execute('INSERT INTO weather_fact (region_code, region_name, recorded_at, temp_2m, precipitation, wind_speed, soil_temp, source) VALUES', weather_rows)
print("Готово!")