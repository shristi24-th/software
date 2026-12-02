"""GreenRoots Community Allotment Management System
Registry Service: create, update and remove operations for sites, plots and plot holders.

Keeps the two plot collections (the global PlotRepository and each site's own
plot dictionary) in step, and blocks removals that would break existing
allocations or leave money owed.
"""

from typing import Optional, Set

from greenroots.core.models import AllotmentSite, Plot, PlotHolder, ConcessionaryMember
from greenroots.core.enums import PlotStatus, FacilityType
from greenroots.core.exceptions import (
    DuplicateEntityException,
    InvalidAllocationException,
    ValidationError,
)
from greenroots.repository.in_memory_repo import GreenRootsDataStore


class RegistryService:
    """Manages the lifecycle of sites, plots and plot holder records."""

    def __init__(self, data_store: GreenRootsDataStore):
        self._store = data_store

    # ------------------------------------------------------------------ sites
    def add_site(self, site: AllotmentSite) -> AllotmentSite:
        return self._store.sites.add(site)

    def update_site(
        self,
        site_id: str,
        name: Optional[str] = None,
        address: Optional[str] = None,
        postcode: Optional[str] = None,
        site_manager: Optional[str] = None,
        manager_phone: Optional[str] = None,
        manager_email: Optional[str] = None,
        facilities: Optional[Set[FacilityType]] = None,
    ) -> AllotmentSite:
        site = self._store.sites.get_or_fail(site_id)
        if name is not None:
            site.name = name
        if address is not None:
            site.address = address
        if postcode is not None:
            site.postcode = postcode
        if site_manager is not None:
            site.site_manager = site_manager
        if manager_phone is not None:
            site.manager_phone = manager_phone
        if manager_email is not None:
            site.manager_email = manager_email
        if facilities is not None:
            for f in site.facilities:
                site.remove_facility(f)
            for f in facilities:
                site.add_facility(f)
        return site

    def remove_site(self, site_id: str) -> AllotmentSite:
        site = self._store.sites.get_or_fail(site_id)
        occupied = [p.plot_id for p in self._store.plots.get_plots_for_site(site_id)
                    if p.status == PlotStatus.OCCUPIED]
        if occupied:
            raise InvalidAllocationException(
                f"Site '{site_id}' still has occupied plots ({', '.join(occupied)}). "
                "Release them before removing the site."
            )
        for plot in self._store.plots.get_plots_for_site(site_id):
            self._store.plots.delete(plot.plot_id)
        return self._store.sites.delete(site_id)

    # ------------------------------------------------------------------ plots
    def add_plot(self, plot: Plot) -> Plot:
        site = self._store.sites.get_or_fail(plot.site_id)
        if self._store.plots.exists(plot.plot_id):
            raise DuplicateEntityException("Allotment Plot", plot.plot_id)
        if plot.status == PlotStatus.OCCUPIED or plot.current_holder_id:
            raise ValidationError("status", "New plots must be added unoccupied; use Allocations to assign them.")
        site.add_plot(plot)
        self._store.plots.add(plot)
        return plot

    def update_plot(
        self,
        plot_id: str,
        plot_number: Optional[str] = None,
        size_sqm: Optional[float] = None,
        location_description: Optional[str] = None,
        annual_base_rate_per_sqm: Optional[float] = None,
        status: Optional[PlotStatus] = None,
    ) -> Plot:
        plot = self._store.plots.get_or_fail(plot_id)
        if plot_number is not None:
            plot.plot_number = plot_number
        if size_sqm is not None:
            plot.size_sqm = size_sqm
        if location_description is not None:
            plot.location_description = location_description
        if annual_base_rate_per_sqm is not None:
            plot.annual_base_rate_per_sqm = annual_base_rate_per_sqm
        if status is not None and status != plot.status:
            # Occupancy is controlled only by the allocation workflow.
            if status == PlotStatus.OCCUPIED or plot.status == PlotStatus.OCCUPIED:
                raise ValidationError(
                    "status", "Occupied status is set by allocating or releasing the plot, not by editing it."
                )
            plot.status = status
        return plot

    def remove_plot(self, plot_id: str) -> Plot:
        plot = self._store.plots.get_or_fail(plot_id)
        if plot.status == PlotStatus.OCCUPIED or self._store.allocations.get_active_allocation_for_plot(plot_id):
            raise InvalidAllocationException(
                f"Plot '{plot_id}' is currently allocated. Release it before removing."
            )
        site = self._store.sites.get(plot.site_id)
        if site:
            site.remove_plot(plot_id)
        return self._store.plots.delete(plot_id)

    # ------------------------------------------------------------------ members
    def next_member_id(self) -> str:
        """Generates the next free ID (MEM-001, MEM-002, ...) without reusing deleted IDs' slots."""
        numbers = []
        for m in self._store.members.get_all():
            tail = m.holder_id.rsplit("-", 1)[-1]
            if tail.isdigit():
                numbers.append(int(tail))
        candidate = max(numbers, default=0) + 1
        while self._store.members.exists(f"MEM-{candidate:03d}"):
            candidate += 1
        return f"MEM-{candidate:03d}"

    def add_member(self, member: PlotHolder) -> PlotHolder:
        if self._store.members.find_by_email(member.email):
            raise ValidationError("email", f"A member with email '{member.email}' is already registered.")
        return self._store.members.add(member)

    def update_member(
        self,
        holder_id: str,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
        email: Optional[str] = None,
        phone: Optional[str] = None,
        address: Optional[str] = None,
        discount_percentage: Optional[float] = None,
    ) -> PlotHolder:
        member = self._store.members.get_or_fail(holder_id)
        if email is not None:
            other = self._store.members.find_by_email(email)
            if other and other.holder_id != holder_id:
                raise ValidationError("email", f"Email '{email}' is already used by {other.holder_id}.")
            member.email = email
        if first_name is not None:
            member.first_name = first_name
        if last_name is not None:
            member.last_name = last_name
        if phone is not None:
            member.phone = phone
        if address is not None:
            member.address = address
        if discount_percentage is not None:
            if not isinstance(member, ConcessionaryMember):
                raise ValidationError("discount_percentage", "Only concessionary members have a discount.")
            # Applies to future charges; existing invoices are not re-priced.
            member.discount_percentage = discount_percentage
        return member

    def remove_member(self, holder_id: str) -> PlotHolder:
        self._store.members.get_or_fail(holder_id)
        if self._store.allocations.get_active_allocations_for_holder(holder_id):
            raise InvalidAllocationException(
                f"Member '{holder_id}' still holds plots. Release their allocations first."
            )
        owed = sum(i.outstanding_balance for i in self._store.invoices.get_invoices_for_holder(holder_id))
        if owed > 0:
            raise InvalidAllocationException(
                f"Member '{holder_id}' has an outstanding balance of £{owed:.2f} and cannot be removed."
            )
        return self._store.members.delete(holder_id)
