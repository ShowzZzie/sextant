import logging
from typing import Any

import httpx
from tenacity import (
    before_sleep_log,
    retry,
    retry_if_exception,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

logger = logging.getLogger(__name__)


def is_retryable(exc: BaseException) -> bool:
    if not isinstance(exc, httpx.HTTPStatusError):
        return False
    status = exc.response.status_code
    return status == 429 or status >= 500


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=20, min=20, max=40),
    retry=retry_if_exception_type(httpx.TransportError)
    | retry_if_exception(is_retryable),
    before_sleep=before_sleep_log(logger, logging.WARNING),
    reraise=True,
)
def get_json(url: str) -> dict[str, Any]:
    resp = httpx.get(url)
    resp.raise_for_status()
    result: dict[str, Any] = resp.json()
    return result
