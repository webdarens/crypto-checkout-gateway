from __future__ import annotations

import os
from pathlib import Path
from fastapi import FastAPI, Header, HTTPException, Request
from pydantic import BaseModel

from .models import InvoiceState
from .signing import verify_webhook_signature
from .store import InvoiceStore

WEBHOOK_SECRET = os.getenv("GATEWAY_WEBHOOK_SECRET", "dev-secret-change-me")
store = InvoiceStore(Path(os.getenv("GATEWAY_DB_PATH", "gateway.db")))
app = FastAPI(title="Crypto Checkout Gateway", version="0.3.0")


class CreateInvoiceRequest(BaseModel):
    order_ref: str
    currency: str = "USDT"
    expected_amount: str


class WebhookPayload(BaseModel):
    event_id: str
    invoice_id: str
    state: InvoiceState
    tx_hash: str = ""


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/invoices")
def create_invoice(req: CreateInvoiceRequest):
    return store.create_invoice(req.order_ref, req.currency, req.expected_amount)


@app.get("/invoices/{invoice_id}")
def get_invoice(invoice_id: str):
    inv = store.get_invoice(invoice_id)
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return inv


@app.post("/webhooks/payment")
async def payment_webhook(
    request: Request,
    x_signature: str = Header(default=""),
    x_timestamp: int = Header(default=0),
):
    raw = await request.body()
    if not verify_webhook_signature(WEBHOOK_SECRET, x_signature, x_timestamp, raw):
        raise HTTPException(status_code=401, detail="Invalid signature or timestamp")
    data = WebhookPayload.model_validate_json(raw)
    ok, status = store.apply_webhook_event(data.event_id, data.invoice_id, data.state, data.tx_hash, x_timestamp)
    if not ok:
        raise HTTPException(status_code=400, detail=status)
    return {"ok": True, "result": status}
