"""Unit Tests for GreenRoots Domain Model Entities and OOP Invariants"""

import unittest
from greenroots.core.models import (
    StandardMember,
    ConcessionaryMember,
    Plot,
    AllotmentSite,
)
from greenroots.core.enums import (
    MemberType,
    ConcessionType,
    PlotStatus,
    FacilityType,
)
from greenroots.core.exceptions import ValidationError


class TestDomainModels(unittest.TestCase):

    def test_standard_member_creation_and_properties(self):
        member = StandardMember(
            holder_id="MEM-001",
            first_name="Alice",
            last_name="Greenwood",
            email="alice.greenwood@example.co.uk",
            phone="07700900123",
            address="14 Willow Lane, London",
        )
        self.assertEqual(member.holder_id, "MEM-001")
        self.assertEqual(member.full_name, "Alice Greenwood")
        self.assertEqual(member.member_type, MemberType.STANDARD)
        self.assertEqual(member.concession_discount_rate, 0.0)
        self.assertEqual(member.allocated_plots, [])

    def test_concessionary_member_polymorphic_discount(self):
        concession = ConcessionaryMember(
            holder_id="MEM-002",
            first_name="Arthur",
            last_name="Pendleton",
            email="arthur.p@example.co.uk",
            phone="07700900456",
            address="8 Meadow Close, London",
            concession_type=ConcessionType.SENIOR,
            discount_percentage=30.0,
            proof_verified=True,
        )
        self.assertEqual(concession.member_type, MemberType.CONCESSIONARY)
        self.assertEqual(concession.concession_type, ConcessionType.SENIOR)
        self.assertAlmostEqual(concession.concession_discount_rate, 0.30)

        # Unverified proof should yield 0 discount
        concession.proof_verified = False
        self.assertEqual(concession.concession_discount_rate, 0.0)

    def test_member_validation_rejection(self):
        # Blank name
        with self.assertRaises(ValidationError):
            StandardMember(
                holder_id="MEM-ERR",
                first_name="",
                last_name="Smith",
                email="valid@example.org",
                phone="123",
                address="Addr",
            )

        # Invalid email syntax
        with self.assertRaises(ValidationError):
            StandardMember(
                holder_id="MEM-ERR",
                first_name="Bob",
                last_name="Smith",
                email="not-an-email",
                phone="123",
                address="Addr",
            )

    def test_plot_lifecycle_and_encapsulation(self):
        plot = Plot(
            plot_id="PLT-101",
            site_id="SITE-01",
            plot_number="12A",
            size_sqm=125.0,
            location_description="South-west corner with afternoon sun",
            status=PlotStatus.AVAILABLE,
            annual_base_rate_per_sqm=0.60,
        )
        self.assertTrue(plot.is_available())
        self.assertIsNone(plot.current_holder_id)

        plot.mark_allocated("MEM-001")
        self.assertFalse(plot.is_available())
        self.assertEqual(plot.status, PlotStatus.OCCUPIED)
        self.assertEqual(plot.current_holder_id, "MEM-001")

        plot.mark_vacated()
        self.assertTrue(plot.is_available())
        self.assertEqual(plot.status, PlotStatus.AVAILABLE)
        self.assertIsNone(plot.current_holder_id)

    def test_plot_invalid_size_rejected(self):
        with self.assertRaises(ValidationError):
            Plot(
                plot_id="PLT-BAD",
                site_id="SITE-01",
                plot_number="1",
                size_sqm=-50.0,
                location_description="Invalid plot",
            )

    def test_allotment_site_composition_and_metrics(self):
        site = AllotmentSite(
            site_id="SITE-01",
            name="Richmond Green Allotments",
            address="Kew Road, Richmond",
            postcode="TW9 2PQ",
            site_manager="Eleanor Vance",
            manager_phone="02081234567",
            manager_email="eleanor@richmondallotments.org",
            facilities={FacilityType.WATER_TAP, FacilityType.COMMUNAL_SHED},
        )
        self.assertEqual(site.total_plots, 0)
        self.assertEqual(len(site.facilities), 2)

        plot1 = Plot("P1", "SITE-01", "1", 100.0, "North")
        plot2 = Plot("P2", "SITE-01", "2", 150.0, "South")
        site.add_plot(plot1)
        site.add_plot(plot2)

        self.assertEqual(site.total_plots, 2)
        self.assertEqual(site.available_plots_count, 2)
        self.assertEqual(site.occupied_plots_count, 0)
        self.assertEqual(site.occupancy_rate_percentage, 0.0)

        plot1.mark_allocated("MEM-001")
        self.assertEqual(site.occupied_plots_count, 1)
        self.assertEqual(site.available_plots_count, 1)
        self.assertEqual(site.occupancy_rate_percentage, 50.0)


if __name__ == "__main__":
    unittest.main()
