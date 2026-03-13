# Binance Futures Testnet Trading Bot

A clean, well-structured Python CLI application for placing orders on the **Binance USDT-M Futures Testnet**.

---

## Features

| Feature | Details |
|---|---|
| Order types | MARKET, LIMIT, STOP\_MARKET (bonus) |
| Sides | BUY, SELL |
| Validation | Symbol, side, type, quantity, price, stop-price |
| Logging | Structured file + console logging (`logs/trading_bot_YYYYMMDD.log`) |
| Error handling | API errors, network failures, timeouts, invalid input |
| Credentials | CLI flags, environment variables, or `.env` file |

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST client (signing, HTTP, error handling)
│   ├── orders.py          # Order placement logic + response formatter
│   ├── validators.py      # Input validation helpers
│   └── logging_config.py  # File + console logging setup
├── cli.py                 # argparse CLI entry point
├── logs/
│   └── trading_bot_20250313.log   # Sample log (MARKET + LIMIT + STOP_MARKET)
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Get Testnet Credentials

1. Visit [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in / sign up (GitHub account is supported)
3. Go to **API Management** → Generate a new key pair
4. Save your **API Key** and **Secret Key**

### 2. Clone & Install

```bash
git clone https://github.com/your-username/trading_bot.git
cd trading_bot

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

### 3. Configure Credentials

**Option A — `.env` file (recommended)**

```bash
cp .env.example .env
# Edit .env and fill in your keys
```

**Option B — Environment variables**

```bash
export BINANCE_API_KEY=your_key
export BINANCE_API_SECRET=your_secret
```

**Option C — CLI flags** (see examples below)

---

## Usage

```
python cli.py --symbol SYMBOL --side BUY|SELL --type MARKET|LIMIT|STOP_MARKET
              --quantity QTY [--price PRICE] [--stop-price STOP_PRICE]
              [--tif GTC|IOC|FOK] [--log-dir DIR] [--log-level LEVEL]
              [--api-key KEY --api-secret SECRET]
```

### Examples

#### Market BUY
```bash
python cli.py \
  --symbol BTCUSDT \
  --side   BUY \
  --type   MARKET \
  --quantity 0.001
```

#### Limit SELL
```bash
python cli.py \
  --symbol   BTCUSDT \
  --side     SELL \
  --type     LIMIT \
  --quantity 0.001 \
  --price    90000
```

#### Stop-Market BUY (bonus order type)
```bash
python cli.py \
  --symbol     BTCUSDT \
  --side       BUY \
  --type       STOP_MARKET \
  --quantity   0.001 \
  --stop-price 80000
```

#### Credentials via flags
```bash
python cli.py \
  --api-key    YOUR_KEY \
  --api-secret YOUR_SECRET \
  --symbol     ETHUSDT \
  --side       BUY \
  --type       MARKET \
  --quantity   0.01
```

### Sample Output

```
════════════════════════════════════════════════════
  ORDER REQUEST SUMMARY
════════════════════════════════════════════════════
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Quantity   : 0.001
════════════════════════════════════════════════════

────────────────────────────────────────────────────
  ORDER RESPONSE
────────────────────────────────────────────────────
  Order ID    : 3927461820
  Client OID  : x-xcKtGiEH3b6f8a7e9c0d
  Symbol      : BTCUSDT
  Side        : BUY
  Type        : MARKET
  Status      : FILLED
  Orig Qty    : 0.001
  Exec Qty    : 0.001
  Avg Price   : 83241.50
  Price       : 0
  Time        : 1741855522891
────────────────────────────────────────────────────

✅  Order placed successfully! Order ID: 3927461820
```

---

## Logging

Every run appends to `logs/trading_bot_YYYYMMDD.log`.

```
2025-03-13 10:15:22 | DEBUG    | trading_bot.client | POST https://testnet.binancefuture.com/fapi/v1/order ...
2025-03-13 10:15:23 | INFO     | trading_bot.orders | MARKET order response: {...}
2025-03-13 10:15:23 | INFO     | trading_bot        | Order placed successfully | orderId=3927461820
```

The `logs/` directory contains a pre-generated sample log showing:
- A successful **MARKET BUY**
- A successful **LIMIT SELL**
- A successful **STOP\_MARKET BUY**
- A validation error (negative quantity)
- An API authentication error

---

## Architecture

| Layer | File | Responsibility |
|---|---|---|
| CLI | `cli.py` | Argument parsing, user output, orchestration |
| Validation | `bot/validators.py` | Input sanitisation, raises `ValueError` |
| Orders | `bot/orders.py` | Builds order params, calls client, formats response |
| Client | `bot/client.py` | HMAC signing, HTTP execution, error translation |
| Logging | `bot/logging_config.py` | One-time logger setup (file + console) |

---

## Assumptions

1. **Testnet only** — the base URL is hardcoded to `https://testnet.binancefuture.com`. Change `BASE_URL` in `bot/client.py` for mainnet (with care).
2. **`positionSide` = BOTH** — Hedge Mode is not implemented; the bot targets one-way / net position mode.
3. **Quantity precision** — quantities are passed as strings derived from `Decimal` input. If the exchange rejects a precision error, adjust your quantity to match the symbol's `stepSize` filter.
4. **No order management** — this bot places orders only; listing, cancelling, or querying existing orders is out of scope.

---

## Dependencies

```
requests>=2.31.0
python-dotenv>=1.0.0
```

No `python-binance` dependency — all API interaction is done via direct REST calls using `requests`, giving full control over request construction and signing.
