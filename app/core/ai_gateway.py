import logging
import random
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import requests


logger = logging.getLogger(__name__)


class AIProviderError(Exception):
    pass


class AIGateway:
    MAX_ATTEMPTS = 2
    MAX_INLINE_RETRY_WAIT_SECONDS = 15
    RETRYABLE_STATUS_CODES = {408, 429, 500, 502, 503, 504}

    def __init__(self, config):
        self.timeout = max(int(config["AI_TIMEOUT_SECONDS"]), 90)
        self.max_tokens = config["AI_MAX_OUTPUT_TOKENS"]

        self.providers = [{
            "name": "primary",
            "base_url": config["AI_BASE_URL"].rstrip("/"),
            "api_key": config["AI_API_KEY"],
            "model": config["AI_MODEL"],
        }]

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

    def _retry_delay(self, response, attempt):
        headers = response.headers if response is not None else {}

        retry_after_ms = headers.get("Retry-After-Ms")
        if retry_after_ms:
            try:
                return max(0.0, float(retry_after_ms) / 1000.0)
            except (TypeError, ValueError):
                pass

        retry_after = headers.get("Retry-After")
        if retry_after:
            try:
                return max(0.0, float(retry_after))
            except (TypeError, ValueError):
                try:
                    retry_time = parsedate_to_datetime(retry_after)
                    if retry_time.tzinfo is None:
                        retry_time = retry_time.replace(tzinfo=timezone.utc)
                    return max(
                        0.0,
                        (retry_time - datetime.now(timezone.utc)).total_seconds()
                    )
                except (TypeError, ValueError, OverflowError):
                    pass

        return min(2 ** attempt, 8) + random.uniform(0.1, 0.8)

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
                    url, headers=headers, json=payload, timeout=self.timeout
                )

                if response.status_code in self.RETRYABLE_STATUS_CODES:
                    logger.warning(
                        "AI %s provider temporary HTTP %s",
                        provider["name"], response.status_code
                    )
                    if attempt < self.MAX_ATTEMPTS:
                        delay = self._retry_delay(response, attempt)
                        if delay <= self.MAX_INLINE_RETRY_WAIT_SECONDS:
                            time.sleep(delay)
                            continue
                        logger.warning(
                            "AI %s provider requested a long retry delay; "
                            "failing over to the next provider.",
                            provider["name"]
                        )
                    raise AIProviderError(
                        f"Provider temporarily unavailable (HTTP {response.status_code})."
                    )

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
                    time.sleep(
                        min(2 ** attempt, 8) + random.uniform(0.1, 0.8)
                    )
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

        failed_providers = []
        for provider in self.providers:
            try:
                result = self._request_provider(provider, messages)
                logger.info("AI %s provider succeeded.", provider["name"])
                return result
            except AIProviderError:
                failed_providers.append(provider["name"])
                logger.warning(
                    "AI %s provider failed; checking next provider.",
                    provider["name"]
                )

        logger.error(
            "All configured AI providers failed: %s",
            ", ".join(failed_providers)
        )
        raise AIProviderError("All AI providers are currently unavailable.")
