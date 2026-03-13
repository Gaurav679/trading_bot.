#!/usr/bin/env python3
"""
cli.py — Command-line interface for the Binance Futures Testnet Trading Bot.

Usage examples:
  # Market BUY
  python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

  # Limit SELL
  python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 100000

  # Stop-Market BUY (bonus)
  python cli.py --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 95000

  # Override credentials inline (otherwise uses .env / env vars)
  python cli.py --api-key KEY --api-secret SECRET --symbol ETHUSDT --side BUY --type MARKET --quantity 0.01
"""

from __future__ import annotations

import argparse
import os
import sys
from typing import Optional

from dotenv import load_dotenv

from bot.client import BinanceClientError, BinanceFuturesClient
from bot.logging_config import setup_logging
from bot.orders import (
    format_order_response,
    place_limit_order,
    place_market_order,
    place_stop_market_order,
)
from bot.validators import (
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)

# ── Load .env (if present) before argument parsing ────────────────────────────
load_dotenv()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance USDT-M Futures Testnet — order placement CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python cli.py --symbol BTCUSDT --side BUY  --type MARKET     --quantity 0.001
  python cli.py --symbol BTCUSDT --side SELL --type LIMIT       --quantity 0.001 --price 100000
  python cli.py --symbol BTCUSDT --side BUY  --type STOP_MARKET --quantity 0.001 --stop-price 95000
        """,
    )

    # ── Credentials ─────────────────────────────────────────────────────────
    cred_grp = parser.add_argument_group("credentials (optional — fallback to env vars)")
    cred_grp.add_argument("--api-key",    default=None, help="Binance API key   [env: BINANCE_API_KEY]")
    cred_grp.add_argument("--api-secret", default=None, help="Binance API secret [env: BINANCE_API_SECRET]")

    # ── Order parameters ─────────────────────────────────────────────────────
    order_grp = parser.add_argument_group("order parameters")
    order_grp.add_argument("--symbol",     required=True,  help="Trading pair, e.g. BTCUSDT")
    order_grp.add_argument("--side",       required=True,  help="BUY or SELL")
    order_grp.add_argument("--type",       required=True,  dest="order_type", help="MARKET | LIMIT | STOP_MARKET")
    order_grp.add_argument("--quantity",   required=True,  help="Order quantity")
    order_grp.add_argument("--price",      default=None,   help="Limit price (required for LIMIT)")
    order_grp.add_argument("--stop-price", default=None,   dest="stop_price",
                           help="Trigger price (required for STOP_MARKET)")
    order_grp.add_argument("--tif",        default="GTC",  dest="time_in_force",
                           help="Time-in-force for LIMIT orders: GTC | IOC | FOK (default: GTC)")

    # ── Misc ─────────────────────────────────────────────────────────────────
    parser.add_argument("--log-dir",   default="logs", help="Directory for log files (default: logs)")
    parser.add_argument("--log-level", default="DEBUG", help="Log level: DEBUG | INFO | WARNING (default: DEBUG)")

    return parser


def resolve_credentials(args: argparse.Namespace) -> tuple[str, str]:
    api_key    = args.api_key    or os.getenv("BINANCE_API_KEY",    "")
    api_secret = args.api_secret or os.getenv("BINANCE_API_SECRET", "")
    if not api_key or not api_secret:
        print(
            "\n[ERROR] Binance API credentials are required.\n"
            "  Set them via --api-key / --api-secret flags,\n"
            "  or export BINANCE_API_KEY and BINANCE_API_SECRET environment variables,\n"
            "  or create a .env file with those keys.\n",
            file=sys.stderr,
        )
        sys.exit(1)
    return api_key, api_secret


def print_order_summary(
    symbol: str,
    side: str,
    order_type: str,
    quantity,
    price=None,
    stop_price=None,
) -> None:
    print("\n" + "═" * 52)
    print("  ORDER REQUEST SUMMARY")
    print("═" * 52)
    print(f"  Symbol     : {symbol}")
    print(f"  Side       : {side}")
    print(f"  Type       : {order_type}")
    print(f"  Quantity   : {quantity}")
    if price is not None:
        print(f"  Price      : {price}")
    if stop_price is not None:
        print(f"  Stop Price : {stop_price}")
    print("═" * 52 + "\n")


def main() -> None:
    parser = build_parser()
    args   = parser.parse_args()

    # ── Set up logging first so all subsequent code is covered ───────────────
    logger = setup_logging(log_dir=args.log_dir, log_level=args.log_level)
    logger.debug("Raw CLI args: %s", vars(args))

    # ── Validate inputs ───────────────────────────────────────────────────────
    try:
        symbol     = validate_symbol(args.symbol)
        side       = validate_side(args.side)
        order_type = validate_order_type(args.order_type)
        quantity   = validate_quantity(args.quantity)
        price      = validate_price(args.price, order_type)
        stop_price = validate_stop_price(args.stop_price, order_type)
    except ValueError as exc:
        logger.error("Input validation failed: %s", exc)
        print(f"\n[VALIDATION ERROR] {exc}\n", file=sys.stderr)
        sys.exit(1)

    logger.info(
        "Validated inputs | symbol=%s side=%s type=%s qty=%s price=%s stop=%s",
        symbol, side, order_type, quantity, price, stop_price,
    )

    # ── Credentials ───────────────────────────────────────────────────────────
    api_key, api_secret = resolve_credentials(args)

    # ── Print request summary ─────────────────────────────────────────────────
    print_order_summary(symbol, side, order_type, quantity, price, stop_price)

    # ── Build client ──────────────────────────────────────────────────────────
    try:
        client = BinanceFuturesClient(api_key=api_key, api_secret=api_secret)
    except ValueError as exc:
        logger.error("Client initialisation failed: %s", exc)
        print(f"\n[ERROR] {exc}\n", file=sys.stderr)
        sys.exit(1)

    # ── Place order ───────────────────────────────────────────────────────────
    try:
        if order_type == "MARKET":
            response = place_market_order(client, symbol, side, quantity)

        elif order_type == "LIMIT":
            response = place_limit_order(
                client, symbol, side, quantity, price, args.time_in_force
            )

        elif order_type == "STOP_MARKET":
            response = place_stop_market_order(
                client, symbol, side, quantity, stop_price
            )

        else:
            # Should never reach here given validator, but be defensive
            raise ValueError(f"Unsupported order type: {order_type}")

    except BinanceClientError as exc:
        logger.error("Binance API error — code=%s msg=%s", exc.code, exc.msg)
        print(f"\n[API ERROR] Code {exc.code}: {exc.msg}\n", file=sys.stderr)
        sys.exit(1)

    except ConnectionError as exc:
        logger.error("Network failure: %s", exc)
        print(f"\n[NETWORK ERROR] {exc}\n", file=sys.stderr)
        sys.exit(1)

    except TimeoutError as exc:
        logger.error("Request timed out: %s", exc)
        print(f"\n[TIMEOUT] {exc}\n", file=sys.stderr)
        sys.exit(1)

    except Exception as exc:  # pylint: disable=broad-except
        logger.exception("Unexpected error: %s", exc)
        print(f"\n[UNEXPECTED ERROR] {exc}\n", file=sys.stderr)
        sys.exit(1)

    # ── Print result ──────────────────────────────────────────────────────────
    print(format_order_response(response))
    print(f"\n✅  Order placed successfully! Order ID: {response.get('orderId')}\n")
    logger.info("Order placed successfully | orderId=%s", response.get("orderId"))


if __name__ == "__main__":
    main()
