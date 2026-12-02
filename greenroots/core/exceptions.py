"""GreenRoots Community Allotment Management System
Domain Exceptions Hierarchy
"""


class GreenRootsException(Exception):
    """Base exception for all GreenRoots domain and service errors."""
    def __init__(self, message: str, error_code: str = "ERR_GENERAL"):
        super().__init__(message)
        self.message = message
        self.error_code = error_code

    def __str__(self) -> str:
        return f"[{self.error_code}] {self.message}"


class EntityNotFoundException(GreenRootsException):
    """Raised when an entity with a specific ID cannot be located."""
    def __init__(self, entity_name: str, entity_id: str):
        super().__init__(
            message=f"{entity_name} with identifier '{entity_id}' was not found.",
            error_code="ERR_NOT_FOUND"
        )
        self.entity_name = entity_name
        self.entity_id = entity_id


class DuplicateEntityException(GreenRootsException):
    """Raised when attempting to create an entity with an already existing ID."""
    def __init__(self, entity_name: str, entity_id: str):
        super().__init__(
            message=f"{entity_name} with identifier '{entity_id}' already exists in the system.",
            error_code="ERR_DUPLICATE_ENTITY"
        )
        self.entity_name = entity_name
        self.entity_id = entity_id


class InvalidAllocationException(GreenRootsException):
    """Raised when an allocation invariant or business rule is violated."""
    def __init__(self, message: str):
        super().__init__(message=message, error_code="ERR_INVALID_ALLOCATION")


class PlotNotAvailableException(InvalidAllocationException):
    """Raised when attempting to allocate a plot that is already occupied or under maintenance."""
    def __init__(self, plot_id: str, current_status: str):
        super().__init__(
            message=f"Plot '{plot_id}' cannot be allocated. Current status: '{current_status}'."
        )
        self.plot_id = plot_id
        self.current_status = current_status


class MemberAllocationLimitExceededException(InvalidAllocationException):
    """Raised when a plot holder exceeds the permissible number of active plots."""
    def __init__(self, holder_id: str, max_plots: int):
        super().__init__(
            message=f"Member '{holder_id}' has reached the maximum allocation limit of {max_plots} plots."
        )
        self.holder_id = holder_id
        self.max_plots = max_plots


class InvalidPaymentException(GreenRootsException):
    """Raised when a payment transaction violates financial integrity rules."""
    def __init__(self, message: str):
        super().__init__(message=message, error_code="ERR_INVALID_PAYMENT")


class ExcessivePaymentException(InvalidPaymentException):
    """Raised when payment exceeds the remaining outstanding balance on an invoice."""
    def __init__(self, invoice_id: str, amount_attempted: float, balance_due: float):
        super().__init__(
            message=(
                f"Payment of £{amount_attempted:.2f} exceeds outstanding balance of "
                f"£{balance_due:.2f} on invoice '{invoice_id}'."
            )
        )
        self.invoice_id = invoice_id
        self.amount_attempted = amount_attempted
        self.balance_due = balance_due


class ValidationError(GreenRootsException):
    """Raised when attribute input validation fails."""
    def __init__(self, field_name: str, message: str):
        super().__init__(
            message=f"Validation failed for field '{field_name}': {message}",
            error_code="ERR_VALIDATION"
        )
        self.field_name = field_name
