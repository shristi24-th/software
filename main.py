"""GreenRoots Community Allotment Management System
Application Entry Point and Sample Data Seeding

Usage:
    python main.py             # Launches Tkinter GUI
    python main.py --cli       # Demonstrates CLI / Headless Overview
    python main.py --test      # Executes the automated unit testing suite
"""

import sys
import unittest
from datetime import datetime

from greenroots.repository.in_memory_repo import GreenRootsDataStore
from greenroots.core.models import (
    AllotmentSite,
    Plot,
    StandardMember,
    ConcessionaryMember,
    Announcement,
)
from greenroots.core.enums import (
    PlotStatus,
    ConcessionType,
    FacilityType,
    PaymentMethod,
    PaymentType,
    AnnouncementCategory,
)
from greenroots.services.allocation_service import AllocationService
from greenroots.services.finance_service import FinanceService
from greenroots.services.report_service import ReportService


def seed_sample_data(store: GreenRootsDataStore) -> None:
    """Populates realistic community allotment data across Greater London."""

    # 1. Allotment Sites
    site1 = AllotmentSite(
        site_id="SITE-01",
        name="St Mary's Riverside Allotments",
        address="Waldegrave Road, Strawberry Hill",
        postcode="TW1 4SX",
        site_manager="George Davies",
        manager_phone="07700 900142",
        manager_email="george.davies@stmarys-allotments.org.uk",
        facilities={FacilityType.WATER_TAP, FacilityType.COMMUNAL_SHED, FacilityType.COMPOSTING_BAY},
    )
    site2 = AllotmentSite(
        site_id="SITE-02",
        name="Richmond Green Allotments",
        address="Old Palace Lane, Richmond",
        postcode="TW9 1NZ",
        site_manager="Eleanor Vance",
        manager_phone="07700 900288",
        manager_email="eleanor.vance@richmond-allotments.org.uk",
        facilities={FacilityType.WATER_TAP, FacilityType.TOOL_LIBRARY, FacilityType.SECURITY_FENCING, FacilityType.TOILET},
    )
    site3 = AllotmentSite(
        site_id="SITE-03",
        name="Kew Botanical Meadow Plots",
        address="Mortlake Road, Kew",
        postcode="TW9 4DY",
        site_manager="Marcus Thorne",
        manager_phone="07700 900355",
        manager_email="m.thorne@kewmeadows.org.uk",
        facilities={FacilityType.WATER_TAP, FacilityType.COMPOSTING_BAY, FacilityType.TOOL_LIBRARY},
    )
    site4 = AllotmentSite(
        site_id="SITE-04",
        name="Hampton Heritage Community Plots",
        address="High Street, Hampton",
        postcode="TW12 2ET",
        site_manager="Claire Sterling",
        manager_phone="07700 900491",
        manager_email="c.sterling@hampton-allotments.org.uk",
        facilities={FacilityType.WATER_TAP, FacilityType.COMMUNAL_SHED},
    )

    for s in (site1, site2, site3, site4):
        store.sites.add(s)

    # 2. Plots for each site
    plots_spec = [
        # Site 1
        ("P101", "SITE-01", "Plot 1A", 125.0, "Riverside frontage, premium silt soil", 0.55),
        ("P102", "SITE-01", "Plot 1B", 100.0, "Central pathway, partial shade", 0.50),
        ("P103", "SITE-01", "Plot 2",  150.0, "South border, full afternoon sun", 0.50),
        ("P104", "SITE-01", "Plot 3",  75.0,  "Raised bed terrace, accessible tap", 0.60),
        ("P105", "SITE-01", "Plot 4",  200.0, "North orchard boundary", 0.45),
        # Site 2
        ("P201", "SITE-02", "Plot 10", 120.0, "West meadow gate, rich loam soil", 0.50),
        ("P202", "SITE-02", "Plot 11", 100.0, "Beside tool shed and rainwater butt", 0.50),
        ("P203", "SITE-02", "Plot 12", 180.0, "Perimeter plot with mature fruit trees", 0.50),
        ("P204", "SITE-02", "Plot 13", 90.0,  "East hedge, morning sunlight", 0.50),
        # Site 3
        ("P301", "SITE-03", "Plot K1", 110.0, "Sheltered woodland margin", 0.50),
        ("P302", "SITE-03", "Plot K2", 140.0, "Open meadow terrace", 0.50),
        ("P303", "SITE-03", "Plot K3", 80.0,  "Organic herb garden zone", 0.60),
        # Site 4
        ("P401", "SITE-04", "Plot H1", 130.0, "Main avenue frontage", 0.50),
        ("P402", "SITE-04", "Plot H2", 160.0, "Near composting facility", 0.50),
    ]

    for pid, sid, num, sz, loc, rate in plots_spec:
        plot = Plot(pid, sid, num, sz, loc, PlotStatus.AVAILABLE, annual_base_rate_per_sqm=rate)
        store.plots.add(plot)
        site = store.sites.get(sid)
        if site:
            site.add_plot(plot)

    # 3. Plot Holders (Polymorphic: Standard vs Concessionary)
    m1 = StandardMember("MEM-001", "Alice", "Greenwood", "alice.greenwood@riverside.org", "07700 900501", "14 Willow Lane, Twickenham")
    m2 = ConcessionaryMember("MEM-002", "Arthur", "Pendleton", "arthur.pendleton@seniorgardens.org", "07700 900502", "8 Meadow Close, Richmond",
                             concession_type=ConcessionType.SENIOR, discount_percentage=30.0, proof_verified=True)
    m3 = StandardMember("MEM-003", "Fiona", "MacIntyre", "f.macintyre@kewgreens.co.uk", "07700 900503", "27 Church Street, Richmond")
    m4 = ConcessionaryMember("MEM-004", "Liam", "Chen", "liam.chen@student.stmarys.ac.uk", "07700 900504", "St Mary's Student Hall, Twickenham",
                             concession_type=ConcessionType.STUDENT, discount_percentage=25.0, proof_verified=True)
    m5 = ConcessionaryMember("MEM-005", "Beatrice", "Gomez", "beatrice.gomez@carecommunity.net", "07700 900505", "102 Hampton Road, Hampton",
                             concession_type=ConcessionType.DISABILITY, discount_percentage=35.0, proof_verified=True)
    m6 = StandardMember("MEM-006", "David", "Holloway", "david.holloway@consulting.co.uk", "07700 900506", "4 Queens Road, Twickenham")

    for m in (m1, m2, m3, m4, m5, m6):
        store.members.add(m)

    # 4. Allocations & Automated Invoices via AllocationService
    alloc_service = AllocationService(store)
    finance_service = FinanceService(store)

    alloc1, inv1 = alloc_service.allocate_plot("SITE-01", "P101", "MEM-001", "Initial allocation for 2026/2027 season")
    alloc2, inv2 = alloc_service.allocate_plot("SITE-01", "P102", "MEM-002", "Senior concessionary allocation")
    alloc3, inv3 = alloc_service.allocate_plot("SITE-02", "P201", "MEM-003", "Standard plot allocation")
    alloc4, inv4 = alloc_service.allocate_plot("SITE-03", "P301", "MEM-004", "Student allotment allocation")
    alloc5, inv5 = alloc_service.allocate_plot("SITE-04", "P401", "MEM-005", "Disability access plot allocation")

    # Mark one plot under maintenance
    p_maint = store.plots.get("P105")
    if p_maint:
        p_maint.status = PlotStatus.UNDER_MAINTENANCE

    # 5. Simulated Payments
    if inv1:
        # Full payment settled
        finance_service.record_payment(
            invoice_id=inv1.invoice_id,
            amount=inv1.total_due,
            payment_method=PaymentMethod.DEBIT_CARD,
            payment_type=PaymentType.ONE_OFF,
            notes="Full annual maintenance fee settled online"
        )

    if inv2:
        # Instalment payment (half paid)
        half_amt = round(inv2.total_due / 2.0, 2)
        finance_service.record_payment(
            invoice_id=inv2.invoice_id,
            amount=half_amt,
            payment_method=PaymentMethod.BANK_TRANSFER,
            payment_type=PaymentType.INSTALMENT,
            notes="First seasonal instalment paid"
        )

    if inv3:
        # Full payment settled
        finance_service.record_payment(
            invoice_id=inv3.invoice_id,
            amount=inv3.total_due,
            payment_method=PaymentMethod.BANK_TRANSFER,
            payment_type=PaymentType.ONE_OFF,
            notes="Annual charge direct bank credit"
        )

    # 6. Site Announcements
    ann1 = Announcement(
        announcement_id="ANN-001",
        title="Spring Soil Preparation & Compost Delivery",
        description="A communal delivery of organic compost will arrive at St Mary's Riverside on Saturday. All plot holders welcome.",
        category=AnnouncementCategory.COMMUNITY_EVENT,
        site_id="SITE-01",
        author="George Davies",
        published_date=datetime.now().strftime("%Y-%m-%d 09:00"),
    )
    ann2 = Announcement(
        announcement_id="ANN-002",
        title="Water System De-winterising & Pressure Testing",
        description="Mains water taps across all sites will undergo maintenance and pressure testing between 10am and 2pm on Monday.",
        category=AnnouncementCategory.MAINTENANCE,
        site_id=None,  # Network-wide
        author="Executive Committee",
        published_date=datetime.now().strftime("%Y-%m-%d 11:30"),
    )
    ann3 = Announcement(
        announcement_id="ANN-003",
        title="Security Reminder: Gate Locking Protocol",
        description="Please ensure the combination padlock on Richmond Green outer gate is scrambled after entering and leaving.",
        category=AnnouncementCategory.REGULATORY_UPDATE,
        site_id="SITE-02",
        author="Eleanor Vance",
        published_date=datetime.now().strftime("%Y-%m-%d 14:15"),
    )
    store.announcements.add(ann1)
    store.announcements.add(ann2)
    store.announcements.add(ann3)


def run_cli_overview(store: GreenRootsDataStore) -> None:
    """Prints a structured administrative summary to the terminal."""
    report_service = ReportService(store)
    kpis = report_service.get_network_overview()

    print("\n" + "=" * 68)
    print("      GREENROOTS COMMUNITY ALLOTMENT ASSOCIATION")
    print("            SYSTEM EXECUTIVE SUMMARY REPORT")
    print("=" * 68)
    print(f" Total Managed Sites        : {kpis['total_sites']}")
    print(f" Total Allotment Plots       : {kpis['total_plots']}")
    print(f" - Occupied Plots           : {kpis['occupied_plots']}")
    print(f" - Available Plots          : {kpis['available_plots']}")
    print(f" - Maintenance Plots        : {kpis['maintenance_plots']}")
    print(f" Network Occupancy Rate     : {kpis['occupancy_rate_percentage']}%")
    print(f" Registered Plot Holders    : {kpis['total_registered_members']}")
    print(f" Active Legal Allocations   : {kpis['active_allocations']}")
    print("-" * 68)
    print(f" Total Maintenance Invoiced : £{kpis['total_billed']:10.2f}")
    print(f" Total Revenue Collected    : £{kpis['total_collected']:10.2f}")
    print(f" Outstanding Arrears        : £{kpis['total_arrears']:10.2f}")
    print("=" * 68)

    print("\nSITE-BY-SITE BREAKDOWN:")
    print(f"{'Site ID':<8} {'Site Name':<30} {'Plots':<7} {'Occupied':<9} {'Billed':<10} {'Arrears':<10}")
    print("-" * 76)
    for row in report_service.get_site_summary_table():
        print(f"{row['site_id']:<8} {row['name'][:28]:<30} {row['total_plots']:<7} {row['occupied']:<9} £{row['billed']:<9.2f} £{row['arrears']:<9.2f}")
    print("=" * 76 + "\n")


def main():
    store = GreenRootsDataStore()
    seed_sample_data(store)

    if "--test" in sys.argv or "-t" in sys.argv:
        print("Discovering and running GreenRoots Automated Test Suite...")
        loader = unittest.TestLoader()
        suite = loader.discover("greenroots/tests", pattern="test_*.py")
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        sys.exit(0 if result.wasSuccessful() else 1)

    elif "--cli" in sys.argv or "-c" in sys.argv:
        run_cli_overview(store)

    else:
        # Default: Launch Tkinter GUI
        import tkinter as tk
        try:
            from greenroots.gui.app import GreenRootsApp
            app = GreenRootsApp(store)
            app.mainloop()
        except tk.TclError as te:
            print(f"[NOTE] GUI could not connect to a display ({te}).")
            print("Switching automatically to CLI Overview mode:")
            run_cli_overview(store)


if __name__ == "__main__":
    main()
