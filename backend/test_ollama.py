
import requests
import json

url = "http://localhost:11434/api/chat"

payload = {
    "model": "qwen3:4b",
    "messages": [
        {
            "role": "user",
            "content": "You are an agent in ORVIA. Say hello in one sentence."
        }
    ],
    "stream": False
}

try:
    response = requests.post(url, json=payload, timeout=120)

    print("HTTP Status:", response.status_code)
    print("Raw Response:")
    print(response.text)

    response.raise_for_status()

    data = response.json()

    if "message" in data:
        print("\nQWEN RESPONSE:")
        print(data["message"]["content"])
    else:
        print("\nUnexpected response structure.")

except requests.exceptions.RequestException as error:
    print("Connection/API error:", error)

except json.JSONDecodeError:
    print("The server did not return valid JSON.")
