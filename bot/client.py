"""
Low-level Binance Futures Testnet REST client.

Handles:
  - HMAC-SHA256 request signing
  - Timestamping
  - HTTP execution via `requests`
  - Structured logging of every request / response / error
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import time
import urllib.parse
from typing import Any, Dict, Optional

import requests

logger = logging.getLogger("trading_bot.client")

BASE_URL = "https://testnet.binancefuture.com"


class BinanceClientError(Exception):
    """Raised when the Binance API returns an error payload."""

    def __init__(self, code: int, msg: str) -> None:
        self.code = code
        self.msg = msg
        super().__init__(f"Binance API error {code}: {msg}")


class BinanceFuturesClient:
    """
    Thin wrapper around the Binance USDT-M Futures Testnet REST API.

    Args:
        api_key:    Your testnet API key.
        api_secret: Your testnet API secret.
        base_url:   Override the default testnet base URL (optional).
        timeout:    HTTP request timeout in seconds (default: 10).
    """

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = BASE_URL,
        timeout: int = 10,
    ) -> None:
        if not api_key or not api_secret:
            raise ValueError("Both api_key and api_secret must be non-empty strings.")
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._session = requests.Session()
        self._session.headers.update(
            {
                "X-MBX-APIKEY": self.api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        logger.debug("BinanceFuturesClient initialised — base_url=%s", self.base_url)

    # ------------------------------------------------------------------
    # Public helpers
    # ------------------------------------------------------------------

    def get_server_time(self) -> int:
        """Return Binance server time in milliseconds."""
        data = self._get("/fapi/v1/time", signed=False)
        return int(data["serverTime"])

    def get_exchange_info(self) -> Dict[str, Any]:
        """Return exchange info (symbols, filters, etc.)."""
        return self._get("/fapi/v1/exchangeInfo", signed=False)

    def place_order(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Place a new futures order.

        Args:
            params: Order parameters (symbol, side, type, quantity, price, …).

        Returns:
            Parsed JSON response from Binance.
        """
        return self._post("/fapi/v1/order", params=params)

    # ------------------------------------------------------------------
    # Internal request helpers
    # ------------------------------------------------------------------

    def _timestamp(self) -> int:
        return int(time.time() * 1000)

    def _sign(self, query_string: str) -> str:
        return hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def _get(
        self,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = False,
    ) -> Dict[str, Any]:
        params = params or {}
        if signed:
            params["timestamp"] = self._timestamp()
            qs = urllib.parse.urlencode(params)
            params["signature"] = self._sign(qs)

        url = self.base_url + path
        logger.debug("GET %s  params=%s", url, params)
        try:
            resp = self._session.get(url, params=params, timeout=self.timeout)
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network error during GET %s: %s", url, exc)
            raise ConnectionError(f"Network error: {exc}") from exc
        except requests.exceptions.Timeout as exc:
            logger.error("Timeout during GET %s", url)
            raise TimeoutError("Request timed out.") from exc

        return self._handle_response(resp)

    def _post(
        self,
        path: str,
        params: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        params = params or {}
        params["timestamp"] = self._timestamp()
        qs = urllib.parse.urlencode(params)
        params["signature"] = self._sign(qs)

        url = self.base_url + path
        logger.debug("POST %s  payload=%s", url, {k: v for k, v in params.items() if k != "signature"})
        try:
            resp = self._session.post(url, data=params, timeout=self.timeout)
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network error during POST %s: %s", url, exc)
            raise ConnectionError(f"Network error: {exc}") from exc
        except requests.exceptions.Timeout as exc:
            logger.error("Timeout during POST %s", url)
            raise TimeoutError("Request timed out.") from exc

        return self._handle_response(resp)

    def _handle_response(self, resp: requests.Response) -> Dict[str, Any]:
        logger.debug("HTTP %s  body=%s", resp.status_code, resp.text[:500])
        try:
            data = resp.json()
        except ValueError:
            logger.error("Non-JSON response (HTTP %s): %s", resp.status_code, resp.text)
            raise ValueError(f"Non-JSON response (HTTP {resp.status_code}): {resp.text}")

        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            logger.error("API error — code=%s msg=%s", data.get("code"), data.get("msg"))
            raise BinanceClientError(code=data["code"], msg=data.get("msg", "Unknown error"))

        return data
