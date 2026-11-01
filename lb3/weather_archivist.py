import json, os, requests, boto3
from datetime import datetime, timezone

REGIONS = {
    "anapa": {"lat": 45.0, "lon": 37.3},
    "rostov": {"lat": 47.2, "lon": 39.7},
    "stavropol": {"lat": 45.0, "lon": 41.9},
    "simferopol": {"lat": 44.9, "lon": 34.1},
    "derbent": {"lat": 42.1, "lon": 48.3},
}

START_YEAR = 2015
END_YEAR = 2024

def handler(event, context):
    s3 = boto3.client(
        "s3", endpoint_url="https://storage.yandexcloud.net",
        aws_access_key_id=os.environ["S3_KEY_ID"], aws_secret_access_key=os.environ["S3_SECRET"]
    )
    
    results = {}
    for code, info in REGIONS.items():
        for year in range(START_YEAR, END_YEAR + 1):
            key = f"{code}_{year}"
            try:
                url = f"https://archive-api.open-meteo.com/v1/archive?latitude={info['lat']}&longitude={info['lon']}&start_date={year}-01-01&end_date={year}-12-31&hourly=temperature_2m,precipitation,wind_speed_10m,soil_temperature_0cm"
                resp = requests.get(url, timeout=30)
                resp.raise_for_status()
                
                s3_key = f"archive/{code}/{year}.json"
                s3.put_object(
                    Bucket="vineyard-weather-archive-balashov", 
                    Key=s3_key, 
                    Body=resp.text, 
                    ContentType="application/json"
                )
                results[key] = "OK"
            except Exception as e:
                results[key] = f"ERROR: {str(e)}"
                
    return {"statusCode": 200, "body": json.dumps(results, ensure_ascii=False)}