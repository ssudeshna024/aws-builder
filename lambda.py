import json


def handler(event, context):
    params = event.get("queryStringParameters") or {}
    try:
        weight = float(params.get("weight", 0))
        height_cm = float(params.get("height", 0))
    except (TypeError, ValueError):
        return _resp(400, {"error": "weight and height must be numbers"})

    if weight <= 0 or height_cm <= 0:
        return _resp(400, {"error": "weight and height must be positive"})

    h = height_cm / 100.0
    bmi = round(weight / (h * h), 1)
    if bmi < 18.5:
        category = "Underweight"
    elif bmi < 25:
        category = "Normal"
    elif bmi < 30:
        category = "Overweight"
    else:
        category = "Obese"

    return _resp(200, {"bmi": bmi, "category": category})


def _resp(code, body):
    return {
        "statusCode": code,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body),
    }
