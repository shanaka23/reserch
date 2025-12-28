import requests
import json

URL = "http://localhost:8000/predict-price"
PAYLOAD = {"ticker": "COMB"}

try:
    print(f"Testing {URL} with {PAYLOAD}...")
    r = requests.post(URL, json=PAYLOAD, timeout=60)
    print(f"Status Code: {r.status_code}")
    if r.status_code == 200:
        data = r.json()
        print(f"Keys in response: {list(data.keys())}")
        print(f"Forecast length: {len(data.get('forecast', []))}")
        print(f"History length: {len(data.get('history', []))}")
        print(f"Metrics: {data.get('metrics')}")
        if data.get('forecast'):
            print(f"Sample Forecast: {data['forecast'][0]}")
    else:
        print(f"Error: {r.text}")
except Exception as e:
    print(f"Exception: {e}")
