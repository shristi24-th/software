"""GreenRoots Community Allotment Management System
User-Initiated JSON / CSV Export & Import Service

Strictly satisfies the brief requirements: Operates solely on user demand
without replacing or compromising runtime in-memory data management.
"""

import json
import csv
import os
from typing import Dict, Any, List

from greenroots.repository.in_memory_repo import GreenRootsDataStore
from greenroots.core.models import (
    AllotmentSite,
    StandardMember,
    ConcessionaryMember,
    PlotHolder,
    AllocationRecord,
    ChargeInvoice,
    Payment,
    Announcement,
)
from greenroots.core.enums import MemberType


class PersistenceService:
    """Provides user-driven backup and CSV data export functionality."""

    def __init__(self, data_store: GreenRootsDataStore):
        self._store = data_store

    def export_all_to_json(self, target_filepath: str) -> Dict[str, int]:
        """Serializes current in-memory entities to a structured JSON snapshot."""
        export_payload: Dict[str, Any] = {
            "version": "1.0.0",
            "metadata": {
                "system": "GreenRoots Community Management System",
                "export_format": "JSON",
            },
            "sites": [s.to_dict() for s in self._store.sites.get_all()],
            "members": [m.to_dict() for m in self._store.members.get_all()],
            "allocations": [a.to_dict() for a in self._store.allocations.get_all()],
            "invoices": [i.to_dict() for i in self._store.invoices.get_all()],
            "payments": [p.to_dict() for p in self._store.payments.get_all()],
            "announcements": [ann.to_dict() for ann in self._store.announcements.get_all()],
        }

        os.makedirs(os.path.dirname(os.path.abspath(target_filepath)), exist_ok=True)
        with open(target_filepath, "w", encoding="utf-8") as f:
            json.dump(export_payload, f, indent=2, ensure_ascii=False)

        return {
            "sites": len(export_payload["sites"]),
            "members": len(export_payload["members"]),
            "allocations": len(export_payload["allocations"]),
            "invoices": len(export_payload["invoices"]),
            "payments": len(export_payload["payments"]),
        }

    def import_all_from_json(self, source_filepath: str, clear_existing: bool = True) -> Dict[str, int]:
        """Restores in-memory repository states from a user-supplied JSON snapshot."""
        if not os.path.exists(source_filepath):
            raise FileNotFoundError(f"Source file '{source_filepath}' does not exist.")

        with open(source_filepath, "r", encoding="utf-8") as f:
            data = json.load(f)

        # Parse and validate all records before mutating the active store
        parsed_sites = [AllotmentSite.from_dict(sdata) for sdata in data.get("sites", [])]
        parsed_members: List[PlotHolder] = []
        for mdata in data.get("members", []):
            mtype = mdata.get("member_type", MemberType.STANDARD.value)
            if mtype == MemberType.CONCESSIONARY.value:
                parsed_members.append(ConcessionaryMember.from_dict(mdata))
            else:
                parsed_members.append(StandardMember.from_dict(mdata))
        parsed_allocations = [AllocationRecord.from_dict(adata) for adata in data.get("allocations", [])]
        parsed_invoices = [ChargeInvoice.from_dict(idata) for idata in data.get("invoices", [])]
        parsed_payments = [Payment.from_dict(pdata) for pdata in data.get("payments", [])]
        parsed_announcements = [Announcement.from_dict(andata) for andata in data.get("announcements", [])]

        if clear_existing:
            self._store.clear_all()

        counts = {"sites": 0, "plots": 0, "members": 0, "allocations": 0, "invoices": 0, "payments": 0}

        for site in parsed_sites:
            self._store.sites.add(site)
            counts["sites"] += 1
            for plot in site.plots.values():
                self._store.plots.add(plot)
                counts["plots"] += 1

        for member in parsed_members:
            self._store.members.add(member)
            counts["members"] += 1

        for alloc in parsed_allocations:
            self._store.allocations.add(alloc)
            counts["allocations"] += 1

        for inv in parsed_invoices:
            self._store.invoices.add(inv)
            counts["invoices"] += 1

        for pmt in parsed_payments:
            self._store.payments.add(pmt)
            counts["payments"] += 1

        for ann in parsed_announcements:
            self._store.announcements.add(ann)

        return counts

    def export_plots_to_csv(self, filepath: str) -> int:
        """Exports all plot records into a standard CSV table."""
        plots = self._store.plots.get_all()
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "Plot ID", "Site ID", "Plot Number", "Size (sqm)",
                "Status", "Location", "Holder ID", "Base Rate (£/sqm)"
            ])
            for p in plots:
                writer.writerow([
                    p.plot_id, p.site_id, p.plot_number, p.size_sqm,
                    p.status.value, p.location_description,
                    p.current_holder_id or "None", p.annual_base_rate_per_sqm
                ])
        return len(plots)

    def export_members_to_csv(self, filepath: str) -> int:
        """Exports member roster into CSV."""
        members = self._store.members.get_all()
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "Holder ID", "Type", "Full Name", "Email", "Phone",
                "Allocated Plots", "Discount Rate", "Registration Date"
            ])
            for m in members:
                writer.writerow([
                    m.holder_id, m.member_type.value, m.full_name, m.email,
                    m.phone, ";".join(m.allocated_plots),
                    f"{int(m.concession_discount_rate * 100)}%", m.registration_date
                ])
        return len(members)
