from __future__ import annotations

from typing import Any, Dict

import requests

from agent_portfolio_tracker.constants import (
    CMC_KEY_INFO_URL,
    CMC_QUOTES_URL,
    TOP_50_COINS,
)


class CoinMarketCapClient:
    def __init__(self, api_key: str) -> None:
        self.api_key = api_key.strip()

    def _headers(self) -> Dict[str, str]:
        return {
            "X-CMC_PRO_API_KEY": self.api_key,
            "Accept": "application/json",
        }

    def get_latest_prices(self) -> Dict[str, float]:
        if not self.api_key:
            return {}

        symbols = ",".join(symbol for symbol, _ in TOP_50_COINS)
        response = requests.get(
            CMC_QUOTES_URL,
            headers=self._headers(),
            params={"symbol": symbols, "convert": "USD"},
            timeout=15,
        )
        response.raise_for_status()
        data = response.json().get("data", {})

        prices: Dict[str, float] = {}
        for symbol, details in data.items():
            quote = details.get("quote", {}).get("USD", {})
            price = quote.get("price")
            if isinstance(price, (int, float)):
                prices[symbol.upper()] = float(price)
        return prices

    def get_key_info(self) -> Dict[str, Any]:
        if not self.api_key:
            return {}

        response = requests.get(
            CMC_KEY_INFO_URL,
            headers=self._headers(),
            timeout=15,
        )
        response.raise_for_status()
        payload = response.json()
        data = payload.get("data", {})
        usage = data.get("usage", {})
        plan = data.get("plan", {})

        return {
            "monthly_requests_left": int(
                usage.get("current_month", {}).get("credits_left", 0) or 0
            ),
            "monthly_requests_used": int(
                usage.get("current_month", {}).get("credits_used", 0) or 0
            ),
            "monthly_request_limit": int(plan.get("credit_limit_monthly", 0) or 0),
            "minute_requests_left": int(
                usage.get("current_minute", {}).get("requests_left", 0) or 0
            ),
            "minute_requests_used": int(
                usage.get("current_minute", {}).get("requests_made", 0) or 0
            ),
            "minute_request_limit": int(plan.get("rate_limit_minute", 0) or 0),
            "reset_text": str(plan.get("credit_limit_monthly_reset", "") or ""),
            "reset_timestamp": str(
                plan.get("credit_limit_monthly_reset_timestamp", "") or ""
            ),
            "is_active": bool(payload.get("status", {}).get("error_code", 0) == 0),
        }
