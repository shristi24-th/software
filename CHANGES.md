# Corrections made

## Missing requirements added
- **Create / update / remove for sites, plots and plot holders** (brief: Software Artefact Criteria, and requirement d).
  New `greenroots/services/registry_service.py` (`RegistryService`), plus GUI buttons:
  Add / Edit / Remove Site, Add / Edit / Remove Plot, Edit / Remove Member.
  - Sites with occupied plots, occupied plots, and members who hold plots or owe money cannot be removed.
  - Removing a site also removes its (unoccupied) plots from both plot collections.
  - Plot status cannot be manually set to or from "Occupied"; only allocate/release changes it.
  - New setters added in `core/models.py` for the editable fields (site address, postcode,
    manager phone/email; plot number and rate; concessionary discount).
- **Modifying an allocation** (requirement d): `AllocationService.transfer_allocation()` moves a plot to
  another member. All checks run first, so a failed transfer changes nothing. GUI: "Transfer to Another Member".
- **Site-specific announcements** (requirement h): the GUI always published to all sites. Added a
  "Target Site" drop-down.

## Bugs fixed
- `main.py`: `except tk.TclError` used `tk` without importing it, so the no-display fallback crashed with a
  `NameError` instead of switching to CLI mode.
- Member IDs were `MEM-{count + 101}` (giving MEM-107 after MEM-006) and would repeat an existing ID once
  a member was removed. Now `RegistryService.next_member_id()` gives the next unused number (MEM-007, ...).
- Registering a member with an email already in use is now rejected.
- The Sites tab always jumped back to the first site after any change; it now keeps the selected site.

## Other
- `uuid` replaced with `random` for ID generation, since the README listed `random` but not `uuid`
  as an allowed library.
- `report_service.py`: updated `create_financial_chart()` to use the shorter title
  `"Fees Collected vs Outstanding Arrears"` and move slice labels into a bottom legend (D8).
- `core/models.py`: aligned `Plot.__init__` validation (non-blank `plot_number`, non-negative
  `annual_base_rate_per_sqm`) with its setters, added email validation on `AllotmentSite.manager_email`,
  and handled 0-total invoices in `ChargeInvoice.status`.
- `services/announcement_service.py` & `services/persistence_service.py`: validated target `site_id`
  existence when publishing site-specific notices and made `import_all_from_json()` atomic before
  clearing existing in-memory data.
- `gui/app.py`: improved modal error dialog parenting, transfer-with-no-other-members guard, and
  error handling on export/import and announcement publishing.
- `services/fee_strategy.py`, `repository/in_memory_repo.py` & `gui/app.py`: extracted shared
  `_compute_subtotal()` helper on `FeeCalculationStrategy`, replaced raw `receipts` dict with
  `ReceiptRepository(InMemoryRepository[Receipt])`, and removed unused `self.fee_context` in GUI.
- `gui/app.py` & `core/models.py`: added site `FacilityType` selection in Add/Edit Site dialogs,
  selected-invoice receipt lookup in Billing & Payments, and `InvoiceStatus.OVERDUE` evaluation
  for past-due unpaid invoices.
- README: removed the "Target Grade" line, updated the test count (now 42) and the library list,
  and described the new features.
- 13 tests in `greenroots/tests/test_registry_service.py`, 6 tests in `test_finance_service.py`,
  and 12 tests in `greenroots/tests/test_report_and_integrity.py`.
- `services/announcement_service.py` & `gui/app.py` (`feature/announcement-crud`): added `update_announcement()` and `remove_announcement()` with Edit/Remove Notice controls in Tab 5.
- `services/finance_service.py` & `gui/app.py` (`feature/receipt-history`): added `get_receipts_for_invoice()` and multi-receipt selector dropdown in the receipt viewer popup.
- `tests/test_report_and_integrity.py`, `README.md` & `CHANGES.md` (`feature/cli-and-docs`): added CLI summary and chart rendering tests. All 46 tests pass (unittest and pytest).
