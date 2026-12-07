"""GreenRoots Community Allotment Management System
Finance & Ledger Management Service
"""

from typing import List, Tuple, Dict, Any, Optional

from greenroots.core.models import (
    ChargeInvoice,
    Payment,
    Receipt,
    PlotHolder,
    Plot,
    AllotmentSite,
)
from greenroots.core.enums import PaymentMethod, PaymentType, InvoiceStatus
from greenroots.core.exceptions import (
    InvalidPaymentException,
    ExcessivePaymentException,
)
from greenroots.repository.in_memory_repo import GreenRootsDataStore


class FinanceService:
    """Oversees invoice billing, payment reconciliation, and receipt generation."""

    def __init__(self, data_store: GreenRootsDataStore):
        self._store = data_store

    def record_payment(
        self,
        invoice_id: str,
        amount: float,
        payment_method: PaymentMethod,
        payment_type: PaymentType = PaymentType.ONE_OFF,
        notes: str = "",
    ) -> Tuple[Payment, Receipt]:
        """Processes and records a simulated payment against a maintenance charge invoice.

        Enforces financial integrity:
        1. Validates invoice existence.
        2. Rejects zero or negative amounts.
        3. Prevents payments exceeding remaining arrears.
        4. Updates invoice balance and status atomically.
        5. Generates an authentic immutable receipt voucher.
        """
        invoice: ChargeInvoice = self._store.invoices.get_or_fail(invoice_id)
        amount = round(float(amount), 2)

        if amount <= 0:
            raise InvalidPaymentException("Payment settlement amount must be strictly positive.")

        outstanding = invoice.outstanding_balance
        if amount > outstanding:
            raise ExcessivePaymentException(invoice_id, amount, outstanding)

        # Retrieve associated domain entities for receipt generation
        member: Optional[PlotHolder] = self._store.members.get(invoice.holder_id)
        plot: Optional[Plot] = self._store.plots.get(invoice.plot_id)
        site: Optional[AllotmentSite] = self._store.sites.get(invoice.site_id)

        member_name = member.full_name if member else f"Member {invoice.holder_id}"
        site_name = site.name if site else f"Site {invoice.site_id}"
        plot_number = plot.plot_number if plot else invoice.plot_id

        # Create payment transaction entity
        payment = Payment(
            payment_id="",
            invoice_id=invoice_id,
            holder_id=invoice.holder_id,
            amount=amount,
            payment_method=payment_method,
            payment_type=payment_type,
            notes=notes,
        )
        self._store.payments.add(payment)

        # Atomically credit invoice
        invoice.record_payment_credit(amount)

        # Generate official receipt
        receipt = Receipt(
            receipt_id="",
            payment=payment,
            invoice=invoice,
            member_name=member_name,
            site_name=site_name,
            plot_number=plot_number,
            remaining_balance=invoice.outstanding_balance,
        )
        self._store.receipts.add(receipt)

        return payment, receipt

    def get_financial_summary(self) -> Dict[str, Any]:
        """Aggregates overall financial posture across all sites."""
        invoices = self._store.invoices.get_all()
        total_billed = sum(i.total_due for i in invoices)
        total_collected = sum(i.amount_paid for i in invoices)
        total_outstanding = sum(i.outstanding_balance for i in invoices)

        payments = self._store.payments.get_all()
        settled_invoices_count = sum(1 for i in invoices if i.status == InvoiceStatus.PAID)
        pending_invoices_count = sum(1 for i in invoices if i.status != InvoiceStatus.PAID)

        return {
            "total_billed": round(total_billed, 2),
            "total_collected": round(total_collected, 2),
            "total_outstanding": round(total_outstanding, 2),
            "total_transactions": len(payments),
            "settled_invoices_count": settled_invoices_count,
            "pending_invoices_count": pending_invoices_count,
            "collection_rate_percentage": round(
                (total_collected / total_billed * 100.0) if total_billed > 0 else 0.0, 1
            ),
        }

    def get_receipt(self, receipt_id: str) -> Optional[Receipt]:
        return self._store.receipts.get(receipt_id)

    def get_receipts_for_invoice(self, invoice_id: str) -> List[Receipt]:
        """Returns all payment receipts recorded against a given invoice."""
        self._store.invoices.get_or_fail(invoice_id)
        return self._store.receipts.get_receipts_for_invoice(invoice_id)

    def get_all_receipts(self) -> List[Receipt]:
        return self._store.receipts.get_all()
