import json
import os
import requests

VARIETIES = {
    "Cabernet Sauvignon": {"frost": -22, "sat": 2900, "drought": "medium"},
    "Merlot": {"frost": -20, "sat": 2700, "drought": "high"},
    "Riesling": {"frost": -24, "sat": 2500, "drought": "low"},
    "Chardonnay": {"frost": -22, "sat": 2600, "drought": "medium"},
    "Pinot Noir": {"frost": -26, "sat": 2400, "drought": "low"},
}

def handler(event, context):
    event = event or {}
    params = event.get("queryStringParameters") or {}
    
    region = params.get("region", "Неизвестный регион")
    variety = params.get("variety", "Merlot")
    temp = params.get("temp", "20")
    precip = params.get("precip", "0")
    wind = params.get("wind", "2")
    soil_temp = params.get("soil_temp", "15")

    GPT_API_KEY = os.environ.get("GPT_API_KEY", "")
    FOLDER_ID = os.environ.get("FOLDER_ID", "")
    
    v = VARIETIES.get(variety, {})
    frost = v.get("frost", "")
    sat = v.get("sat", "")
    drought = v.get("drought", "")

    prompt = (
        f"Регион: {region}\n"
        f"Температура воздуха: {temp}°C\n"
        f"Осадки: {precip} мм\n"
        f"Ветер: {wind} м/с\n"
        f"Температура почвы: {soil_temp}°C\n"
        f"Сорт винограда: {variety}\n"
        f"Морозостойкость сорта: {frost}°C\n"
        f"Требуемая сумма активных температур: {sat}°C\n"
        f"Засухоустойчивость: {drought}\n\n"
        "Дай 3 кратких и конкретных рекомендации по уходу за виноградником в текущих условиях. "
        "Отвечай кратко, не более 5 предложений."
    )

    try:
        response = requests.post(
            "https://llm.api.cloud.yandex.net/foundationModels/v1/completion",
            headers={"Authorization": f"Api-Key {GPT_API_KEY}", "Content-Type": "application/json"},
            json={
                "modelUri": f"gpt://{FOLDER_ID}/yandexgpt/latest",
                "completionOptions": {"stream": False, "temperature": 0.7, "maxTokens": 500},
                "messages": [
                    {"role": "system", "text": "Ты — опытный агроном-виноградарь. Твоя задача — давать практические советы."},
                    {"role": "user", "text": prompt}
                ],
            },
            timeout=30
        )
        response.raise_for_status()
        result = response.json()
        advice = result.get("result", {}).get("alternatives", [{}])[0].get("message", {}).get("text", "Не удалось сгенерировать ответ.")
        
        return {"statusCode": 200, "headers": {"Content-Type": "application/json"}, "body": json.dumps({"region": region, "variety": variety, "advice": advice}, ensure_ascii=False)}
    except Exception as e:
        return {"statusCode": 500, "headers": {"Content-Type": "application/json"}, "body": json.dumps({"error": str(e)}, ensure_ascii=False)}