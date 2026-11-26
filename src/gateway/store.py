from __future__ import annotations

import sqlite3
import uuid
from pathlib import Path

from .models import Invoice, InvoiceState, can_transition


class InvoiceStore:
    """Thread-safe SQLite invoice ledger with idempotent webhook delivery log."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS invoices (
                invoice_id TEXT PRIMARY KEY,
                order_ref TEXT NOT NULL,
                currency TEXT NOT NULL,
                expected_amount TEXT NOT NULL,
                state TEXT NOT NULL,
                tx_hash TEXT NOT NULL DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS webhook_events (
                event_id TEXT PRIMARY KEY,
                invoice_id TEXT NOT NULL,
                processed_at INTEGER NOT NULL
            );
            """
        )
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    def create_invoice(self, order_ref: str, currency: str, expected_amount: str) -> Invoice:
        inv_id = f"inv_{uuid.uuid4().hex[:12]}"
        self._conn.execute(
            "INSERT INTO invoices (invoice_id, order_ref, currency, expected_amount, state, tx_hash) VALUES (?, ?, ?, ?, 'pending', '')",
            (inv_id, order_ref, currency.upper(), str(expected_amount)),
        )
        self._conn.commit()
        return Invoice(inv_id, order_ref, currency.upper(), str(expected_amount), "pending", "")

    def get_invoice(self, invoice_id: str) -> Invoice | None:
        row = self._conn.execute("SELECT * FROM invoices WHERE invoice_id = ?", (invoice_id,)).fetchone()
        if not row:
            return None
        return Invoice(row["invoice_id"], row["order_ref"], row["currency"], row["expected_amount"], row["state"], row["tx_hash"])

    def apply_webhook_event(
        self, event_id: str, invoice_id: str, next_state: InvoiceState, tx_hash: str = "", ts: int = 0
    ) -> tuple[bool, str]:
        if self._conn.execute("SELECT 1 FROM webhook_events WHERE event_id = ?", (event_id,)).fetchone():
            return True, "duplicate_ignored"
        inv = self.get_invoice(invoice_id)
        if not inv:
            return False, "invoice_not_found"
        if not can_transition(inv.state, next_state):
            return False, f"invalid_transition:{inv.state}->{next_state}"
        self._conn.execute(
            "UPDATE invoices SET state = ?, tx_hash = COALESCE(NULLIF(?, ''), tx_hash) WHERE invoice_id = ?",
            (next_state, tx_hash, invoice_id),
        )
        self._conn.execute(
            "INSERT INTO webhook_events (event_id, invoice_id, processed_at) VALUES (?, ?, ?)",
            (event_id, invoice_id, ts),
        )
        self._conn.commit()
        return True, "updated"
