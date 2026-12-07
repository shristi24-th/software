"""Unit Tests for Finance Service, Payments, Invoices and Receipts"""

import unittest
from greenroots.repository.in_memory_repo import GreenRootsDataStore
from greenroots.core.models import (
    AllotmentSite,
    Plot,
    StandardMember,
    ChargeInvoice,
)
from greenroots.core.enums import (
    PaymentMethod,
    PaymentType,
    InvoiceStatus,
)
from greenroots.core.exceptions import (
    EntityNotFoundException,
    InvalidPaymentException,
    ExcessivePaymentException,
)
from greenroots.services.finance_service import FinanceService


class TestFinanceService(unittest.TestCase):

    def setUp(self):
        self.store = GreenRootsDataStore()
        self.finance = FinanceService(self.store)

        self.site = AllotmentSite("S1", "Sunny Hill", "Hill Way", "SW19 1AA", "Mark Bell", "07123", "mark@allot.uk")
        self.plot = Plot("P1", "S1", "Plot 10", 100.0, "Sunny section")
        self.member = StandardMember("M1", "Fiona", "Gallagher", "fiona@example.com", "07987", "London")

        self.store.sites.add(self.site)
        self.store.plots.add(self.plot)
        self.store.members.add(self.member)

        # Create an invoice of £100.00
        self.invoice = ChargeInvoice(
            invoice_id="INV-TEST-01",
            allocation_id="ALC-01",
            site_id="S1",
            plot_id="P1",
            holder_id="M1",
            base_charge=80.00,
            facility_charge=20.00,
            concession_discount=0.00,
        )
        self.store.invoices.add(self.invoice)

    def test_one_off_full_payment(self):
        self.assertEqual(self.invoice.total_due, 100.00)
        self.assertEqual(self.invoice.outstanding_balance, 100.00)
        self.assertEqual(self.invoice.status, InvoiceStatus.PENDING)

        payment, receipt = self.finance.record_payment(
            invoice_id="INV-TEST-01",
            amount=100.00,
            payment_method=PaymentMethod.DEBIT_CARD,
            payment_type=PaymentType.ONE_OFF,
        )

        self.assertEqual(payment.amount, 100.00)
        self.assertEqual(self.invoice.outstanding_balance, 0.00)
        self.assertEqual(self.invoice.status, InvoiceStatus.PAID)
        self.assertEqual(receipt.remaining_balance, 0.00)

        printable = receipt.generate_printable_receipt()
        self.assertIn("GREENROOTS COMMUNITY ALLOTMENT ASSOCIATION", printable)
        self.assertIn("PAID IN FULL", printable)

    def test_instalment_payments(self):
        # 1st instalment: £40.00
        pmt1, rcp1 = self.finance.record_payment(
            invoice_id="INV-TEST-01",
            amount=40.00,
            payment_method=PaymentMethod.BANK_TRANSFER,
            payment_type=PaymentType.INSTALMENT,
        )
        self.assertEqual(self.invoice.outstanding_balance, 60.00)
        self.assertEqual(self.invoice.status, InvoiceStatus.PARTIALLY_PAID)

        # 2nd instalment: £60.00 (settles balance)
        pmt2, rcp2 = self.finance.record_payment(
            invoice_id="INV-TEST-01",
            amount=60.00,
            payment_method=PaymentMethod.BANK_TRANSFER,
            payment_type=PaymentType.INSTALMENT,
        )
        self.assertEqual(self.invoice.outstanding_balance, 0.00)
        self.assertEqual(self.invoice.status, InvoiceStatus.PAID)

    def test_reject_excessive_payment(self):
        # Attempting to pay £150 on £100 invoice
        with self.assertRaises(ExcessivePaymentException):
            self.finance.record_payment(
                invoice_id="INV-TEST-01",
                amount=150.00,
                payment_method=PaymentMethod.CASH,
            )

    def test_reject_negative_or_zero_payment(self):
        with self.assertRaises(InvalidPaymentException):
            self.finance.record_payment(
                invoice_id="INV-TEST-01",
                amount=-25.00,
                payment_method=PaymentMethod.DEBIT_CARD,
            )

        with self.assertRaises(InvalidPaymentException):
            self.finance.record_payment(
                invoice_id="INV-TEST-01",
                amount=0.00,
                payment_method=PaymentMethod.DEBIT_CARD,
            )

    def test_receipts_lookup_for_instalments(self):
        _, first = self.finance.record_payment("INV-TEST-01", 25.00, PaymentMethod.CASH, PaymentType.INSTALMENT)
        _, second = self.finance.record_payment("INV-TEST-01", 25.00, PaymentMethod.DEBIT_CARD, PaymentType.INSTALMENT)
        inv_receipts = self.finance.get_receipts_for_invoice("INV-TEST-01")
        self.assertEqual(inv_receipts, [first, second])
        self.assertEqual(inv_receipts[0].remaining_balance, 75.00)
        self.assertEqual(inv_receipts[-1].remaining_balance, 50.00)

    def test_get_receipts_for_unknown_invoice_raises(self):
        with self.assertRaises(EntityNotFoundException):
            self.finance.get_receipts_for_invoice("INV-MISSING")


if __name__ == "__main__":
    unittest.main()
