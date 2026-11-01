import json, os, requests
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
        "source": "openmeteo",
        "temp_2m": data.get("temperature_2m"),
        "precipitation": data.get("precipitation"),
        "wind_speed": data.get("wind_speed_10m"),
        "soil_temp_0cm": data.get("soil_temperature_0cm"),
        "humidity": data.get("relative_humidity_2m"),
        "timestamp": data.get("time"),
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
            "source": "yandex",
            "temp_2m": fact.get("temp"),
            "feels_like": fact.get("feels_like"),
            "wind_speed": fact.get("wind_speed"),
            "pressure_mm": round(fact.get("pressure_pa", 0) * 0.750062, 1),
            "humidity": fact.get("humidity"),
            "condition": fact.get("condition"),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    except Exception as e:
        return {"source": "yandex", "error": str(e)}

def handler(event, context):
    event = event or {}
    params = event.get("queryStringParameters") or {}
    region_filter = params.get("region")
    results = {}
    
    for code, info in REGIONS.items():
        if region_filter and code != region_filter:
            continue
            
        region_data = {
            "region_code": code,
            "region_name": info["name"],
            "coordinates": {"lat": info["lat"], "lon": info["lon"]},
            "collected_at": datetime.now(timezone.utc).isoformat(),
            "sources": {}
        }
        
        try:
            region_data["sources"]["openmeteo"] = get_openmeteo_weather(info["lat"], info["lon"])
        except Exception as e:
            region_data["sources"]["openmeteo"] = {"error": str(e)}
            
        region_data["sources"]["yandex"] = get_yandex_weather(info["lat"], info["lon"])
        results[code] = region_data

    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(results, ensure_ascii=False, indent=2),
    }