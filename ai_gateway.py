import requests

class AIProviderError(Exception):
    pass

class AIGateway:
    def __init__(self, config):
        self.base_url = config["AI_BASE_URL"].rstrip("/")
        self.api_key = config["AI_API_KEY"]
        self.model = config["AI_MODEL"]
        self.timeout = config["AI_TIMEOUT_SECONDS"]
        self.max_tokens = config["AI_MAX_OUTPUT_TOKENS"]

    def chat(self, messages):
        if not self.api_key or not self.model:
            raise AIProviderError("AI provider is not configured. Set AI_API_KEY and AI_MODEL.")
        url = f"{self.base_url}/chat/completions"
        try:
            response = requests.post(
                url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": self.model,
                    "messages": messages,
                    "temperature": 0.4,
                    "max_tokens": self.max_tokens
                },
                timeout=self.timeout
            )
            response.raise_for_status()
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            if not isinstance(content, str) or not content.strip():
                raise AIProviderError("AI provider returned an empty response.")
            return content.strip()
        except requests.Timeout as exc:
            raise AIProviderError("AI provider request timed out.") from exc
        except requests.RequestException as exc:
            status = getattr(getattr(exc, "response", None), "status_code", None)
            if status in (401, 403):
                raise AIProviderError("AI provider rejected the credentials or permissions.") from exc
            raise AIProviderError("AI provider request failed. Check provider URL, model, and service status.") from exc
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise AIProviderError("AI provider returned an invalid response format.") from exc
