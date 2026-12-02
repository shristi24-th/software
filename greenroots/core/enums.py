"""GreenRoots Community Allotment Management System
Core Domain Enumerations
"""

from enum import Enum


class PlotStatus(str, Enum):
    """Lifecycle status of an allotment plot."""
    AVAILABLE = "Available"
    OCCUPIED = "Occupied"
    UNDER_MAINTENANCE = "Under Maintenance"
    RESERVED = "Reserved"


class MemberType(str, Enum):
    """Categorisation of plot holders."""
    STANDARD = "Standard"
    CONCESSIONARY = "Concessionary"


class ConcessionType(str, Enum):
    """Sub-type qualification for concessionary discount."""
    NONE = "None"
    SENIOR = "Senior Citizen (65+)"
    STUDENT = "Full-Time Student"
    LOW_INCOME = "Low Income / Jobseeker"
    DISABILITY = "Disability Allowance"


class PaymentMethod(str, Enum):
    """Permitted methods of payment."""
    BANK_TRANSFER = "Direct Bank Transfer"
    DEBIT_CARD = "Debit Card"
    CASH = "Cash Settlement"
    CHEQUE = "Cheque"


class PaymentType(str, Enum):
    """Payment schedule structure."""
    ONE_OFF = "One-Off Lump Sum"
    INSTALMENT = "Instalment Payment"


class InvoiceStatus(str, Enum):
    """Financial settlement status of a maintenance charge."""
    PENDING = "Pending"
    PARTIALLY_PAID = "Partially Paid"
    PAID = "Paid in Full"
    OVERDUE = "Overdue"


class FacilityType(str, Enum):
    """Shared allotment communal infrastructure."""
    WATER_TAP = "Mains Water Tap"
    COMMUNAL_SHED = "Secure Communal Shed"
    COMPOSTING_BAY = "Community Composting Bay"
    TOOL_LIBRARY = "Shared Tool Library"
    SECURITY_FENCING = "Perimeter Security Fencing"
    TOILET = "Compost / Flush Toilet"


class AnnouncementCategory(str, Enum):
    """Classification for site bulletins and notices."""
    MAINTENANCE = "Site Maintenance"
    COMMUNITY_EVENT = "Community Event / Workday"
    FACILITY_CLOSURE = "Facility Closure"
    SEASONAL_NOTICE = "Seasonal Cultivation Notice"
    REGULATORY_UPDATE = "Association Rule Update"
