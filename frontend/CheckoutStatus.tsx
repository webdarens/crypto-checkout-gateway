import React, { useEffect, useState } from "react";

interface InvoiceView {
  invoice_id: string;
  order_ref: string;
  currency: string;
  expected_amount: string;
  state: "pending" | "confirming" | "paid" | "underpaid" | "expired";
  tx_hash?: string;
}

export function CheckoutStatus({ invoiceId, apiBase }: { invoiceId: string; apiBase: string }) {
  const [invoice, setInvoice] = useState<InvoiceView | null>(null);

  useEffect(() => {
    let active = true;
    const poll = async () => {
      const res = await fetch(`${apiBase}/invoices/${encodeURIComponent(invoiceId)}`);
      if (!res.ok) return;
      const data: InvoiceView = await res.json();
      if (active) setInvoice(data);
    };
    poll();
    const timer = setInterval(poll, 4000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [invoiceId, apiBase]);

  if (!invoice) return <div>Loading invoice...</div>;
  return (
    <div>
      <h3>Order {invoice.order_ref}</h3>
      <p>Amount: {invoice.expected_amount} {invoice.currency}</p>
      <p>Status: <strong>{invoice.state}</strong></p>
      {invoice.tx_hash ? <p>Tx: <code>{invoice.tx_hash}</code></p> : null}
    </div>
  );
}
