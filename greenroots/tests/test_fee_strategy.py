"""Unit Tests for Strategy Pattern Fee Calculations"""

import unittest
from greenroots.core.models import (
    StandardMember,
    ConcessionaryMember,
    Plot,
    AllotmentSite,
)
from greenroots.core.enums import FacilityType, ConcessionType
from greenroots.services.fee_strategy import (
    StandardFeeStrategy,
    ConcessionFeeStrategy,
    FeeCalculationContext,
)


class TestFeeStrategy(unittest.TestCase):

    def setUp(self):
        self.site = AllotmentSite(
            site_id="SITE-01",
            name="St Mary's Riverside Allotments",
            address="Waldegrave Road, Strawberry Hill",
            postcode="TW1 4SX",
            site_manager="George Davies",
            manager_phone="07700900789",
            manager_email="george@stmarys-allotments.org",
            facilities={FacilityType.WATER_TAP, FacilityType.TOOL_LIBRARY},
        )
        # Plot: 100 sqm @ £0.50/sqm = £50 base rate
        self.plot = Plot(
            plot_id="PLT-01",
            site_id="SITE-01",
            plot_number="1",
            size_sqm=100.0,
            location_description="Sunny riverbank",
            annual_base_rate_per_sqm=0.50,
        )
        self.standard_member = StandardMember("M1", "John", "Doe", "john@example.com", "123", "Twickenham")
        self.concession_member = ConcessionaryMember(
            "M2", "Jane", "Elder", "jane@example.com", "456", "Twickenham",
            concession_type=ConcessionType.SENIOR,
            discount_percentage=25.0,
            proof_verified=True,
        )
        self.context = FeeCalculationContext()

    def test_standard_fee_calculation(self):
        # 100 sqm * 0.50 = 50.00 base
        # 2 facilities * 12.50 = 25.00 facilities
        # Total = 75.00, discount = 0.00
        breakdown = self.context.calculate_invoice_breakdown(self.plot, self.site, self.standard_member)

        self.assertAlmostEqual(breakdown.base_charge, 50.00)
        self.assertAlmostEqual(breakdown.facility_charge, 25.00)
        self.assertAlmostEqual(breakdown.concession_discount, 0.00)
        self.assertAlmostEqual(breakdown.total_due, 75.00)

    def test_concessionary_fee_calculation(self):
        # Base: 50.00, Facilities: 25.00 -> Subtotal: 75.00
        # Concession discount (25% of 75.00): 18.75
        # Total Due: 75.00 - 18.75 = 56.25
        breakdown = self.context.calculate_invoice_breakdown(self.plot, self.site, self.concession_member)

        self.assertAlmostEqual(breakdown.base_charge, 50.00)
        self.assertAlmostEqual(breakdown.facility_charge, 25.00)
        self.assertAlmostEqual(breakdown.subtotal, 75.00)
        self.assertAlmostEqual(breakdown.concession_discount, 18.75)
        self.assertAlmostEqual(breakdown.total_due, 56.25)

    def test_strategy_selection_dynamism(self):
        strat_standard = self.context.determine_strategy(self.standard_member)
        self.assertIsInstance(strat_standard, StandardFeeStrategy)

        strat_concession = self.context.determine_strategy(self.concession_member)
        self.assertIsInstance(strat_concession, ConcessionFeeStrategy)


if __name__ == "__main__":
    unittest.main()
