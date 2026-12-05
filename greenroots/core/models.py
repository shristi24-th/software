"""GreenRoots Community Allotment Management System
Domain Model Layer (Clean OOP Entities and Value Objects)
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Set, Dict, Optional, Any
import random

from greenroots.core.enums import (
    PlotStatus,
    MemberType,
    ConcessionType,
    PaymentMethod,
    PaymentType,
    InvoiceStatus,
    FacilityType,
    AnnouncementCategory,
)
from greenroots.core.exceptions import ValidationError


def _short_id(length: int = 6) -> str:
    """Random upper-case hex identifier (uses the whitelisted 'random' module)."""
    return "".join(random.choices("0123456789ABCDEF", k=length))


class PlotHolder(ABC):
    """Abstract Base Class representing an individual plot holder.

    Demonstrates Abstraction and provides polymorphic foundation for member types.
    """

    def __init__(
        self,
        holder_id: str,
        first_name: str,
        last_name: str,
        email: str,
        phone: str,
        address: str,
        registration_date: Optional[str] = None,
    ):
        self._validate_non_empty("holder_id", holder_id)
        self._validate_non_empty("first_name", first_name)
        self._validate_non_empty("last_name", last_name)
        self._validate_email(email)

        self._holder_id: str = holder_id
        self._first_name: str = first_name.strip()
        self._last_name: str = last_name.strip()
        self._email: str = email.strip()
        self._phone: str = phone.strip()
        self._address: str = address.strip()
        self._registration_date: str = registration_date or datetime.now().strftime("%Y-%m-%d")
        self._allocated_plots: List[str] = []

    # Encapsulation via property accessors
    @property
    def holder_id(self) -> str:
        return self._holder_id

    @property
    def first_name(self) -> str:
        return self._first_name

    @first_name.setter
    def first_name(self, value: str) -> None:
        self._validate_non_empty("first_name", value)
        self._first_name = value.strip()

    @property
    def last_name(self) -> str:
        return self._last_name

    @last_name.setter
    def last_name(self, value: str) -> None:
        self._validate_non_empty("last_name", value)
        self._last_name = value.strip()

    @property
    def full_name(self) -> str:
        return f"{self._first_name} {self._last_name}"

    @property
    def email(self) -> str:
        return self._email

    @email.setter
    def email(self, value: str) -> None:
        self._validate_email(value)
        self._email = value.strip()

    @property
    def phone(self) -> str:
        return self._phone

    @phone.setter
    def phone(self, value: str) -> None:
        self._phone = value.strip()

    @property
    def address(self) -> str:
        return self._address

    @address.setter
    def address(self, value: str) -> None:
        self._address = value.strip()

    @property
    def registration_date(self) -> str:
        return self._registration_date

    @property
    def allocated_plots(self) -> List[str]:
        """Returns a defensive copy of currently allocated plot IDs."""
        return list(self._allocated_plots)

    def link_plot(self, plot_id: str) -> None:
        """Associate an allocated plot identifier with the member."""
        if plot_id not in self._allocated_plots:
            self._allocated_plots.append(plot_id)

    def unlink_plot(self, plot_id: str) -> None:
        """Remove an allocated plot identifier from the member."""
        if plot_id in self._allocated_plots:
            self._allocated_plots.remove(plot_id)

    @property
    @abstractmethod
    def member_type(self) -> MemberType:
        """Polymorphic discriminator for membership category."""
        pass

    @property
    @abstractmethod
    def concession_discount_rate(self) -> float:
        """Polymorphic discount applied to annual maintenance charges (0.0 to 1.0)."""
        pass

    @abstractmethod
    def to_dict(self) -> Dict[str, Any]:
        """Serialize entity state for storage or persistence."""
        pass

    # Validation helper routines
    @staticmethod
    def _validate_non_empty(field: str, val: str) -> None:
        if not val or not val.strip():
            raise ValidationError(field, f"{field} cannot be empty.")

    @staticmethod
    def _validate_email(val: str) -> None:
        if not val or "@" not in val or "." not in val.split("@")[-1]:
            raise ValidationError("email", f"Invalid email format: '{val}'.")

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}(id='{self.holder_id}', name='{self.full_name}')>"


class StandardMember(PlotHolder):
    """Represents a standard community member without concession subsidies."""

    @property
    def member_type(self) -> MemberType:
        return MemberType.STANDARD

    @property
    def concession_discount_rate(self) -> float:
        return 0.00  # 0% discount

    def to_dict(self) -> Dict[str, Any]:
        return {
            "holder_id": self._holder_id,
            "member_type": self.member_type.value,
            "first_name": self._first_name,
            "last_name": self._last_name,
            "email": self._email,
            "phone": self._phone,
            "address": self._address,
            "registration_date": self._registration_date,
            "allocated_plots": self.allocated_plots,
            "concession_type": ConcessionType.NONE.value,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StandardMember":
        member = cls(
            holder_id=data["holder_id"],
            first_name=data["first_name"],
            last_name=data["last_name"],
            email=data["email"],
            phone=data.get("phone", ""),
            address=data.get("address", ""),
            registration_date=data.get("registration_date"),
        )
        for pid in data.get("allocated_plots", []):
            member.link_plot(pid)
        return member


class ConcessionaryMember(PlotHolder):
    """Represents a member eligible for statutory fee concessions.

    Demonstrates inheritance, polymorphism and specialized domain constraints.
    """

    def __init__(
        self,
        holder_id: str,
        first_name: str,
        last_name: str,
        email: str,
        phone: str,
        address: str,
        concession_type: ConcessionType = ConcessionType.SENIOR,
        discount_percentage: float = 25.0,
        proof_verified: bool = True,
        registration_date: Optional[str] = None,
    ):
        super().__init__(
            holder_id=holder_id,
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone=phone,
            address=address,
            registration_date=registration_date,
        )
        if not (0.0 <= discount_percentage <= 100.0):
            raise ValidationError("discount_percentage", "Discount must be between 0% and 100%.")

        self._concession_type: ConcessionType = (
            concession_type
            if isinstance(concession_type, ConcessionType)
            else ConcessionType(concession_type)
        )
        self._discount_percentage: float = discount_percentage
        self._proof_verified: bool = proof_verified

    @property
    def member_type(self) -> MemberType:
        return MemberType.CONCESSIONARY

    @property
    def concession_type(self) -> ConcessionType:
        return self._concession_type

    @concession_type.setter
    def concession_type(self, value: ConcessionType) -> None:
        self._concession_type = value

    @property
    def discount_percentage(self) -> float:
        return self._discount_percentage

    @discount_percentage.setter
    def discount_percentage(self, value: float) -> None:
        if not (0.0 <= value <= 100.0):
            raise ValidationError("discount_percentage", "Discount must be between 0% and 100%.")
        self._discount_percentage = float(value)

    @property
    def concession_discount_rate(self) -> float:
        return self._discount_percentage / 100.0 if self._proof_verified else 0.0

    @property
    def proof_verified(self) -> bool:
        return self._proof_verified

    @proof_verified.setter
    def proof_verified(self, status: bool) -> None:
        self._proof_verified = status

    def to_dict(self) -> Dict[str, Any]:
        return {
            "holder_id": self._holder_id,
            "member_type": self.member_type.value,
            "first_name": self._first_name,
            "last_name": self._last_name,
            "email": self._email,
            "phone": self._phone,
            "address": self._address,
            "registration_date": self._registration_date,
            "allocated_plots": self.allocated_plots,
            "concession_type": self._concession_type.value,
            "discount_percentage": self._discount_percentage,
            "proof_verified": self._proof_verified,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ConcessionaryMember":
        member = cls(
            holder_id=data["holder_id"],
            first_name=data["first_name"],
            last_name=data["last_name"],
            email=data["email"],
            phone=data.get("phone", ""),
            address=data.get("address", ""),
            concession_type=ConcessionType(data.get("concession_type", ConcessionType.SENIOR.value)),
            discount_percentage=float(data.get("discount_percentage", 25.0)),
            proof_verified=bool(data.get("proof_verified", True)),
            registration_date=data.get("registration_date"),
        )
        for pid in data.get("allocated_plots", []):
            member.link_plot(pid)
        return member


class Plot:
    """Represents an individual physical allotment plot.

    Exhibits Encapsulation and maintains invariant status tracking.
    """

    def __init__(
        self,
        plot_id: str,
        site_id: str,
        plot_number: str,
        size_sqm: float,
        location_description: str,
        status: PlotStatus = PlotStatus.AVAILABLE,
        current_holder_id: Optional[str] = None,
        annual_base_rate_per_sqm: float = 0.50,
    ):
        if not plot_id or not plot_id.strip():
            raise ValidationError("plot_id", "Plot ID cannot be blank.")
        if not plot_number or not plot_number.strip():
            raise ValidationError("plot_number", "Plot number cannot be blank.")
        if size_sqm <= 0:
            raise ValidationError("size_sqm", "Plot size must be greater than zero square metres.")
        if float(annual_base_rate_per_sqm) < 0:
            raise ValidationError("annual_base_rate_per_sqm", "Rate cannot be negative.")

        self._plot_id: str = plot_id.strip()
        self._site_id: str = site_id.strip()
        self._plot_number: str = plot_number.strip()
        self._size_sqm: float = float(size_sqm)
        self._location_description: str = location_description.strip()
        self._status: PlotStatus = status if isinstance(status, PlotStatus) else PlotStatus(status)
        self._current_holder_id: Optional[str] = current_holder_id
        self._annual_base_rate_per_sqm: float = float(annual_base_rate_per_sqm)

    @property
    def plot_id(self) -> str:
        return self._plot_id

    @property
    def site_id(self) -> str:
        return self._site_id

    @property
    def plot_number(self) -> str:
        return self._plot_number

    @plot_number.setter
    def plot_number(self, value: str) -> None:
        if not value or not value.strip():
            raise ValidationError("plot_number", "Plot number cannot be blank.")
        self._plot_number = value.strip()

    @property
    def size_sqm(self) -> float:
        return self._size_sqm

    @size_sqm.setter
    def size_sqm(self, value: float) -> None:
        if value <= 0:
            raise ValidationError("size_sqm", "Plot size must be greater than zero.")
        self._size_sqm = float(value)

    @property
    def location_description(self) -> str:
        return self._location_description

    @location_description.setter
    def location_description(self, value: str) -> None:
        self._location_description = value.strip()

    @property
    def status(self) -> PlotStatus:
        return self._status

    @status.setter
    def status(self, new_status: PlotStatus) -> None:
        self._status = new_status if isinstance(new_status, PlotStatus) else PlotStatus(new_status)

    @property
    def current_holder_id(self) -> Optional[str]:
        return self._current_holder_id

    @current_holder_id.setter
    def current_holder_id(self, holder_id: Optional[str]) -> None:
        self._current_holder_id = holder_id

    @property
    def annual_base_rate_per_sqm(self) -> float:
        return self._annual_base_rate_per_sqm

    @annual_base_rate_per_sqm.setter
    def annual_base_rate_per_sqm(self, value: float) -> None:
        if value < 0:
            raise ValidationError("annual_base_rate_per_sqm", "Rate cannot be negative.")
        self._annual_base_rate_per_sqm = float(value)

    def is_available(self) -> bool:
        return self._status == PlotStatus.AVAILABLE and self._current_holder_id is None

    def mark_allocated(self, holder_id: str) -> None:
        self._status = PlotStatus.OCCUPIED
        self._current_holder_id = holder_id

    def mark_vacated(self) -> None:
        self._status = PlotStatus.AVAILABLE
        self._current_holder_id = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "plot_id": self._plot_id,
            "site_id": self._site_id,
            "plot_number": self._plot_number,
            "size_sqm": self._size_sqm,
            "location_description": self._location_description,
            "status": self._status.value,
            "current_holder_id": self._current_holder_id,
            "annual_base_rate_per_sqm": self._annual_base_rate_per_sqm,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Plot":
        return cls(
            plot_id=data["plot_id"],
            site_id=data["site_id"],
            plot_number=data["plot_number"],
            size_sqm=data["size_sqm"],
            location_description=data.get("location_description", ""),
            status=PlotStatus(data.get("status", PlotStatus.AVAILABLE.value)),
            current_holder_id=data.get("current_holder_id"),
            annual_base_rate_per_sqm=data.get("annual_base_rate_per_sqm", 0.50),
        )

    def __repr__(self) -> str:
        return f"<Plot(id='{self.plot_id}', num='{self.plot_number}', status='{self.status.value}')>"


class AllotmentSite:
    """Aggregate Root representing an entire allotment community facility.

    Demonstrates Composition (a Site manages its Plots and Facilities).
    """

    def __init__(
        self,
        site_id: str,
        name: str,
        address: str,
        postcode: str,
        site_manager: str,
        manager_phone: str,
        manager_email: str,
        facilities: Optional[Set[FacilityType]] = None,
    ):
        if not site_id or not site_id.strip():
            raise ValidationError("site_id", "Site ID cannot be empty.")
        if not name or not name.strip():
            raise ValidationError("name", "Site name cannot be empty.")
        PlotHolder._validate_email(manager_email)

        self._site_id: str = site_id.strip()
        self._name: str = name.strip()
        self._address: str = address.strip()
        self._postcode: str = postcode.strip().upper()
        self._site_manager: str = site_manager.strip()
        self._manager_phone: str = manager_phone.strip()
        self._manager_email: str = manager_email.strip()
        self._facilities: Set[FacilityType] = set(facilities or [])
        self._plots: Dict[str, Plot] = {}

    @property
    def site_id(self) -> str:
        return self._site_id

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, val: str) -> None:
        if not val.strip():
            raise ValidationError("name", "Site name cannot be blank.")
        self._name = val.strip()

    @property
    def address(self) -> str:
        return self._address

    @address.setter
    def address(self, val: str) -> None:
        self._address = val.strip()

    @property
    def postcode(self) -> str:
        return self._postcode

    @postcode.setter
    def postcode(self, val: str) -> None:
        self._postcode = val.strip().upper()

    @property
    def site_manager(self) -> str:
        return self._site_manager

    @site_manager.setter
    def site_manager(self, val: str) -> None:
        self._site_manager = val.strip()

    @property
    def manager_phone(self) -> str:
        return self._manager_phone

    @manager_phone.setter
    def manager_phone(self, val: str) -> None:
        self._manager_phone = val.strip()

    @property
    def manager_email(self) -> str:
        return self._manager_email

    @manager_email.setter
    def manager_email(self, val: str) -> None:
        PlotHolder._validate_email(val)
        self._manager_email = val.strip()

    @property
    def facilities(self) -> Set[FacilityType]:
        return set(self._facilities)

    def add_facility(self, facility: FacilityType) -> None:
        self._facilities.add(facility)

    def remove_facility(self, facility: FacilityType) -> None:
        self._facilities.discard(facility)

    @property
    def plots(self) -> Dict[str, Plot]:
        """Encapsulated dictionary of plots within this site."""
        return dict(self._plots)

    def add_plot(self, plot: Plot) -> None:
        if plot.site_id != self._site_id:
            raise ValidationError("site_id", f"Plot site_id '{plot.site_id}' does not match site '{self._site_id}'.")
        self._plots[plot.plot_id] = plot

    def remove_plot(self, plot_id: str) -> Optional[Plot]:
        return self._plots.pop(plot_id, None)

    def get_plot(self, plot_id: str) -> Optional[Plot]:
        return self._plots.get(plot_id)

    @property
    def total_plots(self) -> int:
        return len(self._plots)

    @property
    def occupied_plots_count(self) -> int:
        return sum(1 for p in self._plots.values() if p.status == PlotStatus.OCCUPIED)

    @property
    def available_plots_count(self) -> int:
        return sum(1 for p in self._plots.values() if p.status == PlotStatus.AVAILABLE)

    @property
    def occupancy_rate_percentage(self) -> float:
        if not self._plots:
            return 0.0
        return (self.occupied_plots_count / self.total_plots) * 100.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "site_id": self._site_id,
            "name": self._name,
            "address": self._address,
            "postcode": self._postcode,
            "site_manager": self._site_manager,
            "manager_phone": self._manager_phone,
            "manager_email": self._manager_email,
            "facilities": [f.value for f in self._facilities],
            "plots": [p.to_dict() for p in self._plots.values()],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AllotmentSite":
        facilities = {FacilityType(f) for f in data.get("facilities", [])}
        site = cls(
            site_id=data["site_id"],
            name=data["name"],
            address=data.get("address", ""),
            postcode=data.get("postcode", ""),
            site_manager=data.get("site_manager", "Unassigned"),
            manager_phone=data.get("manager_phone", ""),
            manager_email=data.get("manager_email", ""),
            facilities=facilities,
        )
        for pdata in data.get("plots", []):
            plot = Plot.from_dict(pdata)
            site.add_plot(plot)
        return site

    def __repr__(self) -> str:
        return f"<AllotmentSite(id='{self.site_id}', name='{self.name}', total_plots={self.total_plots})>"


class AllocationRecord:
    """Maintains official contractual allocation of a plot to a registered holder."""

    def __init__(
        self,
        allocation_id: str,
        site_id: str,
        plot_id: str,
        holder_id: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        is_active: bool = True,
        notes: str = "",
    ):
        self.allocation_id: str = allocation_id or f"ALC-{_short_id(6)}"
        self.site_id: str = site_id
        self.plot_id: str = plot_id
        self.holder_id: str = holder_id
        self.start_date: str = start_date or datetime.now().strftime("%Y-%m-%d")
        self.end_date: Optional[str] = end_date
        self.is_active: bool = is_active
        self.notes: str = notes

    def terminate_allocation(self, termination_date: Optional[str] = None) -> None:
        self.is_active = False
        self.end_date = termination_date or datetime.now().strftime("%Y-%m-%d")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "allocation_id": self.allocation_id,
            "site_id": self.site_id,
            "plot_id": self.plot_id,
            "holder_id": self.holder_id,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "is_active": self.is_active,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AllocationRecord":
        return cls(
            allocation_id=data["allocation_id"],
            site_id=data["site_id"],
            plot_id=data["plot_id"],
            holder_id=data["holder_id"],
            start_date=data.get("start_date"),
            end_date=data.get("end_date"),
            is_active=data.get("is_active", True),
            notes=data.get("notes", ""),
        )

    def __repr__(self) -> str:
        return (
            f"<Allocation(id='{self.allocation_id}', plot='{self.plot_id}', "
            f"holder='{self.holder_id}', active={self.is_active})>"
        )


class ChargeInvoice:
    """Itemised annual maintenance charge notice for an allocated plot."""

    def __init__(
        self,
        invoice_id: str,
        allocation_id: str,
        site_id: str,
        plot_id: str,
        holder_id: str,
        base_charge: float,
        facility_charge: float,
        concession_discount: float,
        issue_date: Optional[str] = None,
        due_date: Optional[str] = None,
        amount_paid: float = 0.0,
    ):
        self.invoice_id: str = invoice_id or f"INV-{_short_id(6)}"
        self.allocation_id: str = allocation_id
        self.site_id: str = site_id
        self.plot_id: str = plot_id
        self.holder_id: str = holder_id
        self.base_charge: float = round(float(base_charge), 2)
        self.facility_charge: float = round(float(facility_charge), 2)
        self.concession_discount: float = round(float(concession_discount), 2)

        # Net total due after concession
        subtotal = self.base_charge + self.facility_charge
        self.total_due: float = round(max(0.0, subtotal - self.concession_discount), 2)
        self.amount_paid: float = round(float(amount_paid), 2)
        self.issue_date: str = issue_date or datetime.now().strftime("%Y-%m-%d")
        self.due_date: str = due_date or datetime.now().strftime("%Y-%m-%d")

    @property
    def outstanding_balance(self) -> float:
        return round(max(0.0, self.total_due - self.amount_paid), 2)

    @property
    def status(self) -> InvoiceStatus:
        if self.outstanding_balance == 0.0:
            return InvoiceStatus.PAID
        today = datetime.now().strftime("%Y-%m-%d")
        if self.due_date < today:
            return InvoiceStatus.OVERDUE
        elif self.amount_paid > 0:
            return InvoiceStatus.PARTIALLY_PAID
        return InvoiceStatus.PENDING

    def record_payment_credit(self, amount: float) -> None:
        if amount <= 0:
            raise ValidationError("amount", "Payment credit must be strictly positive.")
        self.amount_paid = round(self.amount_paid + amount, 2)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "invoice_id": self.invoice_id,
            "allocation_id": self.allocation_id,
            "site_id": self.site_id,
            "plot_id": self.plot_id,
            "holder_id": self.holder_id,
            "base_charge": self.base_charge,
            "facility_charge": self.facility_charge,
            "concession_discount": self.concession_discount,
            "total_due": self.total_due,
            "amount_paid": self.amount_paid,
            "outstanding_balance": self.outstanding_balance,
            "issue_date": self.issue_date,
            "due_date": self.due_date,
            "status": self.status.value,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ChargeInvoice":
        inv = cls(
            invoice_id=data["invoice_id"],
            allocation_id=data["allocation_id"],
            site_id=data["site_id"],
            plot_id=data["plot_id"],
            holder_id=data["holder_id"],
            base_charge=data["base_charge"],
            facility_charge=data.get("facility_charge", 0.0),
            concession_discount=data.get("concession_discount", 0.0),
            issue_date=data.get("issue_date"),
            due_date=data.get("due_date"),
            amount_paid=data.get("amount_paid", 0.0),
        )
        return inv

    def __repr__(self) -> str:
        return (
            f"<Invoice(id='{self.invoice_id}', total=£{self.total_due:.2f}, "
            f"balance=£{self.outstanding_balance:.2f}, status='{self.status.value}')>"
        )


class Payment:
    """Represents a financial transaction recorded against a maintenance charge invoice."""

    def __init__(
        self,
        payment_id: str,
        invoice_id: str,
        holder_id: str,
        amount: float,
        payment_method: PaymentMethod,
        payment_type: PaymentType = PaymentType.ONE_OFF,
        transaction_reference: Optional[str] = None,
        payment_date: Optional[str] = None,
        notes: str = "",
    ):
        if amount <= 0:
            raise ValidationError("amount", "Payment amount must be greater than zero.")

        self.payment_id: str = payment_id or f"PAY-{_short_id(6)}"
        self.invoice_id: str = invoice_id
        self.holder_id: str = holder_id
        self.amount: float = round(float(amount), 2)
        self.payment_method: PaymentMethod = (
            payment_method if isinstance(payment_method, PaymentMethod) else PaymentMethod(payment_method)
        )
        self.payment_type: PaymentType = (
            payment_type if isinstance(payment_type, PaymentType) else PaymentType(payment_type)
        )
        self.transaction_reference: str = transaction_reference or f"TXN-{_short_id(8)}"
        self.payment_date: str = payment_date or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.notes: str = notes

    def to_dict(self) -> Dict[str, Any]:
        return {
            "payment_id": self.payment_id,
            "invoice_id": self.invoice_id,
            "holder_id": self.holder_id,
            "amount": self.amount,
            "payment_method": self.payment_method.value,
            "payment_type": self.payment_type.value,
            "transaction_reference": self.transaction_reference,
            "payment_date": self.payment_date,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Payment":
        return cls(
            payment_id=data["payment_id"],
            invoice_id=data["invoice_id"],
            holder_id=data["holder_id"],
            amount=data["amount"],
            payment_method=PaymentMethod(data["payment_method"]),
            payment_type=PaymentType(data.get("payment_type", PaymentType.ONE_OFF.value)),
            transaction_reference=data.get("transaction_reference"),
            payment_date=data.get("payment_date"),
            notes=data.get("notes", ""),
        )

    def __repr__(self) -> str:
        return f"<Payment(id='{self.payment_id}', amount=£{self.amount:.2f}, ref='{self.transaction_reference}')>"


class Receipt:
    """Immutable confirmation voucher generated following a successful payment settlement."""

    def __init__(
        self,
        receipt_id: str,
        payment: Payment,
        invoice: ChargeInvoice,
        member_name: str,
        site_name: str,
        plot_number: str,
        remaining_balance: float,
    ):
        self.receipt_id: str = receipt_id or f"RCP-{_short_id(6)}"
        self.payment_id: str = payment.payment_id
        self.transaction_reference: str = payment.transaction_reference
        self.invoice_id: str = invoice.invoice_id
        self.member_name: str = member_name
        self.site_name: str = site_name
        self.plot_number: str = plot_number
        self.amount_paid: float = payment.amount
        self.payment_method: str = payment.payment_method.value
        self.payment_type: str = payment.payment_type.value
        self.remaining_balance: float = round(remaining_balance, 2)
        self.timestamp: str = payment.payment_date

    def generate_printable_receipt(self) -> str:
        """Outputs an authentic formatted receipt voucher."""
        separator = "=" * 54
        thin_sep = "-" * 54
        return f"""
{separator}
   GREENROOTS COMMUNITY ALLOTMENT ASSOCIATION
        OFFICIAL PAYMENT CONFIRMATION RECEIPT
{separator}
 Receipt ID   : {self.receipt_id}
 Txn Ref      : {self.transaction_reference}
 Date & Time  : {self.timestamp}
{thin_sep}
 Member Name  : {self.member_name}
 Allotment    : {self.site_name} (Plot #{self.plot_number})
 Invoice Ref  : {self.invoice_id}
 Payment Type : {self.payment_type}
 Payment Mode : {self.payment_method}
{thin_sep}
 AMOUNT SETTLED    : £{self.amount_paid:10.2f}
 REMAINING ARREARS : £{self.remaining_balance:10.2f}
{thin_sep}
 Status       : {"PAID IN FULL" if self.remaining_balance == 0.0 else "PARTIAL PAYMENT POSTED"}
 Simulated payment authorized. Thank you for your support!
{separator}
"""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "receipt_id": self.receipt_id,
            "payment_id": self.payment_id,
            "transaction_reference": self.transaction_reference,
            "invoice_id": self.invoice_id,
            "member_name": self.member_name,
            "site_name": self.site_name,
            "plot_number": self.plot_number,
            "amount_paid": self.amount_paid,
            "payment_method": self.payment_method,
            "payment_type": self.payment_type,
            "remaining_balance": self.remaining_balance,
            "timestamp": self.timestamp,
        }


class Announcement:
    """Official bulletin or notice disseminated across allotment sites.

    Can be targeted to a single site or broadcast network-wide.
    """

    def __init__(
        self,
        announcement_id: str,
        title: str,
        description: str,
        category: AnnouncementCategory,
        site_id: Optional[str] = None,
        author: str = "Site Administration",
        published_date: Optional[str] = None,
        is_urgent: bool = False,
    ):
        if not title or not title.strip():
            raise ValidationError("title", "Announcement title cannot be empty.")

        self.announcement_id: str = announcement_id or f"ANN-{_short_id(6)}"
        self.title: str = title.strip()
        self.description: str = description.strip()
        self.category: AnnouncementCategory = (
            category if isinstance(category, AnnouncementCategory) else AnnouncementCategory(category)
        )
        self.site_id: Optional[str] = site_id.strip() if site_id else None
        self.author: str = author.strip()
        self.published_date: str = published_date or datetime.now().strftime("%Y-%m-%d %H:%M")
        self.is_urgent: bool = is_urgent

    @property
    def is_site_specific(self) -> bool:
        return self.site_id is not None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "announcement_id": self.announcement_id,
            "title": self.title,
            "description": self.description,
            "category": self.category.value,
            "site_id": self.site_id,
            "author": self.author,
            "published_date": self.published_date,
            "is_urgent": self.is_urgent,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Announcement":
        return cls(
            announcement_id=data["announcement_id"],
            title=data["title"],
            description=data.get("description", ""),
            category=AnnouncementCategory(data["category"]),
            site_id=data.get("site_id"),
            author=data.get("author", "Site Administration"),
            published_date=data.get("published_date"),
            is_urgent=data.get("is_urgent", False),
        )

    def __repr__(self) -> str:
        target = f"Site:{self.site_id}" if self.site_id else "All Sites"
        return f"<Announcement(id='{self.announcement_id}', title='{self.title}', target='{target}')>"
