
import logging
import requests

logger = logging.getLogger(__name__)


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
            logger.error("AI provider configuration is incomplete.")
            raise AIProviderError("AI provider is not configured.")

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

            if not response.ok:
                logger.error(
                    "AI provider HTTP error. Status: %s, Response: %s",
                    response.status_code,
                    response.text[:1000]
                )
                response.raise_for_status()

            data = response.json()
            content = data["choices"][0]["message"]["content"]

            if not isinstance(content, str) or not content.strip():
                logger.error("AI provider returned empty or invalid content.")
                raise AIProviderError("AI provider returned an empty response.")

            return content.strip()

        except requests.Timeout as exc:
            logger.exception("AI provider request timed out.")
            raise AIProviderError("AI provider request timed out.") from exc

        except requests.RequestException as exc:
            logger.exception("AI provider HTTP request failed.")
            raise AIProviderError("AI provider request failed.") from exc

        except (KeyError, IndexError, TypeError, ValueError) as exc:
            logger.exception("AI provider response parsing failed.")
            raise AIProviderError("AI provider returned an invalid response.") from exc
            
