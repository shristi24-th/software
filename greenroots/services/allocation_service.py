"""GreenRoots Community Allotment Management System
Plot Allocation & Invariant Enforcement Service
"""

from typing import List, Optional, Tuple
from datetime import datetime

from greenroots.core.models import (
    AllocationRecord,
    ChargeInvoice,
    Plot,
    AllotmentSite,
    PlotHolder,
)
from greenroots.core.exceptions import (
    PlotNotAvailableException,
    MemberAllocationLimitExceededException,
    InvalidAllocationException,
)
from greenroots.repository.in_memory_repo import GreenRootsDataStore
from greenroots.services.fee_strategy import FeeCalculationContext


class AllocationService:
    """Manages the full lifecycle of plot allocations and enforces core business invariants."""

    MAX_PLOTS_PER_HOLDER: int = 2  # Association constitutional limit per household

    def __init__(self, data_store: GreenRootsDataStore):
        self._store = data_store
        self._fee_context = FeeCalculationContext()

    def allocate_plot(
        self,
        site_id: str,
        plot_id: str,
        holder_id: str,
        notes: str = "",
        auto_generate_invoice: bool = True,
    ) -> Tuple[AllocationRecord, Optional[ChargeInvoice]]:
        """Allocates an available plot to a registered member.

        Enforces business invariants:
        1. Site and Plot must exist.
        2. Plot must currently be AVAILABLE.
        3. Member must exist.
        4. Member must not exceed MAX_PLOTS_PER_HOLDER.
        """
        site: AllotmentSite = self._store.sites.get_or_fail(site_id)
        plot: Plot = self._store.plots.get_or_fail(plot_id)
        member: PlotHolder = self._store.members.get_or_fail(holder_id)

        # Invariant 1: Plot must belong to site
        if plot.site_id != site_id:
            raise InvalidAllocationException(
                f"Plot '{plot_id}' does not belong to allotment site '{site_id}'."
            )

        # Invariant 2: Plot must be Available (prevent double allocation)
        if not plot.is_available():
            raise PlotNotAvailableException(plot_id, plot.status.value)

        # Invariant 3: Allocation limit enforcement
        active_allocations = self._store.allocations.get_active_allocations_for_holder(holder_id)
        if len(active_allocations) >= self.MAX_PLOTS_PER_HOLDER:
            raise MemberAllocationLimitExceededException(holder_id, self.MAX_PLOTS_PER_HOLDER)

        # State transition: Mark plot occupied
        plot.mark_allocated(holder_id)
        member.link_plot(plot_id)

        # Create allocation contract record
        allocation = AllocationRecord(
            allocation_id="",
            site_id=site_id,
            plot_id=plot_id,
            holder_id=holder_id,
            start_date=datetime.now().strftime("%Y-%m-%d"),
            notes=notes or f"Allocated plot {plot.plot_number} to {member.full_name}",
        )
        self._store.allocations.add(allocation)

        invoice: Optional[ChargeInvoice] = None
        if auto_generate_invoice:
            breakdown = self._fee_context.calculate_invoice_breakdown(plot, site, member)
            invoice = ChargeInvoice(
                invoice_id="",
                allocation_id=allocation.allocation_id,
                site_id=site_id,
                plot_id=plot_id,
                holder_id=holder_id,
                base_charge=breakdown.base_charge,
                facility_charge=breakdown.facility_charge,
                concession_discount=breakdown.concession_discount,
                issue_date=datetime.now().strftime("%Y-%m-%d"),
            )
            self._store.invoices.add(invoice)

        return allocation, invoice

    def release_plot(self, allocation_id: str, reason: str = "Voluntary relinquishment") -> AllocationRecord:
        """Terminates an allocation and returns the plot to AVAILABLE status."""
        allocation: AllocationRecord = self._store.allocations.get_or_fail(allocation_id)
        if not allocation.is_active:
            raise InvalidAllocationException(f"Allocation '{allocation_id}' is already terminated.")

        plot: Optional[Plot] = self._store.plots.get(allocation.plot_id)
        member: Optional[PlotHolder] = self._store.members.get(allocation.holder_id)

        # Update allocation contract
        allocation.terminate_allocation()
        if reason:
            allocation.notes += f" | Termination: {reason}"

        # Update plot state
        if plot:
            plot.mark_vacated()

        # Update member state
        if member:
            member.unlink_plot(allocation.plot_id)

        return allocation

    def transfer_allocation(
        self, allocation_id: str, new_holder_id: str, reason: str = "Plot transferred"
    ) -> Tuple[AllocationRecord, Optional[ChargeInvoice]]:
        """Modifies an allocation by moving the plot to a different member.

        All checks run before anything changes, so a failed transfer leaves the
        original allocation untouched. The previous holder's invoice stays with
        them; the new holder receives a fresh invoice for the plot.
        """
        allocation: AllocationRecord = self._store.allocations.get_or_fail(allocation_id)
        if not allocation.is_active:
            raise InvalidAllocationException(f"Allocation '{allocation_id}' is not active.")
        self._store.members.get_or_fail(new_holder_id)
        if new_holder_id == allocation.holder_id:
            raise InvalidAllocationException("The plot is already allocated to this member.")
        active = self._store.allocations.get_active_allocations_for_holder(new_holder_id)
        if len(active) >= self.MAX_PLOTS_PER_HOLDER:
            raise MemberAllocationLimitExceededException(new_holder_id, self.MAX_PLOTS_PER_HOLDER)

        self.release_plot(allocation_id, reason=f"{reason} to {new_holder_id}")
        return self.allocate_plot(
            allocation.site_id,
            allocation.plot_id,
            new_holder_id,
            notes=f"Transferred from {allocation.holder_id} (previous allocation {allocation_id})",
        )

    def get_all_active_allocations(self) -> List[AllocationRecord]:
        return self._store.allocations.filter(lambda a: a.is_active)
