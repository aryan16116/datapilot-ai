import os

import httpx

key = os.getenv("GEMINI_API_KEY", "")
model = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
contents = [{"parts": [{"text": 'Reply with ONLY this JSON object: {"ok": true}'}]}]
schema = {"type": "object", "properties": {"ok": {"type": "boolean"}}, "required": ["ok"]}

variants = {
    "A classic responseMimeType": {"responseMimeType": "application/json"},
    "B responseFormat APPLICATION_JSON": {"responseFormat": {"text": {"mimeType": "APPLICATION_JSON"}}},
    "C responseFormat + schema": {"responseFormat": {"text": {"mimeType": "application/json", "schema": schema}}},
    "D classic + schema": {"responseMimeType": "application/json", "responseJsonSchema": schema},
    "E no config (prompt only)": None,
}

print("key set:", bool(key), "| model:", model)
for name, config in variants.items():
    body: dict = {"contents": contents}
    if config is not None:
        body["generationConfig"] = config
    try:
        r = httpx.post(url, json=body, headers={"x-goog-api-key": key}, timeout=30)
        print(f"\n[{name}] status {r.status_code}")
        print(r.text[:300].replace("\n", " "))
    except httpx.HTTPError as exc:
        print(f"\n[{name}] network error: {type(exc).__name__}")