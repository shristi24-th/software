# GreenRoots Community Association – Allotment Management System
**Module:** CPS7002 – Software Design and Development  
**Academic Level:** Level 7 (Postgraduate / Master's Degree)  
**Institution:** St Mary's University, Twickenham, London  
**Module Convenor:** Reza Moosaei | **Assessment:** 2 (Software Artefact with Report, 60%)

---

## 1. System Overview
GreenRoots is an enterprise-grade, in-memory, object-oriented desktop application designed to streamline the administration of multi-site community allotments across Greater London. It completely replaces inefficient paper and spreadsheet logs with an architecturally decoupled Python system supporting site and plot management, member tiering, automated invariant-enforced allocations, maintenance fee generation via the Strategy Pattern, simulated payments, receipt generation, and visual analytics.

### Key Architectural Characteristics
* **Language & Libraries:** Python 3.12+. Third-party: `matplotlib`, `pytest`. Standard library: `abc`, `contextlib` (tests), `csv`, `datetime`, `enum`, `io` (tests), `json`, `os`, `random`, `sys`, `tempfile` (tests), `tkinter`, `typing`, `unittest`.
* **Persistence Paradigm:** 100% In-Memory Python data collections (`dict`, `list`, `set`) wrapped within Generic Repository abstractions. User-initiated JSON snapshot and CSV export/import handlers operate strictly on demand without compromising the in-memory architecture.
* **Graphical User Interface:** Modernised multi-tab desktop UI built in **Tkinter**, featuring embedded **Matplotlib** operational and financial charts.
* **Testing:** Dual-harness test suite supported by both Python `unittest` and `pytest`.

---

## 2. Layered Architecture & Design Patterns

```
                                [ Presentation Layer ]
                               (Tkinter GUI / main.py)
                                          │
                                          ▼
                                 [ Service Layer ]
            ┌───────────────────┬───────────────────┬───────────────────┐
            ▼                   ▼                   ▼                   ▼
    AllocationService     FinanceService      ReportService      PersistenceService
    (Invariants, Caps,   (Ledger & Receipts) (KPIs & Matplotlib)  (User JSON/CSV)
     Transfers)

                         RegistryService
          (Create / update / remove sites, plots, members)
            │                   │                   │                   │
            └───────────────────┴─────────┬─────────┴───────────────────┘
                                          │
                        ┌─────────────────┴─────────────────┐
                        ▼                                   ▼
             [ Strategy Pattern ]                 [ Observer Pattern ]
           FeeCalculationStrategy                AnnouncementSubject
          (Standard vs Concession)               (Audit Log Observer)
                        │                                   │
                        └─────────────────┬─────────────────┘
                                          │
                                          ▼
                                [ Domain Model Layer ]
                AllotmentSite, Plot, PlotHolder (Standard/Concessionary),
                AllocationRecord, ChargeInvoice, Payment, Receipt
                                          │
                                          ▼
                              [ In-Memory Data Store ]
                           Generic InMemoryRepository[T]
                            (Sites, Plots, Members, etc.)
```

### Applied Gang of Four (GoF) Design Patterns:
1. **Strategy Pattern (`FeeCalculationStrategy`):** Encapsulates annual maintenance fee algorithms, isolating base square-metre rates, communal infrastructure surcharges, and statutory member concession discounts.
2. **Repository Pattern (`InMemoryRepository[T]`):** Abstracts entity collection storage, decoupling domain logic from runtime memory structures and providing future extensibility.
3. **Observer Pattern (`AnnouncementService`):** Dispatches community bulletins and emergency site notifications to registered audit observers and subscribers.
4. **Aggregate Root Pattern (`AllotmentSite`):** Maintains consistency boundaries across internal plots, communal facilities, and localized occupancy metrics.

---

## 3. Installation & Prerequisites

The solution requires standard Python 3.12+ and uses only the approved libraries.

```bash
# Clone or extract repository into your workspace
cd software   # (or GreenRoots_Software_Artefact_corrected)

# Verify Python version (requires Python 3.12+)
python --version
```

If `matplotlib` or `pytest` are not yet installed in your Python environment:
```bash
pip install matplotlib pytest
```

---

## 4. Execution Instructions

### A. Launch Graphical User Interface (Default)
```bash
python main.py
```
* **Tab 1: Sites & Plots:** Add, edit and remove allotment sites and plots, inspect plot dimensions and monitor occupancy. Sites with occupied plots, and occupied plots, cannot be removed.
* **Tab 2: Plot Holders:** Register, edit and remove Standard and Concessionary members with input validation. Members holding plots or owing money cannot be removed.
* **Tab 3: Allocations:** Allocate available plots, transfer an allocation to another member, or release it. Enforces business rules (prevents double allocation, limits 2 plots per member) and generates maintenance charge notices automatically.
* **Tab 4: Billing & Payments:** Review itemised invoices, record one-off or instalment payments, view balances, and browse printable payment receipts for any instalment or session payment (simulated).
* **Tab 5: Notices & Bulletins:** Publish, edit, and remove announcements targeted to a chosen site or broadcast across all sites.
* **Tab 6: Visual Analytics:** Live executive dashboard featuring embedded Matplotlib charts (plot availability bar chart and financial recovery pie chart).
* **Tab 7: Backup & Restore:** Initiate on-demand JSON system snapshots and export plots and members to CSV tables.

### B. Command-Line Interface (Headless / Terminal Evaluation)
```bash
python main.py --cli
```
Outputs complete executive KPIs and tabular site-by-site operational breakdowns directly to stdout.

### C. Automated Unit Testing
To run tests using the built-in `unittest` runner:
```bash
python main.py --test
# Or alternatively:
python -m unittest discover -s greenroots/tests -p "test_*.py" -v
```

To run tests using `pytest`:
```bash
python -m pytest greenroots/tests -v
```

---

## 5. Test Suite Verification Summary
The automated test suite contains 46 unit tests covering:
* `test_domain_models.py`: Encapsulation, polymorphic discount dispatch, property validation, site aggregate composition.
* `test_fee_strategy.py`: Standard vs. concession pricing algorithms, strategy context resolution.
* `test_allocation_rules.py`: Happy-path allocations, double-booking prevention (`PlotNotAvailableException`), household limit enforcement (`MemberAllocationLimitExceededException`), plot release.
* `test_finance_service.py`: Invoice reconciliation, instalment tracking, chronological invoice receipt history lookup and missing-invoice guards, excessive payment rejection (`ExcessivePaymentException`), receipt formatting.
* `test_persistence.py`: User-initiated JSON export/import cycle, CSV generation.
* `test_registry_service.py`: Create/update/remove of sites, plots and members, facility updates, removal safeguards, member ID generation, allocation transfer (including a failed transfer leaving data unchanged).
* `test_report_and_integrity.py`: CLI overview output, occupancy and financial chart rendering (empty & populated states, D8), constructor validation, zero-due and overdue invoice status, announcement CRUD & site validation, Observer dispatch, `ReceiptRepository`, and atomic JSON restore.

---

## 6. Project Structure & Version Control
```text
GreenRoots_Software_Artefact_corrected/
├── main.py
├── README.md
├── CHANGES.md
├── .gitignore
└── greenroots/
    ├── core/        # Domain models, enums, custom exceptions
    ├── repository/  # Generic InMemoryRepository[T] and GreenRootsDataStore
    ├── services/    # Allocation, Registry, Strategy, Finance, Observer, Report, Persistence
    ├── gui/         # Multi-tab Tkinter GUI
    └── tests/       # 46 automated unittest / pytest unit tests
```
Version control uses Git (`main`, `develop`, and feature branches with conventional commits) hosted at `https://github.com/shristi24-th/software`.
