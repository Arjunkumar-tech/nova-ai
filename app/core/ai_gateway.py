
import logging
import time

import requests


logger = logging.getLogger(__name__)


class AIProviderError(Exception):
    pass


class AIGateway:
    MAX_ATTEMPTS = 3
    RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}

    def __init__(self, config):
        self.timeout = max(
            int(config["AI_TIMEOUT_SECONDS"]), 90
        )
        self.max_tokens = config["AI_MAX_OUTPUT_TOKENS"]

        self.providers = [
            {
                "name": "primary",
                "base_url": config["AI_BASE_URL"].rstrip("/"),
                "api_key": config["AI_API_KEY"],
                "model": config["AI_MODEL"],
            }
        ]

        fallback_key = config.get("AI_FALLBACK_API_KEY", "")
        fallback_model = config.get("AI_FALLBACK_MODEL", "")
        fallback_url = config.get("AI_FALLBACK_BASE_URL", "")

        if fallback_key and fallback_model and fallback_url:
            self.providers.append({
                "name": "fallback",
                "base_url": fallback_url.rstrip("/"),
                "api_key": fallback_key,
                "model": fallback_model,
            })

    def _request_provider(self, provider, messages):
        if not provider["api_key"] or not provider["model"]:
            raise AIProviderError("Provider configuration incomplete.")

        url = provider["base_url"] + "/chat/completions"

        payload = {
            "model": provider["model"],
            "messages": messages,
            "temperature": 0.4,
            "max_tokens": self.max_tokens,
        }

        headers = {
            "Authorization": "Bearer " + provider["api_key"],
            "Content-Type": "application/json",
        }

        for attempt in range(1, self.MAX_ATTEMPTS + 1):
            try:
                logger.info(
                    "AI %s provider attempt %s/%s",
                    provider["name"], attempt, self.MAX_ATTEMPTS
                )

                response = requests.post(
                    url,
                    headers=headers,
                    json=payload,
                    timeout=self.timeout,
                )

                if response.status_code in self.RETRYABLE_STATUS_CODES:
                    logger.warning(
                        "AI %s provider temporary HTTP %s",
                        provider["name"], response.status_code
                    )

                    if attempt < self.MAX_ATTEMPTS:
                        time.sleep(2 ** attempt)
                        continue

                    raise AIProviderError("Provider temporarily unavailable.")

                response.raise_for_status()
                data = response.json()
                content = data["choices"][0]["message"]["content"]

                if not isinstance(content, str) or not content.strip():
                    raise AIProviderError("Provider returned empty content.")

                return content.strip()

            except (requests.Timeout, requests.ConnectionError) as exc:
                logger.warning(
                    "AI %s provider connection/timeout on attempt %s",
                    provider["name"], attempt
                )

                if attempt < self.MAX_ATTEMPTS:
                    time.sleep(2 ** attempt)
                    continue

                raise AIProviderError("Provider connection failed.") from exc

            except requests.HTTPError as exc:
                status = (
                    exc.response.status_code
                    if exc.response is not None else "unknown"
                )
                logger.error(
                    "AI %s provider rejected request: HTTP %s",
                    provider["name"], status
                )
                raise AIProviderError("Provider rejected request.") from exc

            except requests.RequestException as exc:
                logger.warning(
                    "AI %s provider request failed: %s",
                    provider["name"], type(exc).__name__
                )
                raise AIProviderError("Provider request failed.") from exc

            except (KeyError, IndexError, TypeError, ValueError) as exc:
                logger.warning(
                    "AI %s provider returned invalid response",
                    provider["name"]
                )
                raise AIProviderError("Invalid provider response.") from exc

        raise AIProviderError("Provider attempts exhausted.")

    def chat(self, messages):
        if not self.providers[0]["api_key"] or not self.providers[0]["model"]:
            raise AIProviderError("Primary AI provider is not configured.")

        errors = []

        for provider in self.providers:
            try:
                result = self._request_provider(provider, messages)
                logger.info("AI %s provider succeeded.", provider["name"])
                return result

            except AIProviderError as exc:
                errors.append(provider["name"])
                logger.warning(
                    "AI %s provider failed; checking next provider.",
                    provider["name"]
                )

        logger.error(
            "All configured AI providers failed: %s",
            ", ".join(errors)
        )
        raise AIProviderError("All AI providers are currently unavailable.")
        
