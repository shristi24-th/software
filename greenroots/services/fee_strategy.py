"""GreenRoots Community Allotment Management System
Strategy Pattern: Maintenance Fee Calculation Engine
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, NamedTuple, Tuple
from greenroots.core.models import Plot, AllotmentSite, PlotHolder


class FeeBreakdown(NamedTuple):
    """Immutable data carrier containing detailed breakdown of calculated fees."""
    base_charge: float
    facility_charge: float
    concession_discount: float
    subtotal: float
    total_due: float
    applied_strategy: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "base_charge": self.base_charge,
            "facility_charge": self.facility_charge,
            "concession_discount": self.concession_discount,
            "subtotal": self.subtotal,
            "total_due": self.total_due,
            "applied_strategy": self.applied_strategy,
        }


class FeeCalculationStrategy(ABC):
    """Abstract Strategy interface for calculating annual allotment maintenance fees."""

    FACILITY_UNIT_SURCHARGE: float = 12.50  # Annual charge per communal facility present

    def _compute_subtotal(self, plot: Plot, site: AllotmentSite) -> Tuple[float, float, float]:
        """Calculates shared base, facility, and subtotal amounts before discounts."""
        base_charge = round(plot.size_sqm * plot.annual_base_rate_per_sqm, 2)
        facility_charge = round(len(site.facilities) * self.FACILITY_UNIT_SURCHARGE, 2)
        subtotal = round(base_charge + facility_charge, 2)
        return base_charge, facility_charge, subtotal

    @abstractmethod
    def calculate_fee(self, plot: Plot, site: AllotmentSite, member: PlotHolder) -> FeeBreakdown:
        """Computes the itemised financial charge for a plot allotment."""
        pass


class StandardFeeStrategy(FeeCalculationStrategy):
    """Standard commercial pricing strategy based strictly on plot dimensions and site infrastructure."""

    def calculate_fee(self, plot: Plot, site: AllotmentSite, member: PlotHolder) -> FeeBreakdown:
        base_charge, facility_charge, subtotal = self._compute_subtotal(plot, site)
        concession_discount = 0.00
        total_due = subtotal

        return FeeBreakdown(
            base_charge=base_charge,
            facility_charge=facility_charge,
            concession_discount=concession_discount,
            subtotal=subtotal,
            total_due=total_due,
            applied_strategy="Standard Community Rate",
        )


class ConcessionFeeStrategy(FeeCalculationStrategy):
    """Concessionary pricing strategy applying statutory discounts to eligible members."""

    def calculate_fee(self, plot: Plot, site: AllotmentSite, member: PlotHolder) -> FeeBreakdown:
        base_charge, facility_charge, subtotal = self._compute_subtotal(plot, site)

        discount_rate = getattr(member, "concession_discount_rate", 0.0)
        concession_discount = round(subtotal * discount_rate, 2)
        total_due = round(max(0.0, subtotal - concession_discount), 2)

        return FeeBreakdown(
            base_charge=base_charge,
            facility_charge=facility_charge,
            concession_discount=concession_discount,
            subtotal=subtotal,
            total_due=total_due,
            applied_strategy=f"Concessionary Subsidised Rate ({int(discount_rate * 100)}% Discount)",
        )


class FeeCalculationContext:
    """Strategy Context: Resolves and executes the appropriate pricing strategy dynamically."""

    def __init__(self):
        self._standard_strategy = StandardFeeStrategy()
        self._concession_strategy = ConcessionFeeStrategy()

    def determine_strategy(self, member: PlotHolder) -> FeeCalculationStrategy:
        """Selects strategy based on member type polymorphism."""
        if getattr(member, "concession_discount_rate", 0.0) > 0.0:
            return self._concession_strategy
        return self._standard_strategy

    def calculate_invoice_breakdown(
        self, plot: Plot, site: AllotmentSite, member: PlotHolder
    ) -> FeeBreakdown:
        strategy = self.determine_strategy(member)
        return strategy.calculate_fee(plot=plot, site=site, member=member)
