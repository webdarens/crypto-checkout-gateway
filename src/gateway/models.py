from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

InvoiceState = Literal["pending", "confirming", "paid", "underpaid", "expired"]

ALLOWED_TRANSITIONS: dict[InvoiceState, set[InvoiceState]] = {
    "pending": {"confirming", "paid", "underpaid", "expired"},
    "confirming": {"paid", "underpaid", "expired"},
    "underpaid": {"paid", "expired"},
    "paid": set(),
    "expired": set(),
}


@dataclass(frozen=True)
class Invoice:
    invoice_id: str
    order_ref: str
    currency: str
    expected_amount: str
    state: InvoiceState
    tx_hash: str = ""


def can_transition(current: InvoiceState, target: InvoiceState) -> bool:
    if current == target:
        return True
    return target in ALLOWED_TRANSITIONS.get(current, set())
