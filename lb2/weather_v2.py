import json, os, requests, psycopg2, boto3
from datetime import datetime, timezone

REGIONS = {
    "anapa": {"lat": 45.0, "lon": 37.3, "name": "Краснодарский край"},
    "rostov": {"lat": 47.2, "lon": 39.7, "name": "Ростовская обл."},
    "stavropol": {"lat": 45.0, "lon": 41.9, "name": "Ставропольский край"},
    "simferopol": {"lat": 44.9, "lon": 34.1, "name": "Республика Крым"},
    "derbent": {"lat": 42.1, "lon": 48.3, "name": "Республика Дагестан"},
}

def get_openmeteo_weather(lat, lon):
    url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,precipitation,wind_speed_10m,soil_temperature_0cm,relative_humidity_2m"
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    data = resp.json().get("current", {})
    return {
        "source": "openmeteo", "temp_2m": data.get("temperature_2m"),
        "precipitation": data.get("precipitation"), "wind_speed": data.get("wind_speed_10m"),
        "soil_temp_0cm": data.get("soil_temperature_0cm"), "humidity": data.get("relative_humidity_2m"),
    }

def get_yandex_weather(lat, lon):
    api_key = os.environ.get("YANDEX_WEATHER_API_KEY", "")
    if not api_key: return {"source": "yandex", "error": "API-ключ не задан"}
    url = "https://api.weather.yandex.ru/v2/forecast"
    headers = {"X-Yandex-Weather-Key": api_key}
    params = {"lat": lat, "lon": lon, "lang": "ru_RU", "limit": 1}
    try:
        resp = requests.get(url, headers=headers, params=params, timeout=10)
        resp.raise_for_status()
        fact = resp.json().get("fact", {})
        return {
            "source": "yandex", "temp_2m": fact.get("temp"), "feels_like": fact.get("feels_like"),
            "wind_speed": fact.get("wind_speed"), "pressure_mm": round(fact.get("pressure_pa", 0) * 0.750062, 1),
            "humidity": fact.get("humidity"), "condition": fact.get("condition"),
        }
    except Exception as e:
        return {"source": "yandex", "error": str(e)}

def save_to_db(code, name, data):
    try:
        conn = psycopg2.connect(
            host=os.environ["PG_HOST"], port="6432", dbname="vineyard",
            user="vineyard_user", password=os.environ["PG_PASSWORD"], 
            connect_timeout=5, sslmode="require"
        )
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO weather_data 
            (region_code, region_name, temp_2m, feels_like, humidity, pressure_mm, wind_speed, precipitation, soil_temp_0cm, source)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (code, name, data.get("temp_2m"), data.get("feels_like"), data.get("humidity"), 
              data.get("pressure_mm"), data.get("wind_speed"), data.get("precipitation"), data.get("soil_temp_0cm"), data.get("source")))
        conn.commit()
        cur.close()
        conn.close()
    except Exception as e:
        print(f"DB Error: {e}")

def save_to_s3(code, data):
    try:
        s3 = boto3.client(
            "s3", endpoint_url="https://storage.yandexcloud.net",
            aws_access_key_id=os.environ["S3_KEY_ID"], aws_secret_access_key=os.environ["S3_SECRET"]
        )
        now = datetime.now(timezone.utc)
        key = f"{code}/{now.strftime('%Y-%m-%d')}.json"
        s3.put_object(Bucket="vineyard-weather-archive-balashov", Key=key, Body=json.dumps(data, ensure_ascii=False), ContentType="application/json")
    except Exception as e:
        print(f"S3 Error: {e}")

def handler(event, context):
    event = event or {}
    params = event.get("queryStringParameters") or {}
    region_filter = params.get("region")
    results = {}
    
    for code, info in REGIONS.items():
        if region_filter and code != region_filter: continue
        
        region_data = {"region_code": code, "region_name": info["name"], "sources": {}}
        
        om_data = get_openmeteo_weather(info["lat"], info["lon"])
        region_data["sources"]["openmeteo"] = om_data
        save_to_db(code, info["name"], om_data)
        
        ya_data = get_yandex_weather(info["lat"], info["lon"])
        region_data["sources"]["yandex"] = ya_data
        if "error" not in ya_data: save_to_db(code, info["name"], ya_data)
            
        save_to_s3(code, region_data)
        results[code] = region_data

    return {"statusCode": 200, "body": json.dumps(results, ensure_ascii=False)}