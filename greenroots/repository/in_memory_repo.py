"""GreenRoots Community Allotment Management System
In-Memory Repository Pattern Implementation

Strictly manages all domain entities in Python collections (dicts, lists, sets)
without reliance on continuous file or database storage.
"""

from typing import TypeVar, Generic, Dict, List, Optional, Callable
from greenroots.core.models import (
    AllotmentSite,
    Plot,
    PlotHolder,
    AllocationRecord,
    ChargeInvoice,
    Payment,
    Receipt,
    Announcement,
)
from greenroots.core.exceptions import EntityNotFoundException, DuplicateEntityException


T = TypeVar("T")


class InMemoryRepository(Generic[T]):
    """Generic in-memory repository base using dictionary key-value store."""

    def __init__(self, key_getter: Callable[[T], str], entity_name: str):
        self._storage: Dict[str, T] = {}
        self._key_getter: Callable[[T], str] = key_getter
        self._entity_name: str = entity_name

    def add(self, entity: T) -> T:
        key = self._key_getter(entity)
        if key in self._storage:
            raise DuplicateEntityException(self._entity_name, key)
        self._storage[key] = entity
        return entity

    def get(self, key: str) -> Optional[T]:
        return self._storage.get(key)

    def get_or_fail(self, key: str) -> T:
        entity = self.get(key)
        if entity is None:
            raise EntityNotFoundException(self._entity_name, key)
        return entity

    def get_all(self) -> List[T]:
        return list(self._storage.values())

    def update(self, entity: T) -> T:
        key = self._key_getter(entity)
        if key not in self._storage:
            raise EntityNotFoundException(self._entity_name, key)
        self._storage[key] = entity
        return entity

    def delete(self, key: str) -> T:
        if key not in self._storage:
            raise EntityNotFoundException(self._entity_name, key)
        return self._storage.pop(key)

    def exists(self, key: str) -> bool:
        return key in self._storage

    def filter(self, predicate: Callable[[T], bool]) -> List[T]:
        return [item for item in self._storage.values() if predicate(item)]

    def count(self) -> int:
        return len(self._storage)

    def clear(self) -> None:
        self._storage.clear()


class SiteRepository(InMemoryRepository[AllotmentSite]):
    def __init__(self):
        super().__init__(key_getter=lambda s: s.site_id, entity_name="Allotment Site")

    def find_by_postcode(self, postcode: str) -> List[AllotmentSite]:
        query = postcode.strip().upper()
        return self.filter(lambda s: query in s.postcode)


class PlotRepository(InMemoryRepository[Plot]):
    def __init__(self):
        super().__init__(key_getter=lambda p: p.plot_id, entity_name="Allotment Plot")

    def get_plots_for_site(self, site_id: str) -> List[Plot]:
        return self.filter(lambda p: p.site_id == site_id)

    def get_available_plots_for_site(self, site_id: str) -> List[Plot]:
        return self.filter(lambda p: p.site_id == site_id and p.is_available())


class MemberRepository(InMemoryRepository[PlotHolder]):
    def __init__(self):
        super().__init__(key_getter=lambda m: m.holder_id, entity_name="Plot Holder")

    def find_by_name(self, name_query: str) -> List[PlotHolder]:
        q = name_query.strip().lower()
        return self.filter(lambda m: q in m.full_name.lower())

    def find_by_email(self, email: str) -> Optional[PlotHolder]:
        matches = self.filter(lambda m: m.email.lower() == email.strip().lower())
        return matches[0] if matches else None


class AllocationRepository(InMemoryRepository[AllocationRecord]):
    def __init__(self):
        super().__init__(key_getter=lambda a: a.allocation_id, entity_name="Plot Allocation")

    def get_active_allocations_for_holder(self, holder_id: str) -> List[AllocationRecord]:
        return self.filter(lambda a: a.holder_id == holder_id and a.is_active)

    def get_active_allocation_for_plot(self, plot_id: str) -> Optional[AllocationRecord]:
        matches = self.filter(lambda a: a.plot_id == plot_id and a.is_active)
        return matches[0] if matches else None

    def get_allocations_for_site(self, site_id: str) -> List[AllocationRecord]:
        return self.filter(lambda a: a.site_id == site_id)


class InvoiceRepository(InMemoryRepository[ChargeInvoice]):
    def __init__(self):
        super().__init__(key_getter=lambda i: i.invoice_id, entity_name="Maintenance Invoice")

    def get_invoices_for_holder(self, holder_id: str) -> List[ChargeInvoice]:
        return self.filter(lambda i: i.holder_id == holder_id)

    def get_invoices_for_plot(self, plot_id: str) -> List[ChargeInvoice]:
        return self.filter(lambda i: i.plot_id == plot_id)

    def get_unpaid_invoices(self) -> List[ChargeInvoice]:
        return self.filter(lambda i: i.outstanding_balance > 0.0)


class PaymentRepository(InMemoryRepository[Payment]):
    def __init__(self):
        super().__init__(key_getter=lambda p: p.payment_id, entity_name="Payment Transaction")

    def get_payments_for_invoice(self, invoice_id: str) -> List[Payment]:
        return self.filter(lambda p: p.invoice_id == invoice_id)

    def get_payments_for_holder(self, holder_id: str) -> List[Payment]:
        return self.filter(lambda p: p.holder_id == holder_id)


class AnnouncementRepository(InMemoryRepository[Announcement]):
    def __init__(self):
        super().__init__(key_getter=lambda a: a.announcement_id, entity_name="Announcement")

    def get_active_for_site(self, site_id: Optional[str]) -> List[Announcement]:
        """Returns announcements matching the site OR system-wide notices."""
        return self.filter(lambda a: a.site_id is None or a.site_id == site_id)


class ReceiptRepository(InMemoryRepository[Receipt]):
    def __init__(self):
        super().__init__(key_getter=lambda r: r.receipt_id, entity_name="Payment Receipt")

    def get_receipts_for_invoice(self, invoice_id: str) -> List[Receipt]:
        return self.filter(lambda r: r.invoice_id == invoice_id)


class GreenRootsDataStore:
    """Composite container bundling all in-memory repositories.

    Provides a unified facade for in-memory operations across the application.
    """

    def __init__(self):
        self.sites = SiteRepository()
        self.plots = PlotRepository()
        self.members = MemberRepository()
        self.allocations = AllocationRepository()
        self.invoices = InvoiceRepository()
        self.payments = PaymentRepository()
        self.announcements = AnnouncementRepository()
        self.receipts = ReceiptRepository()

    def clear_all(self) -> None:
        """Purges all runtime in-memory stores."""
        self.sites.clear()
        self.plots.clear()
        self.members.clear()
        self.allocations.clear()
        self.invoices.clear()
        self.payments.clear()
        self.announcements.clear()
        self.receipts.clear()
