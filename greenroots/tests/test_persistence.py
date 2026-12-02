"""Unit Tests for JSON & CSV User-Initiated Persistence Service"""

import unittest
import os
import tempfile
from greenroots.repository.in_memory_repo import GreenRootsDataStore
from greenroots.core.models import (
    AllotmentSite,
    Plot,
    StandardMember,
    ConcessionaryMember,
)
from greenroots.core.enums import FacilityType, ConcessionType
from greenroots.services.persistence_service import PersistenceService


class TestPersistenceService(unittest.TestCase):

    def setUp(self):
        self.store = GreenRootsDataStore()
        self.service = PersistenceService(self.store)

        self.site = AllotmentSite(
            "SITE-JSON-01", "Kew Gardens Plots", "Kew Road", "TW9 3AB",
            "Inspector Root", "07888", "kew@allot.uk",
            {FacilityType.WATER_TAP, FacilityType.COMPOSTING_BAY}
        )
        self.plot = Plot("P-JSON-01", "SITE-JSON-01", "101", 110.0, "East border")
        self.site.add_plot(self.plot)
        self.store.sites.add(self.site)
        self.store.plots.add(self.plot)

        self.std_member = StandardMember("M-STD", "Liam", "Neeson", "liam@taken.org", "07111", "London")
        self.conc_member = ConcessionaryMember(
            "M-CNC", "Maggie", "Smith", "maggie@downton.org", "07222", "London",
            concession_type=ConcessionType.SENIOR, discount_percentage=35.0
        )
        self.store.members.add(self.std_member)
        self.store.members.add(self.conc_member)

    def test_json_export_and_import_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            json_file = os.path.join(tmpdir, "snapshot_test.json")

            # 1. Export
            export_stats = self.service.export_all_to_json(json_file)
            self.assertEqual(export_stats["sites"], 1)
            self.assertEqual(export_stats["members"], 2)
            self.assertTrue(os.path.exists(json_file))

            # 2. Clear in-memory datastore
            self.store.clear_all()
            self.assertEqual(self.store.sites.count(), 0)
            self.assertEqual(self.store.members.count(), 0)

            # 3. Import
            import_stats = self.service.import_all_from_json(json_file, clear_existing=True)
            self.assertEqual(import_stats["sites"], 1)
            self.assertEqual(import_stats["plots"], 1)
            self.assertEqual(import_stats["members"], 2)

            restored_site = self.store.sites.get("SITE-JSON-01")
            self.assertIsNotNone(restored_site)
            self.assertEqual(restored_site.name, "Kew Gardens Plots")

            restored_conc = self.store.members.get("M-CNC")
            self.assertIsNotNone(restored_conc)
            self.assertAlmostEqual(restored_conc.concession_discount_rate, 0.35)

    def test_csv_export(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            plots_csv = os.path.join(tmpdir, "plots.csv")
            members_csv = os.path.join(tmpdir, "members.csv")

            p_count = self.service.export_plots_to_csv(plots_csv)
            m_count = self.service.export_members_to_csv(members_csv)

            self.assertEqual(p_count, 1)
            self.assertEqual(m_count, 2)
            self.assertTrue(os.path.exists(plots_csv))
            self.assertTrue(os.path.exists(members_csv))


if __name__ == "__main__":
    unittest.main()
