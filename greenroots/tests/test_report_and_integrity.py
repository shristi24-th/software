"""Unit Tests for Reporting Charts, Domain Validation Hardening, and Service Integrity."""

import contextlib
import io
import os
import tempfile
import unittest

from main import run_cli_overview, seed_sample_data

from greenroots.core.enums import AnnouncementCategory, InvoiceStatus, PaymentMethod
from greenroots.core.exceptions import EntityNotFoundException, ValidationError
from greenroots.core.models import AllotmentSite, ChargeInvoice, Plot, StandardMember
from greenroots.repository.in_memory_repo import GreenRootsDataStore, ReceiptRepository
from greenroots.services.announcement_service import (
    AnnouncementObserver,
    AnnouncementService,
    AuditNotificationLogger,
)
from greenroots.services.finance_service import FinanceService
from greenroots.services.persistence_service import PersistenceService
from greenroots.services.report_service import ReportService


class TestReportAndIntegrity(unittest.TestCase):

    def setUp(self):
        self.store = GreenRootsDataStore()
        self.site = AllotmentSite(
            site_id="SITE-01",
            name="St Mary's Riverside Allotments",
            address="Waldegrave Road",
            postcode="TW1 4SX",
            site_manager="George Davies",
            manager_phone="07700900142",
            manager_email="george@stmarys.org.uk",
        )
        self.store.sites.add(self.site)
        self.plot = Plot("P101", "SITE-01", "Plot 1A", 100.0, "Riverside")
        self.site.add_plot(self.plot)
        self.store.plots.add(self.plot)

    def test_plot_constructor_rejects_negative_rate_and_blank_number(self):
        with self.assertRaises(ValidationError):
            Plot("P-BAD1", "SITE-01", "", 100.0, "Zone A")
        with self.assertRaises(ValidationError):
            Plot("P-BAD2", "SITE-01", "Plot 2", 100.0, "Zone A", annual_base_rate_per_sqm=-0.10)

    def test_site_rejects_invalid_manager_email(self):
        with self.assertRaises(ValidationError):
            AllotmentSite("S-BAD", "Bad Site", "Addr", "TW1 1AA", "Mgr", "07000", "invalid-email")
        with self.assertRaises(ValidationError):
            self.site.manager_email = "not-an-email"

    def test_zero_total_invoice_is_marked_paid(self):
        inv = ChargeInvoice("INV-FREE", "ALC-1", "SITE-01", "P101", "MEM-1", 50.0, 0.0, 50.0)
        self.assertEqual(inv.total_due, 0.0)
        self.assertEqual(inv.status, InvoiceStatus.PAID)

    def test_announcement_rejects_unknown_site_id(self):
        svc = AnnouncementService(self.store)
        with self.assertRaises(EntityNotFoundException):
            svc.publish_announcement(
                title="Gate Maintenance",
                description="Gate locked tomorrow.",
                category=AnnouncementCategory.MAINTENANCE,
                site_id="SITE-999",
            )

    def test_corrupt_json_import_preserves_existing_store(self):
        persistence = PersistenceService(self.store)
        with tempfile.TemporaryDirectory() as tmpdir:
            bad_file = os.path.join(tmpdir, "corrupt.json")
            with open(bad_file, "w", encoding="utf-8") as f:
                f.write("{invalid json")
            with self.assertRaises(Exception):
                persistence.import_all_from_json(bad_file, clear_existing=True)

        # Existing in-memory data must remain intact
        self.assertEqual(self.store.sites.count(), 1)
        self.assertEqual(self.store.plots.count(), 1)

    def test_financial_chart_uses_short_title_and_legend(self):
        # Record an invoice so the doughnut chart renders wedges and a legend
        inv = ChargeInvoice("INV-1", "ALC-1", "SITE-01", "P101", "MEM-1", 50.0, 12.5, 0.0, amount_paid=25.0)
        self.store.invoices.add(inv)
        report = ReportService(self.store)
        fig = report.create_financial_chart()
        ax = fig.axes[0]
        self.assertEqual(ax.get_title(), "Fees Collected vs Outstanding Arrears")
        legend = ax.get_legend()
        self.assertIsNotNone(legend)
        legend_texts = [t.get_text() for t in legend.get_texts()]
        self.assertTrue(any("Collected" in txt for txt in legend_texts))
        self.assertTrue(any("Arrears" in txt for txt in legend_texts))

    def test_announcement_observer_dispatch_and_detach(self):
        received = []

        class SpyObserver(AnnouncementObserver):
            def update(self, announcement):
                received.append(announcement.title)

        svc = AnnouncementService(self.store)
        spy = SpyObserver()
        svc.attach_observer(spy)
        svc.publish_announcement(
            title="Water Maintenance",
            description="Tap shutoff at 10am.",
            category=AnnouncementCategory.MAINTENANCE,
            site_id="SITE-01",
        )
        self.assertEqual(received, ["Water Maintenance"])
        # Default AuditNotificationLogger observer also recorded the broadcast
        audit_logger = next(obs for obs in svc._observers if isinstance(obs, AuditNotificationLogger))
        self.assertEqual(len(audit_logger.logs), 1)
        self.assertIn("Water Maintenance", audit_logger.logs[0])

        svc.detach_observer(spy)
        svc.publish_announcement(
            title="Annual General Meeting",
            description="All members welcome.",
            category=AnnouncementCategory.COMMUNITY_EVENT,
            site_id=None,
        )
        self.assertEqual(received, ["Water Maintenance"])
        self.assertEqual(len(audit_logger.logs), 2)

    def test_receipt_repository_tracks_and_clears_receipts(self):
        self.assertIsInstance(self.store.receipts, ReceiptRepository)
        member = StandardMember("MEM-1", "Alice", "Greenwood", "alice@example.org", "07000", "1 Lane")
        self.store.members.add(member)
        inv = ChargeInvoice("INV-R1", "ALC-1", "SITE-01", "P101", "MEM-1", 50.0, 0.0, 0.0)
        self.store.invoices.add(inv)
        finance = FinanceService(self.store)
        _, receipt = finance.record_payment("INV-R1", 20.0, PaymentMethod.DEBIT_CARD)

        self.assertEqual(self.store.receipts.count(), 1)
        self.assertEqual(self.store.receipts.get_receipts_for_invoice("INV-R1"), [receipt])
        self.assertEqual(finance.get_receipt(receipt.receipt_id), receipt)
        self.assertEqual(finance.get_all_receipts(), [receipt])

        self.store.clear_all()
        self.assertEqual(self.store.receipts.count(), 0)

    def test_past_due_unpaid_invoice_reports_overdue(self):
        overdue_inv = ChargeInvoice(
            "INV-LATE", "ALC-1", "SITE-01", "P101", "MEM-1",
            50.0, 12.5, 0.0, due_date="2020-01-01"
        )
        self.assertEqual(overdue_inv.status, InvoiceStatus.OVERDUE)
        overdue_inv.record_payment_credit(20.0)
        self.assertEqual(overdue_inv.status, InvoiceStatus.OVERDUE)
        overdue_inv.record_payment_credit(42.5)
        self.assertEqual(overdue_inv.status, InvoiceStatus.PAID)

    def test_update_and_remove_announcement(self):
        svc = AnnouncementService(self.store)
        ann = svc.publish_announcement(
            title="Initial Notice",
            description="Gate painting on Monday.",
            category=AnnouncementCategory.MAINTENANCE,
            site_id="SITE-01",
        )
        updated = svc.update_announcement(
            ann.announcement_id,
            title="Updated Notice",
            description="Moved to Tuesday.",
            category=AnnouncementCategory.FACILITY_CLOSURE,
            site_id=None,
        )
        self.assertEqual(updated.title, "Updated Notice")
        self.assertEqual(updated.category, AnnouncementCategory.FACILITY_CLOSURE)
        self.assertIsNone(updated.site_id)

        with self.assertRaises(ValidationError):
            svc.update_announcement(ann.announcement_id, title="   ")
        with self.assertRaises(EntityNotFoundException):
            svc.update_announcement(ann.announcement_id, site_id="SITE-MISSING")

        svc.remove_announcement(ann.announcement_id)
        self.assertEqual(svc.get_all_announcements(), [])
        with self.assertRaises(EntityNotFoundException):
            svc.remove_announcement(ann.announcement_id)

    def test_cli_overview_outputs_seeded_network_metrics(self):
        seeded = GreenRootsDataStore()
        seed_sample_data(seeded)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            run_cli_overview(seeded)
        output = buf.getvalue()
        self.assertIn("Total Managed Sites        : 4", output)
        self.assertIn("Total Allotment Plots       : 14", output)
        self.assertIn("SITE-01", output)
        self.assertIn("SITE-04", output)
        self.assertIn("405.38", output)

    def test_occupancy_and_empty_charts_render_cleanly(self):
        empty_report = ReportService(GreenRootsDataStore())
        empty_occ = empty_report.create_occupancy_chart()
        self.assertIn("No Site Data Available", [t.get_text() for t in empty_occ.axes[0].texts])
        empty_fin = empty_report.create_financial_chart()
        self.assertIn("No Billing Data Recorded", [t.get_text() for t in empty_fin.axes[0].texts])

        pop_report = ReportService(self.store)
        occ_fig = pop_report.create_occupancy_chart()
        ax = occ_fig.axes[0]
        self.assertEqual(ax.get_title(), "Plot Occupancy Breakdown by Allotment Site")
        legend_labels = [t.get_text() for t in ax.get_legend().get_texts()]
        self.assertEqual(legend_labels, ["Occupied", "Available"])


if __name__ == "__main__":
    unittest.main()
