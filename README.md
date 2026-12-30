# EVM Stablecoin Watcher & Webhook API

Asynchronous Python microservice built with **FastAPI** and **Web3.py** that monitors real-time **USDC / USDT (ERC-20)** transfers across EVM-compatible networks and delivers **HMAC-SHA256 signed webhooks** to client applications.

## Architecture Overview

```text
[EVM Blockchain RPC] ──(eth_getLogs)──▶ [Async Watcher Worker]
                                                 │
                                    (Filter Watched Addresses)
                                                 ▼
[Client Server] ◀──(Signed POST Webhook)── [PostgreSQL DB]
```

## Key Features

- **Real-Time ERC-20 Indexing:** Filters `Transfer` event logs directly via JSON-RPC without relying on expensive third-party indexers.
- **Reorg Protection:** Configurable block confirmation threshold before triggering alerts.
- **Cryptographic Security:** Outgoing webhook payloads are signed using `HMAC-SHA256` (`X-Webhook-Signature` header) with automatic retry logic.
- **REST Management API:** Register, list, and remove watched wallet addresses dynamically via FastAPI endpoints.
- **Fully Asynchronous:** Built on `asyncio`, `AsyncWeb3`, and `asyncpg` for high-throughput, non-blocking execution.

## Tech Stack

- **Backend:** Python 3.11+, FastAPI, Pydantic v2
- **Web3:** Web3.py (`AsyncWeb3`)
- **Database:** PostgreSQL, SQLAlchemy 2.0 (Async), `asyncpg`
- **Testing & Ops:** Pytest, HTTPX, Docker & Docker Compose

## Quick Start

### 1. Clone & Configure

```bash
git clone https://github.com/Stephan-dv78/evm-stablecoin-watcher.git
cd evm-stablecoin-watcher
cp .env.example .env
```

### 2. Run with Docker Compose

```bash
docker compose up --build
```

The interactive API documentation (Swagger UI) will be available at `http://localhost:8000/docs`.

### 3. Register a Wallet to Watch

```bash
curl -X POST "http://localhost:8000/api/v1/watch" \
  -H "Content-Type: application/json" \
  -d '{
    "address": "0x742d35Cc6634C0532925a3b844Bc454e4438f44e",
    "webhook_url": "https://webhook.site/550e8400-e29b-41d4-a716-446655440000",
    "label": "Treasury Wallet"
  }'
```

## Running Tests

```bash
pytest -v
```
