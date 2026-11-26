# crypto-checkout-gateway

Minimal non-custodial payment gateway core with replay-safe HMAC-SHA512 webhook verification, finite-state invoice transitions, and an idempotent SQLite ledger.

## Features

- Timestamp-bounded HMAC-SHA512 webhook verification (`signing.py`)
- Strict invoice state machine (`pending -> confirming -> paid | underpaid | expired`)
- Deduplicated webhook event log preventing double fulfillment (`store.py`)
- FastAPI HTTP API + React `CheckoutStatus` polling widget

## Tests

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```
