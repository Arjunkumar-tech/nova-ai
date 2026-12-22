
import logging
import time

import requests


logger = logging.getLogger(__name__)


class AIProviderError(Exception):
    pass


class AIGateway:
    MAX_ATTEMPTS = 3
    RETRYABLE_STATUS_CODES = {
        429, 500, 502, 503, 504
    }

    def __init__(self, config):
        self.base_url = config["AI_BASE_URL"].rstrip("/")
        self.api_key = config["AI_API_KEY"]
        self.model = config["AI_MODEL"]

        # Minimum timeout: 90 seconds
        self.timeout = max(
            int(config["AI_TIMEOUT_SECONDS"]),
            90
        )

        self.max_tokens = config["AI_MAX_OUTPUT_TOKENS"]

    def chat(self, messages):

        if not self.api_key or not self.model:
            logger.error(
                "AI provider configuration is incomplete."
            )
            raise AIProviderError(
                "AI provider is not configured."
            )

        url = f"{self.base_url}/chat/completions"

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.4,
            "max_tokens": self.max_tokens
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        for attempt in range(1, self.MAX_ATTEMPTS + 1):

            try:
                logger.info(
                    "AI provider request attempt %s/%s",
                    attempt,
                    self.MAX_ATTEMPTS
                )

                response = requests.post(
                    url,
                    headers=headers,
                    json=payload,
                    timeout=self.timeout
                )

                if response.status_code in self.RETRYABLE_STATUS_CODES:

                    logger.warning(
                        "Temporary AI provider error: HTTP %s, attempt %s",
                        response.status_code,
                        attempt
                    )

                    if attempt < self.MAX_ATTEMPTS:
                        time.sleep(2 ** attempt)
                        continue

                    raise AIProviderError(
                        "AI provider unavailable after retries."
                    )

                response.raise_for_status()

                data = response.json()

                content = (
                    data["choices"][0]["message"]["content"]
                )

                if not isinstance(content, str) or not content.strip():
                    raise AIProviderError(
                        "AI provider returned an empty response."
                    )

                logger.info("AI provider request successful.")

                return content.strip()

            except requests.Timeout as exc:

                logger.warning(
                    "AI provider timeout on attempt %s.",
                    attempt
                )

                if attempt < self.MAX_ATTEMPTS:
                    time.sleep(2 ** attempt)
                    continue

                raise AIProviderError(
                    "AI provider timed out after retries."
                ) from exc

            except requests.ConnectionError as exc:

                logger.warning(
                    "AI provider connection failure on attempt %s.",
                    attempt
                )

                if attempt < self.MAX_ATTEMPTS:
                    time.sleep(2 ** attempt)
                    continue

                raise AIProviderError(
                    "AI provider connection failed after retries."
                ) from exc

            except requests.HTTPError as exc:

                status = (
                    exc.response.status_code
                    if exc.response is not None
                    else None
                )

                logger.error(
                    "Non-retryable AI provider HTTP error: %s",
                    status
                )

                raise AIProviderError(
                    "AI provider rejected the request."
                ) from exc

            except AIProviderError:
                raise

            except requests.RequestException as exc:

                logger.exception(
                    "Unexpected AI provider request failure."
                )

                raise AIProviderError(
                    "AI provider request failed."
                ) from exc

            except (KeyError, IndexError, TypeError, ValueError) as exc:

                logger.exception(
                    "AI provider returned an invalid response."
                )

                raise AIProviderError(
                    "AI provider returned an invalid response."
                ) from exc

        raise AIProviderError(
            "AI provider execution failed."
        )
        
