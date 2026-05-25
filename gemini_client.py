import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request


DEFAULT_MODEL = "gemini-2.5-flash"
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}
MAX_RETRIES = 2


def _normalize_model_name(model_name):
    model_name = (model_name or "") .strip()
    if model_name.startswith("models/"):
        model_name = model_name.split("models/", 1)[1]
    return model_name or DEFAULT_MODEL


def has_gemini_api_key():
    return bool((os.getenv("GEMINI_API_KEY") or "").strip())


def _extract_text(response_json):
    candidates = response_json.get("candidates", [])
    if not candidates:
        return None

    content = candidates[0].get("content", {})
    parts = content.get("parts", [])
    text_parts = [part.get("text", "") for part in parts if part.get("text")]
    if not text_parts:
        return None

    return "\n".join(text_parts).strip()


def generate_with_gemini(prompt):
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None

    configured_model = _normalize_model_name(os.getenv("GEMINI_MODEL", DEFAULT_MODEL))
    model_candidates = [configured_model, "gemini-flash-latest", DEFAULT_MODEL]

    unique_models = []
    for model in model_candidates:
        if model not in unique_models:
            unique_models.append(model)

    payload = {
        "contents": [
            {
                "parts": [
                    {
                        "text": (
                            "You are a helpful ham radio assistant. "
                            "Give concise and practical answers.\n\n"
                            f"User question: {prompt}"
                        )
                    }
                ]
            }
        ]
    }

    data = json.dumps(payload).encode("utf-8")

    for index, model in enumerate(unique_models):
        endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        url = f"{endpoint}?key={urllib.parse.quote(api_key, safe='')}"
        request = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        for attempt in range(MAX_RETRIES + 1):
            try:
                with urllib.request.urlopen(request, timeout=20) as response:
                    response_json = json.loads(response.read().decode("utf-8"))
                answer = _extract_text(response_json)
                if answer:
                    return answer
                return "Gemini returned no text response."
            except urllib.error.HTTPError as exc:
                # Try next model only when the current model is unavailable.
                if exc.code == 404 and index < len(unique_models) - 1:
                    break

                # Retry transient service errors on the same model.
                if exc.code in RETRYABLE_STATUS_CODES and attempt < MAX_RETRIES:
                    time.sleep(0.8 * (attempt + 1))
                    continue

                if exc.code == 503:
                    return "Gemini service is temporarily unavailable (503). Please try again shortly."
                if exc.code == 429:
                    return "Gemini rate limit reached (429). Please wait and try again."
                if exc.code == 401 or exc.code == 403:
                    return "Gemini authentication failed. Check GEMINI_API_KEY permissions."
                return f"Gemini API error ({exc.code}). Check GEMINI_MODEL and try again."
            except urllib.error.URLError:
                if attempt < MAX_RETRIES:
                    time.sleep(0.8 * (attempt + 1))
                    continue
                return "Gemini request failed. Check your internet connection."
            except Exception:
                return "Gemini request failed unexpectedly."

    return "Gemini model not found. Update GEMINI_MODEL to a currently available model."
