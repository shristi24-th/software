"""Unit Tests for Allocation Service and Domain Invariant Rules"""

import unittest
from greenroots.repository.in_memory_repo import GreenRootsDataStore
from greenroots.core.models import (
    AllotmentSite,
    Plot,
    StandardMember,
)
from greenroots.core.enums import PlotStatus, FacilityType
from greenroots.core.exceptions import (
    PlotNotAvailableException,
    MemberAllocationLimitExceededException,
)
from greenroots.services.allocation_service import AllocationService


class TestAllocationRules(unittest.TestCase):

    def setUp(self):
        self.store = GreenRootsDataStore()
        self.service = AllocationService(self.store)

        # Setup site
        self.site = AllotmentSite(
            site_id="SITE-01",
            name="GreenRoots Central",
            address="Station Road, London",
            postcode="W1 1AA",
            site_manager="Sarah Connor",
            manager_phone="07700900111",
            manager_email="sarah@greenroots.org",
            facilities={FacilityType.WATER_TAP},
        )
        self.store.sites.add(self.site)

        # Setup plots
        self.plot1 = Plot("P-01", "SITE-01", "Plot 1", 100.0, "Zone A")
        self.plot2 = Plot("P-02", "SITE-01", "Plot 2", 120.0, "Zone B")
        self.plot3 = Plot("P-03", "SITE-01", "Plot 3", 150.0, "Zone C")
        self.store.plots.add(self.plot1)
        self.store.plots.add(self.plot2)
        self.store.plots.add(self.plot3)
        self.site.add_plot(self.plot1)
        self.site.add_plot(self.plot2)
        self.site.add_plot(self.plot3)

        # Setup member
        self.member = StandardMember("M-01", "David", "Miller", "david@miller.co.uk", "07700900222", "Flat 4, London")
        self.store.members.add(self.member)

    def test_successful_plot_allocation(self):
        alloc, invoice = self.service.allocate_plot("SITE-01", "P-01", "M-01")

        self.assertIsNotNone(alloc)
        self.assertTrue(alloc.is_active)
        self.assertEqual(alloc.plot_id, "P-01")
        self.assertEqual(alloc.holder_id, "M-01")

        # Invariant check: Plot status is OCCUPIED
        self.assertEqual(self.plot1.status, PlotStatus.OCCUPIED)
        self.assertEqual(self.plot1.current_holder_id, "M-01")
        self.assertIn("P-01", self.member.allocated_plots)

        # Check auto-generated invoice
        self.assertIsNotNone(invoice)
        self.assertEqual(invoice.holder_id, "M-01")
        self.assertEqual(invoice.plot_id, "P-01")

    def test_prevent_allocating_already_occupied_plot(self):
        # First allocation
        self.service.allocate_plot("SITE-01", "P-01", "M-01")

        # Second member
        member2 = StandardMember("M-02", "Emma", "Watson", "emma@example.org", "07700900333", "London")
        self.store.members.add(member2)

        # Invariant check: attempting to allocate P-01 again must raise PlotNotAvailableException
        with self.assertRaises(PlotNotAvailableException):
            self.service.allocate_plot("SITE-01", "P-01", "M-02")

    def test_enforce_maximum_plots_per_holder(self):
        # Allocate 2 plots (allowed limit)
        self.service.allocate_plot("SITE-01", "P-01", "M-01")
        self.service.allocate_plot("SITE-01", "P-02", "M-01")

        # Attempting 3rd plot must raise MemberAllocationLimitExceededException
        with self.assertRaises(MemberAllocationLimitExceededException):
            self.service.allocate_plot("SITE-01", "P-03", "M-01")

    def test_plot_release_lifecycle(self):
        alloc, _ = self.service.allocate_plot("SITE-01", "P-01", "M-01")
        self.assertEqual(self.plot1.status, PlotStatus.OCCUPIED)

        # Release plot
        released_alloc = self.service.release_plot(alloc.allocation_id, reason="Relocating out of area")
        self.assertFalse(released_alloc.is_active)
        self.assertTrue(self.plot1.is_available())
        self.assertEqual(self.plot1.status, PlotStatus.AVAILABLE)
        self.assertIsNone(self.plot1.current_holder_id)
        self.assertNotIn("P-01", self.member.allocated_plots)


if __name__ == "__main__":
    unittest.main()
