import tempfile
import time
import unittest
from pathlib import Path

from gateway.signing import sign_payload, verify_webhook_signature
from gateway.store import InvoiceStore


class GatewayTests(unittest.TestCase):
    def test_hmac_signature_and_replay_window(self) -> None:
        secret = "top-secret-key"
        now = int(time.time())
        body = b'{"event_id":"ev_1","invoice_id":"inv_1","state":"paid"}'
        sig = sign_payload(secret, now, body)
        self.assertTrue(verify_webhook_signature(secret, sig, now, body, now=now))
        self.assertFalse(verify_webhook_signature(secret, sig, now - 400, body, now=now))
        self.assertFalse(verify_webhook_signature(secret, "deadbeef", now, body, now=now))

    def test_idempotent_state_transitions(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            st = InvoiceStore(Path(td) / "gw.db")
            try:
                inv = st.create_invoice("ORD-101", "USDT", "250.00")
                ok1, msg1 = st.apply_webhook_event("ev_1", inv.invoice_id, "paid", tx_hash="0xabc", ts=100)
                ok2, msg2 = st.apply_webhook_event("ev_1", inv.invoice_id, "paid", tx_hash="0xabc", ts=101)
                bad, msg3 = st.apply_webhook_event("ev_2", inv.invoice_id, "expired", ts=102)
                self.assertTrue(ok1 and msg1 == "updated")
                self.assertTrue(ok2 and msg2 == "duplicate_ignored")
                self.assertFalse(bad and "invalid_transition" in msg3)
                self.assertEqual(st.get_invoice(inv.invoice_id).tx_hash, "0xabc")
            finally:
                st.close()


if __name__ == "__main__":
    unittest.main()
