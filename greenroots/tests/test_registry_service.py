"""Tests for create/update/remove of sites, plots and members, and allocation transfer."""

import unittest

from greenroots.repository.in_memory_repo import GreenRootsDataStore
from greenroots.core.models import AllotmentSite, Plot, StandardMember, ConcessionaryMember
from greenroots.core.enums import FacilityType, PlotStatus
from greenroots.core.exceptions import (
    DuplicateEntityException,
    InvalidAllocationException,
    MemberAllocationLimitExceededException,
    ValidationError,
)
from greenroots.services.registry_service import RegistryService
from greenroots.services.allocation_service import AllocationService


class TestRegistryService(unittest.TestCase):
    def setUp(self):
        self.store = GreenRootsDataStore()
        self.registry = RegistryService(self.store)
        self.alloc = AllocationService(self.store)
        self.registry.add_site(AllotmentSite("S1", "Riverside", "1 Road", "tw1 1aa", "Pat", "0770", "p@x.org"))
        self.registry.add_plot(Plot("P1", "S1", "1", 100.0, "Front"))
        self.registry.add_plot(Plot("P2", "S1", "2", 50.0, "Back"))
        self.registry.add_member(StandardMember("MEM-001", "Ann", "Lee", "ann@x.org", "07", "addr"))
        self.registry.add_member(ConcessionaryMember("MEM-002", "Bob", "Kay", "bob@x.org", "07", "addr"))

    # --- sites
    def test_update_site(self):
        self.registry.update_site("S1", name="Riverside North", postcode="tw2 2bb")
        site = self.store.sites.get("S1")
        self.assertEqual(site.name, "Riverside North")
        self.assertEqual(site.postcode, "TW2 2BB")

    def test_update_site_facilities(self):
        self.registry.update_site(
            "S1",
            facilities={FacilityType.WATER_TAP, FacilityType.TOOL_LIBRARY},
        )
        site = self.store.sites.get("S1")
        self.assertEqual(site.facilities, {FacilityType.WATER_TAP, FacilityType.TOOL_LIBRARY})

    def test_remove_site_blocked_when_plot_occupied(self):
        self.alloc.allocate_plot("S1", "P1", "MEM-001")
        with self.assertRaises(InvalidAllocationException):
            self.registry.remove_site("S1")

    def test_remove_site_also_removes_its_plots(self):
        self.registry.remove_site("S1")
        self.assertFalse(self.store.sites.exists("S1"))
        self.assertEqual(self.store.plots.count(), 0)

    # --- plots
    def test_add_plot_keeps_site_and_repository_in_step(self):
        self.assertIn("P1", self.store.sites.get("S1").plots)
        self.assertTrue(self.store.plots.exists("P1"))

    def test_duplicate_plot_rejected(self):
        with self.assertRaises(DuplicateEntityException):
            self.registry.add_plot(Plot("P1", "S1", "9", 10.0, "X"))

    def test_update_plot_and_reject_manual_occupied_status(self):
        self.registry.update_plot("P2", size_sqm=75.0, status=PlotStatus.UNDER_MAINTENANCE)
        self.assertEqual(self.store.plots.get("P2").size_sqm, 75.0)
        with self.assertRaises(ValidationError):
            self.registry.update_plot("P1", status=PlotStatus.OCCUPIED)

    def test_remove_occupied_plot_blocked(self):
        self.alloc.allocate_plot("S1", "P1", "MEM-001")
        with self.assertRaises(InvalidAllocationException):
            self.registry.remove_plot("P1")
        self.registry.remove_plot("P2")
        self.assertNotIn("P2", self.store.sites.get("S1").plots)

    # --- members
    def test_next_member_id_never_reuses_after_removal(self):
        self.registry.remove_member("MEM-001")
        self.assertEqual(self.registry.next_member_id(), "MEM-003")

    def test_update_member_and_duplicate_email(self):
        self.registry.update_member("MEM-001", phone="07999", last_name="Smith")
        self.assertEqual(self.store.members.get("MEM-001").full_name, "Ann Smith")
        with self.assertRaises(ValidationError):
            self.registry.update_member("MEM-001", email="bob@x.org")

    def test_remove_member_blocked_with_plots_or_balance(self):
        alloc, _ = self.alloc.allocate_plot("S1", "P1", "MEM-001")
        with self.assertRaises(InvalidAllocationException):
            self.registry.remove_member("MEM-001")
        self.alloc.release_plot(alloc.allocation_id)
        with self.assertRaises(InvalidAllocationException):  # invoice still unpaid
            self.registry.remove_member("MEM-001")

    # --- allocation modification
    def test_transfer_moves_plot_and_issues_new_invoice(self):
        alloc, old_inv = self.alloc.allocate_plot("S1", "P1", "MEM-001")
        new_alloc, new_inv = self.alloc.transfer_allocation(alloc.allocation_id, "MEM-002")
        self.assertFalse(self.store.allocations.get(alloc.allocation_id).is_active)
        self.assertEqual(self.store.plots.get("P1").current_holder_id, "MEM-002")
        self.assertEqual(self.store.members.get("MEM-001").allocated_plots, [])
        self.assertEqual(new_inv.holder_id, "MEM-002")
        self.assertNotEqual(new_inv.invoice_id, old_inv.invoice_id)

    def test_failed_transfer_leaves_allocation_unchanged(self):
        self.registry.add_plot(Plot("P3", "S1", "3", 20.0, "Side"))
        a1, _ = self.alloc.allocate_plot("S1", "P1", "MEM-001")
        self.alloc.allocate_plot("S1", "P2", "MEM-002")
        self.alloc.allocate_plot("S1", "P3", "MEM-002")  # MEM-002 now at the 2-plot limit
        with self.assertRaises(MemberAllocationLimitExceededException):
            self.alloc.transfer_allocation(a1.allocation_id, "MEM-002")
        self.assertTrue(self.store.allocations.get(a1.allocation_id).is_active)
        self.assertEqual(self.store.plots.get("P1").current_holder_id, "MEM-001")


if __name__ == "__main__":
    unittest.main()
