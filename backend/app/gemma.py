"""Free hosted Gemma through the Gemini API's GenerateContent endpoint."""

import httpx
from fastapi import HTTPException

from .providers import guidance_text

GEMMA_API_URL = "https://generativelanguage.googleapis.com/v1beta"
HOSTED_MODELS = {"gemma-4-26b-a4b-it", "gemma-4-31b-it"}
SYSTEM_INSTRUCTION = (
    "You are a car buying guide for India. Use a declared tool for any valuation, recommendation, "
    "comparison, historical market statistic, resale scenario or calculation. "
    "Ask for required inputs that the user hasn't supplied. "
    "Historical listing prices and mileage scenarios are indicative; never claim live quotes. "
    "Limit capabilities to the declared tools and never claim account or photo access. "
    "Do not guess vehicle specifications. Avoid monetary amounts and numbers in prose. "
    "The application displays verified tool results separately."
)


class GemmaChat:
    def __init__(self, config):
        self.version = config.llm_model
        self.key = config.llm_key
        self.url = f"{GEMMA_API_URL}/models/{self.version}:generateContent"

    def status(self):
        return {"state": "available", "version": self.version, "message": "Hosted Gemma assistant"}

    def answer(self, history, tools):
        declarations = [
            {
                "name": name,
                "description": function.__doc__,
                "parametersJsonSchema": schema.model_json_schema(),
            }
            for name, (schema, function) in tools.items()
        ]
        payload = {
            "systemInstruction": {"parts": [{"text": SYSTEM_INSTRUCTION}]},
            "contents": [
                {"role": "user" if entry["role"] == "user" else "model", "parts": [{"text": entry["content"]}]}
                for entry in history[-12:]
            ],
            "tools": [{"functionDeclarations": declarations}],
            "generationConfig": {"maxOutputTokens": 600, "thinkingConfig": {"thinkingLevel": "MINIMAL"}},
        }
        with httpx.Client(timeout=httpx.Timeout(42, connect=5), follow_redirects=False) as client:
            response = client.post(self.url, headers={"x-goog-api-key": self.key}, json=payload)
            response.raise_for_status()

        candidate = next(iter(response.json().get("candidates") or []), {})
        parts = candidate.get("content", {}).get("parts", [])
        calls = [part["functionCall"] for part in parts if "functionCall" in part][:3]
        results = []
        for call in calls:
            name = call.get("name")
            try:
                schema, function = tools[name]
                result = function(schema.model_validate(call.get("args") or {}))
                results.append({"tool": name, "data": result})
            except (KeyError, TypeError, ValueError, HTTPException):
                continue

        content = " ".join(part.get("text", "") for part in parts if not part.get("thought")).strip()
        if calls:
            content = "See the application results below." if results else "Check the vehicle specifications or calculation inputs and try again."
        if not candidate and not results:
            content = "I couldn’t answer that question. Try rephrasing it around a vehicle or buying decision."
        return {"message": guidance_text(content, results), "results": results, "model_version": self.version}
