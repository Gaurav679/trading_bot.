"""
Order placement logic for Binance USDT-M Futures Testnet.

Builds the correct parameter map for each order type and delegates
to BinanceFuturesClient.place_order().
"""

from __future__ import annotations

import logging
from decimal import Decimal
from typing import Any, Dict, Optional

from bot.client import BinanceFuturesClient

logger = logging.getLogger("trading_bot.orders")


def _build_base_params(
    symbol: str,
    side: str,
    order_type: str,
    quantity: Decimal,
) -> Dict[str, Any]:
    return {
        "symbol": symbol,
        "side": side,
        "type": order_type,
        "quantity": str(quantity),
    }


def place_market_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    quantity: Decimal,
) -> Dict[str, Any]:
    """
    Place a MARKET order.

    Args:
        client:   Authenticated BinanceFuturesClient.
        symbol:   Trading pair, e.g. "BTCUSDT".
        side:     "BUY" or "SELL".
        quantity: Order quantity.

    Returns:
        Raw Binance order response dict.
    """
    params = _build_base_params(symbol, side, "MARKET", quantity)
    logger.info(
        "Placing MARKET order | symbol=%s side=%s qty=%s",
        symbol,
        side,
        quantity,
    )
    response = client.place_order(params)
    logger.info("MARKET order response: %s", response)
    return response


def place_limit_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    quantity: Decimal,
    price: Decimal,
    time_in_force: str = "GTC",
) -> Dict[str, Any]:
    """
    Place a LIMIT order.

    Args:
        client:        Authenticated BinanceFuturesClient.
        symbol:        Trading pair, e.g. "BTCUSDT".
        side:          "BUY" or "SELL".
        quantity:      Order quantity.
        price:         Limit price.
        time_in_force: GTC (default) | IOC | FOK.

    Returns:
        Raw Binance order response dict.
    """
    params = _build_base_params(symbol, side, "LIMIT", quantity)
    params["price"] = str(price)
    params["timeInForce"] = time_in_force

    logger.info(
        "Placing LIMIT order | symbol=%s side=%s qty=%s price=%s tif=%s",
        symbol,
        side,
        quantity,
        price,
        time_in_force,
    )
    response = client.place_order(params)
    logger.info("LIMIT order response: %s", response)
    return response


def place_stop_market_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    quantity: Decimal,
    stop_price: Decimal,
) -> Dict[str, Any]:
    """
    Place a STOP_MARKET order (bonus order type).

    Args:
        client:     Authenticated BinanceFuturesClient.
        symbol:     Trading pair, e.g. "BTCUSDT".
        side:       "BUY" or "SELL".
        quantity:   Order quantity.
        stop_price: Trigger price.

    Returns:
        Raw Binance order response dict.
    """
    params = _build_base_params(symbol, side, "STOP_MARKET", quantity)
    params["stopPrice"] = str(stop_price)

    logger.info(
        "Placing STOP_MARKET order | symbol=%s side=%s qty=%s stopPrice=%s",
        symbol,
        side,
        quantity,
        stop_price,
    )
    response = client.place_order(params)
    logger.info("STOP_MARKET order response: %s", response)
    return response


def format_order_response(response: Dict[str, Any]) -> str:
    """Return a clean, human-readable summary of an order response."""
    lines = [
        "─" * 52,
        "  ORDER RESPONSE",
        "─" * 52,
        f"  Order ID    : {response.get('orderId', 'N/A')}",
        f"  Client OID  : {response.get('clientOrderId', 'N/A')}",
        f"  Symbol      : {response.get('symbol', 'N/A')}",
        f"  Side        : {response.get('side', 'N/A')}",
        f"  Type        : {response.get('type', 'N/A')}",
        f"  Status      : {response.get('status', 'N/A')}",
        f"  Orig Qty    : {response.get('origQty', 'N/A')}",
        f"  Exec Qty    : {response.get('executedQty', 'N/A')}",
        f"  Avg Price   : {response.get('avgPrice', 'N/A')}",
        f"  Price       : {response.get('price', 'N/A')}",
        f"  Time        : {response.get('updateTime', 'N/A')}",
        "─" * 52,
    ]
    return "\n".join(lines)
