"""GreenRoots Community Allotment Management System
Tkinter Graphical User Interface (GUI)

Implements a professional multi-tab interface supporting full administrative
workflows: Sites, Plots, Members, Allocations, Billing, Analytics, and Data Export.
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog, scrolledtext
from typing import Optional, List, Dict

try:
    import matplotlib
    matplotlib.use("TkAgg")
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False
    FigureCanvasTkAgg = None

from greenroots.repository.in_memory_repo import GreenRootsDataStore
from greenroots.services.allocation_service import AllocationService
from greenroots.services.finance_service import FinanceService
from greenroots.services.report_service import ReportService
from greenroots.services.announcement_service import AnnouncementService
from greenroots.services.persistence_service import PersistenceService
from greenroots.services.registry_service import RegistryService

from greenroots.core.models import (
    AllotmentSite,
    Plot,
    StandardMember,
    ConcessionaryMember,
)
from greenroots.core.enums import (
    PlotStatus,
    MemberType,
    ConcessionType,
    PaymentMethod,
    PaymentType,
    FacilityType,
    AnnouncementCategory,
)
from greenroots.core.exceptions import GreenRootsException, ValidationError


class GreenRootsApp(tk.Tk):
    """Main Application Window for GreenRoots Allotment Management."""

    def __init__(self, data_store: GreenRootsDataStore):
        super().__init__()
        self.title("GreenRoots Community Association – Allotment Management System")
        self.geometry("1180x760")
        self.minsize(980, 640)

        self.store = data_store
        self.allocation_service = AllocationService(self.store)
        self.finance_service = FinanceService(self.store)
        self.report_service = ReportService(self.store)
        self.announcement_service = AnnouncementService(self.store)
        self.persistence_service = PersistenceService(self.store)
        self.registry_service = RegistryService(self.store)
        self._selected_site_id: Optional[str] = None

        self._configure_styles()
        self._build_layout()
        self.refresh_all_views()

    def _configure_styles(self):
        self.style = ttk.Style(self)
        # Attempt to use 'clam' or standard modern theme
        try:
            self.style.theme_use("clam")
        except tk.TclError:
            pass

        self.style.configure(".", font=("Segoe UI", 9))
        self.style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))
        self.style.configure("Header.TLabel", font=("Segoe UI", 14, "bold"), foreground="#1b5e20")
        self.style.configure("SubHeader.TLabel", font=("Segoe UI", 10, "italic"), foreground="#424242")
        self.style.configure("Primary.TButton", font=("Segoe UI", 9, "bold"))

    def _build_layout(self):
        # Top branding header
        header_frame = ttk.Frame(self, padding=(15, 10))
        header_frame.pack(fill=tk.X)

        title_lbl = ttk.Label(
            header_frame,
            text="GreenRoots Community Association",
            style="Header.TLabel"
        )
        title_lbl.pack(anchor=tk.W)

        subtitle_lbl = ttk.Label(
            header_frame,
            text="Allotment Administration, Plot Allocation, Maintenance Ledger & Analytics",
            style="SubHeader.TLabel"
        )
        subtitle_lbl.pack(anchor=tk.W)

        # Tabbed notebook
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=(5, 10))

        # Create tab containers
        self.tab_sites = ttk.Frame(self.notebook, padding=10)
        self.tab_members = ttk.Frame(self.notebook, padding=10)
        self.tab_allocations = ttk.Frame(self.notebook, padding=10)
        self.tab_finance = ttk.Frame(self.notebook, padding=10)
        self.tab_announcements = ttk.Frame(self.notebook, padding=10)
        self.tab_reports = ttk.Frame(self.notebook, padding=10)
        self.tab_data = ttk.Frame(self.notebook, padding=10)

        self.notebook.add(self.tab_sites, text="Sites & Plots")
        self.notebook.add(self.tab_members, text="Plot Holders")
        self.notebook.add(self.tab_allocations, text="Allocations")
        self.notebook.add(self.tab_finance, text="Billing & Payments")
        self.notebook.add(self.tab_announcements, text="Notices & Bulletins")
        self.notebook.add(self.tab_reports, text="Visual Analytics")
        self.notebook.add(self.tab_data, text="Backup & Restore")

        self._build_sites_tab()
        self._build_members_tab()
        self._build_allocations_tab()
        self._build_finance_tab()
        self._build_announcements_tab()
        self._build_reports_tab()
        self._build_data_tab()

        # Status Bar
        self.status_var = tk.StringVar(value="System Initialised. In-Memory Datastore Active.")
        status_bar = ttk.Label(self, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W, padding=(10, 4))
        status_bar.pack(fill=tk.X, side=tk.BOTTOM)

    # -------------------------------------------------------------
    # SHARED FORM DIALOG
    # -------------------------------------------------------------
    def _form_dialog(self, title: str, fields: List[tuple], on_submit) -> None:
        """Opens a modal form.

        fields: list of (key, label, default, options). If options is a list the
        field is a read-only drop-down, otherwise a text entry.
        on_submit(values) performs the action; any GreenRootsException or
        ValueError it raises is shown to the user and the dialog stays open.
        """
        dlg = tk.Toplevel(self)
        dlg.title(title)
        dlg.transient(self)
        dlg.grab_set()
        frame = ttk.Frame(dlg, padding=15)
        frame.pack(fill=tk.BOTH, expand=True)

        vars_: Dict[str, tk.StringVar] = {}
        for row, (key, label, default, options) in enumerate(fields):
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky=tk.W, pady=4, padx=(0, 8))
            var = tk.StringVar(value="" if default is None else str(default))
            if options is not None:
                widget = ttk.Combobox(frame, textvariable=var, values=options, state="readonly", width=32)
            else:
                widget = ttk.Entry(frame, textvariable=var, width=35)
            widget.grid(row=row, column=1, sticky=tk.EW, pady=4)
            vars_[key] = var
        frame.columnconfigure(1, weight=1)

        def submit():
            values = {k: v.get().strip() for k, v in vars_.items()}
            try:
                on_submit(values)
            except GreenRootsException as gre:
                messagebox.showerror("Not Allowed", str(gre), parent=dlg)
                return
            except ValueError:
                messagebox.showerror("Invalid Input", "Please enter valid numbers in the numeric fields.", parent=dlg)
                return
            self.refresh_all_views()
            dlg.destroy()

        btns = ttk.Frame(frame)
        btns.grid(row=len(fields), column=0, columnspan=2, pady=(12, 0))
        ttk.Button(btns, text="Save", style="Primary.TButton", command=submit).pack(side=tk.LEFT, padx=4)
        ttk.Button(btns, text="Cancel", command=dlg.destroy).pack(side=tk.LEFT, padx=4)

    def _run_action(self, action, success_title: str, success_msg: str) -> None:
        """Runs an action that may break a business rule and reports the outcome."""
        try:
            action()
        except GreenRootsException as gre:
            messagebox.showerror("Not Allowed", str(gre))
            return
        self.refresh_all_views()
        messagebox.showinfo(success_title, success_msg)

    @staticmethod
    def _selected_value(tree: ttk.Treeview) -> Optional[str]:
        sel = tree.selection()
        return str(tree.item(sel[0])["values"][0]) if sel else None

    # -------------------------------------------------------------
    # TAB 1: SITES & PLOTS
    # -------------------------------------------------------------
    def _build_sites_tab(self):
        pane = ttk.PanedWindow(self.tab_sites, orient=tk.HORIZONTAL)
        pane.pack(fill=tk.BOTH, expand=True)

        left_frame = ttk.LabelFrame(pane, text="Registered Allotment Sites", padding=8)
        right_frame = ttk.LabelFrame(pane, text="Plots at Selected Site", padding=8)
        pane.add(left_frame, weight=1)
        pane.add(right_frame, weight=2)

        # Sites Treeview
        self.sites_tree = ttk.Treeview(
            left_frame,
            columns=("id", "name", "postcode", "plots", "occ"),
            show="headings",
            height=15
        )
        self.sites_tree.heading("id", text="ID")
        self.sites_tree.heading("name", text="Site Name")
        self.sites_tree.heading("postcode", text="Postcode")
        self.sites_tree.heading("plots", text="Total Plots")
        self.sites_tree.heading("occ", text="Occupancy")

        self.sites_tree.column("id", width=65, anchor=tk.CENTER)
        self.sites_tree.column("name", width=150)
        self.sites_tree.column("postcode", width=80, anchor=tk.CENTER)
        self.sites_tree.column("plots", width=70, anchor=tk.CENTER)
        self.sites_tree.column("occ", width=75, anchor=tk.CENTER)

        self.sites_tree.pack(fill=tk.BOTH, expand=True)
        self.sites_tree.bind("<<TreeviewSelect>>", self._on_site_selected)

        site_btns = ttk.Frame(left_frame)
        site_btns.pack(fill=tk.X, pady=(6, 0))
        ttk.Button(site_btns, text="+ Add Site", command=self._add_site).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(site_btns, text="Edit Site", command=self._edit_site).pack(side=tk.LEFT, padx=4)
        ttk.Button(site_btns, text="Remove Site", command=self._remove_site).pack(side=tk.LEFT, padx=4)

        # Plots Treeview
        self.plots_tree = ttk.Treeview(
            right_frame,
            columns=("id", "number", "size", "status", "holder", "rate"),
            show="headings",
            height=15
        )
        self.plots_tree.heading("id", text="Plot ID")
        self.plots_tree.heading("number", text="Number")
        self.plots_tree.heading("size", text="Size (sqm)")
        self.plots_tree.heading("status", text="Status")
        self.plots_tree.heading("holder", text="Current Holder")
        self.plots_tree.heading("rate", text="Rate/sqm")

        self.plots_tree.column("id", width=75, anchor=tk.CENTER)
        self.plots_tree.column("number", width=75, anchor=tk.CENTER)
        self.plots_tree.column("size", width=75, anchor=tk.E)
        self.plots_tree.column("status", width=95, anchor=tk.CENTER)
        self.plots_tree.column("holder", width=100, anchor=tk.CENTER)
        self.plots_tree.column("rate", width=75, anchor=tk.E)

        self.plots_tree.pack(fill=tk.BOTH, expand=True)

        plot_btns = ttk.Frame(right_frame)
        plot_btns.pack(fill=tk.X, pady=(6, 0))
        ttk.Button(plot_btns, text="+ Add Plot", command=self._add_plot).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(plot_btns, text="Edit Plot", command=self._edit_plot).pack(side=tk.LEFT, padx=4)
        ttk.Button(plot_btns, text="Remove Plot", command=self._remove_plot).pack(side=tk.LEFT, padx=4)

    def _on_site_selected(self, event):
        site_id = self._selected_value(self.sites_tree)
        if not site_id:
            return
        self._selected_site_id = site_id
        self._populate_plots_for_site(site_id)

    # ---- site CRUD
    @staticmethod
    def _parse_facilities(raw: str) -> set:
        if not raw.strip():
            return set()
        items = [part.strip() for part in raw.split(",") if part.strip()]
        valid = {f.value: f for f in FacilityType}
        unknown = [item for item in items if item not in valid]
        if unknown:
            raise ValidationError(
                "facilities",
                f"Unknown facility: {', '.join(unknown)}. Valid: {', '.join(valid)}",
            )
        return {valid[item] for item in items}

    def _add_site(self):
        def save(v):
            self.registry_service.add_site(AllotmentSite(
                site_id=v["site_id"], name=v["name"], address=v["address"], postcode=v["postcode"],
                site_manager=v["manager"], manager_phone=v["phone"], manager_email=v["email"],
                facilities=self._parse_facilities(v["facilities"]),
            ))
            self._selected_site_id = v["site_id"]
            self.status_var.set(f"Site {v['site_id']} added.")
        next_no = self.store.sites.count() + 1
        while self.store.sites.exists(f"SITE-{next_no:02d}"):
            next_no += 1
        self._form_dialog("Add Allotment Site", [
            ("site_id", "Site ID:", f"SITE-{next_no:02d}", None),
            ("name", "Site Name:", "", None),
            ("address", "Address:", "", None),
            ("postcode", "Postcode:", "", None),
            ("manager", "Site Manager:", "", None),
            ("phone", "Manager Phone:", "", None),
            ("email", "Manager Email:", "", None),
            ("facilities", "Facilities (comma-sep):", FacilityType.WATER_TAP.value, None),
        ], save)

    def _edit_site(self):
        site_id = self._selected_value(self.sites_tree) or self._selected_site_id
        if not site_id or not self.store.sites.exists(site_id):
            messagebox.showwarning("Select Site", "Please select a site to edit.")
            return
        s = self.store.sites.get(site_id)

        def save(v):
            self.registry_service.update_site(
                site_id, name=v["name"], address=v["address"], postcode=v["postcode"],
                site_manager=v["manager"], manager_phone=v["phone"], manager_email=v["email"],
                facilities=self._parse_facilities(v["facilities"]),
            )
            self.status_var.set(f"Site {site_id} updated.")
        self._form_dialog(f"Edit Site {site_id}", [
            ("name", "Site Name:", s.name, None),
            ("address", "Address:", s.address, None),
            ("postcode", "Postcode:", s.postcode, None),
            ("manager", "Site Manager:", s.site_manager, None),
            ("phone", "Manager Phone:", s.manager_phone, None),
            ("email", "Manager Email:", s.manager_email, None),
            ("facilities", "Facilities (comma-sep):", ", ".join(sorted(f.value for f in s.facilities)), None),
        ], save)

    def _remove_site(self):
        site_id = self._selected_value(self.sites_tree)
        if not site_id:
            messagebox.showwarning("Select Site", "Please select a site to remove.")
            return
        if messagebox.askyesno("Confirm Removal", f"Remove site '{site_id}' and all of its (unoccupied) plots?"):
            if self._selected_site_id == site_id:
                self._selected_site_id = None
            self._run_action(lambda: self.registry_service.remove_site(site_id),
                             "Site Removed", f"Site '{site_id}' has been removed.")

    # ---- plot CRUD
    def _plot_status_options(self) -> List[str]:
        return [st.value for st in PlotStatus if st != PlotStatus.OCCUPIED]

    def _add_plot(self):
        site_id = self._selected_site_id
        if not site_id or not self.store.sites.exists(site_id):
            messagebox.showwarning("Select Site", "Please select the site the new plot belongs to.")
            return

        def save(v):
            self.registry_service.add_plot(Plot(
                plot_id=v["plot_id"], site_id=site_id, plot_number=v["number"],
                size_sqm=float(v["size"]), location_description=v["location"],
                status=PlotStatus(v["status"]), annual_base_rate_per_sqm=float(v["rate"]),
            ))
            self.status_var.set(f"Plot {v['plot_id']} added to {site_id}.")
        self._form_dialog(f"Add Plot to {site_id}", [
            ("plot_id", "Plot ID:", "", None),
            ("number", "Plot Number:", "", None),
            ("size", "Size (sqm):", "", None),
            ("location", "Location in Site:", "", None),
            ("rate", "Rate per sqm (£):", "0.50", None),
            ("status", "Status:", PlotStatus.AVAILABLE.value, self._plot_status_options()),
        ], save)

    def _edit_plot(self):
        plot_id = self._selected_value(self.plots_tree)
        if not plot_id:
            messagebox.showwarning("Select Plot", "Please select a plot to edit.")
            return
        p = self.store.plots.get(plot_id)
        if not p:
            messagebox.showwarning("Plot Not Found", f"Plot '{plot_id}' could not be found.")
            return
        occupied = p.status == PlotStatus.OCCUPIED
        fields = [
            ("number", "Plot Number:", p.plot_number, None),
            ("size", "Size (sqm):", f"{p.size_sqm:g}", None),
            ("location", "Location in Site:", p.location_description, None),
            ("rate", "Rate per sqm (£):", f"{p.annual_base_rate_per_sqm:.2f}", None),
        ]
        if not occupied:
            fields.append(("status", "Status:", p.status.value, self._plot_status_options()))

        def save(v):
            self.registry_service.update_plot(
                plot_id, plot_number=v["number"], size_sqm=float(v["size"]),
                location_description=v["location"], annual_base_rate_per_sqm=float(v["rate"]),
                status=PlotStatus(v["status"]) if "status" in v else None,
            )
            self.status_var.set(f"Plot {plot_id} updated. Changes apply to future charges.")
        self._form_dialog(f"Edit Plot {plot_id}", fields, save)

    def _remove_plot(self):
        plot_id = self._selected_value(self.plots_tree)
        if not plot_id:
            messagebox.showwarning("Select Plot", "Please select a plot to remove.")
            return
        if messagebox.askyesno("Confirm Removal", f"Remove plot '{plot_id}'?"):
            self._run_action(lambda: self.registry_service.remove_plot(plot_id),
                             "Plot Removed", f"Plot '{plot_id}' has been removed.")

    def _populate_plots_for_site(self, site_id: str):
        for item in self.plots_tree.get_children():
            self.plots_tree.delete(item)

        plots = self.store.plots.get_plots_for_site(site_id)
        for p in plots:
            holder_text = p.current_holder_id or "—"
            self.plots_tree.insert(
                "",
                tk.END,
                values=(
                    p.plot_id,
                    p.plot_number,
                    f"{p.size_sqm:.1f}",
                    p.status.value,
                    holder_text,
                    f"£{p.annual_base_rate_per_sqm:.2f}",
                ),
            )

    # -------------------------------------------------------------
    # TAB 2: PLOT HOLDERS
    # -------------------------------------------------------------
    def _build_members_tab(self):
        top_ctrl = ttk.Frame(self.tab_members, padding=(0, 0, 0, 8))
        top_ctrl.pack(fill=tk.X)

        ttk.Label(top_ctrl, text="Search Members:").pack(side=tk.LEFT, padx=(0, 5))
        self.member_search_var = tk.StringVar()
        search_entry = ttk.Entry(top_ctrl, textvariable=self.member_search_var, width=25)
        search_entry.pack(side=tk.LEFT, padx=5)
        search_entry.bind("<KeyRelease>", lambda e: self._filter_members())

        btn_new_member = ttk.Button(
            top_ctrl,
            text="+ Register New Member",
            command=self._show_add_member_dialog
        )
        btn_new_member.pack(side=tk.RIGHT)
        ttk.Button(top_ctrl, text="Remove Member", command=self._remove_member).pack(side=tk.RIGHT, padx=4)
        ttk.Button(top_ctrl, text="Edit Member", command=self._edit_member).pack(side=tk.RIGHT, padx=4)

        self.members_tree = ttk.Treeview(
            self.tab_members,
            columns=("id", "name", "type", "email", "phone", "plots", "discount"),
            show="headings",
            height=16
        )
        self.members_tree.heading("id", text="Holder ID")
        self.members_tree.heading("name", text="Full Name")
        self.members_tree.heading("type", text="Category")
        self.members_tree.heading("email", text="Email Address")
        self.members_tree.heading("phone", text="Phone")
        self.members_tree.heading("plots", text="Allocated Plots")
        self.members_tree.heading("discount", text="Discount")

        self.members_tree.column("id", width=80, anchor=tk.CENTER)
        self.members_tree.column("name", width=160)
        self.members_tree.column("type", width=110, anchor=tk.CENTER)
        self.members_tree.column("email", width=190)
        self.members_tree.column("phone", width=110, anchor=tk.CENTER)
        self.members_tree.column("plots", width=110, anchor=tk.CENTER)
        self.members_tree.column("discount", width=80, anchor=tk.CENTER)

        self.members_tree.pack(fill=tk.BOTH, expand=True)

    def _filter_members(self):
        query = self.member_search_var.get().strip().lower()
        for item in self.members_tree.get_children():
            self.members_tree.delete(item)

        members = self.store.members.get_all()
        for m in members:
            if not query or query in m.full_name.lower() or query in m.email.lower() or query in m.holder_id.lower():
                plots_str = ", ".join(m.allocated_plots) if m.allocated_plots else "None"
                discount_str = f"{int(m.concession_discount_rate * 100)}%"
                self.members_tree.insert(
                    "",
                    tk.END,
                    values=(
                        m.holder_id,
                        m.full_name,
                        m.member_type.value,
                        m.email,
                        m.phone,
                        plots_str,
                        discount_str,
                    ),
                )

    def _show_add_member_dialog(self):
        dlg = tk.Toplevel(self)
        dlg.title("Register New Plot Holder")
        dlg.geometry("450x420")
        dlg.transient(self)
        dlg.grab_set()

        frame = ttk.Frame(dlg, padding=15)
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frame, text="Member Category:").grid(row=0, column=0, sticky=tk.W, pady=4)
        mtype_var = tk.StringVar(value=MemberType.STANDARD.value)
        mtype_combo = ttk.Combobox(
            frame,
            textvariable=mtype_var,
            values=[MemberType.STANDARD.value, MemberType.CONCESSIONARY.value],
            state="readonly"
        )
        mtype_combo.grid(row=0, column=1, sticky=tk.EW, pady=4)

        ttk.Label(frame, text="First Name:").grid(row=1, column=0, sticky=tk.W, pady=4)
        fn_entry = ttk.Entry(frame)
        fn_entry.grid(row=1, column=1, sticky=tk.EW, pady=4)

        ttk.Label(frame, text="Last Name:").grid(row=2, column=0, sticky=tk.W, pady=4)
        ln_entry = ttk.Entry(frame)
        ln_entry.grid(row=2, column=1, sticky=tk.EW, pady=4)

        ttk.Label(frame, text="Email Address:").grid(row=3, column=0, sticky=tk.W, pady=4)
        em_entry = ttk.Entry(frame)
        em_entry.grid(row=3, column=1, sticky=tk.EW, pady=4)

        ttk.Label(frame, text="Phone Number:").grid(row=4, column=0, sticky=tk.W, pady=4)
        ph_entry = ttk.Entry(frame)
        ph_entry.grid(row=4, column=1, sticky=tk.EW, pady=4)

        ttk.Label(frame, text="Residential Address:").grid(row=5, column=0, sticky=tk.W, pady=4)
        ad_entry = ttk.Entry(frame)
        ad_entry.grid(row=5, column=1, sticky=tk.EW, pady=4)

        ttk.Label(frame, text="Concession Type:").grid(row=6, column=0, sticky=tk.W, pady=4)
        conc_var = tk.StringVar(value=ConcessionType.SENIOR.value)
        conc_combo = ttk.Combobox(
            frame,
            textvariable=conc_var,
            values=[c.value for c in ConcessionType if c != ConcessionType.NONE],
            state="readonly"
        )
        conc_combo.grid(row=6, column=1, sticky=tk.EW, pady=4)

        ttk.Label(frame, text="Discount Percentage (%):").grid(row=7, column=0, sticky=tk.W, pady=4)
        disc_entry = ttk.Entry(frame)
        disc_entry.insert(0, "25.0")
        disc_entry.grid(row=7, column=1, sticky=tk.EW, pady=4)

        def on_mtype_change(*args):
            state = tk.NORMAL if mtype_var.get() == MemberType.CONCESSIONARY.value else tk.DISABLED
            conc_combo.configure(state="readonly" if state == tk.NORMAL else tk.DISABLED)
            disc_entry.configure(state=state)

        mtype_var.trace_add("write", on_mtype_change)
        on_mtype_change()

        def submit():
            try:
                hid = self.registry_service.next_member_id()
                fn = fn_entry.get().strip()
                ln = ln_entry.get().strip()
                em = em_entry.get().strip()
                ph = ph_entry.get().strip()
                ad = ad_entry.get().strip()

                if mtype_var.get() == MemberType.CONCESSIONARY.value:
                    conc_val = ConcessionType(conc_var.get())
                    disc_pct = float(disc_entry.get())
                    new_mem = ConcessionaryMember(
                        holder_id=hid,
                        first_name=fn,
                        last_name=ln,
                        email=em,
                        phone=ph,
                        address=ad,
                        concession_type=conc_val,
                        discount_percentage=disc_pct,
                        proof_verified=True,
                    )
                else:
                    new_mem = StandardMember(
                        holder_id=hid,
                        first_name=fn,
                        last_name=ln,
                        email=em,
                        phone=ph,
                        address=ad,
                    )

                self.registry_service.add_member(new_mem)
                self.refresh_all_views()
                messagebox.showinfo("Success", f"Member '{new_mem.full_name}' registered successfully with ID {hid}.", parent=dlg)
                dlg.destroy()
            except Exception as ex:
                messagebox.showerror("Validation Error", str(ex), parent=dlg)

        btn_save = ttk.Button(frame, text="Save Member", command=submit)
        btn_save.grid(row=8, column=0, columnspan=2, pady=15)

    def _edit_member(self):
        holder_id = self._selected_value(self.members_tree)
        if not holder_id:
            messagebox.showwarning("Select Member", "Please select a member to edit.")
            return
        m = self.store.members.get(holder_id)
        if not m:
            messagebox.showwarning("Member Not Found", f"Member '{holder_id}' could not be found.")
            return
        fields = [
            ("first", "First Name:", m.first_name, None),
            ("last", "Last Name:", m.last_name, None),
            ("email", "Email Address:", m.email, None),
            ("phone", "Phone Number:", m.phone, None),
            ("address", "Residential Address:", m.address, None),
        ]
        if isinstance(m, ConcessionaryMember):
            fields.append(("discount", "Discount Percentage (%):", f"{m.discount_percentage:g}", None))

        def save(v):
            self.registry_service.update_member(
                holder_id, first_name=v["first"], last_name=v["last"], email=v["email"],
                phone=v["phone"], address=v["address"],
                discount_percentage=float(v["discount"]) if "discount" in v else None,
            )
            self.status_var.set(f"Member {holder_id} updated.")
        self._form_dialog(f"Edit Member {holder_id}", fields, save)

    def _remove_member(self):
        holder_id = self._selected_value(self.members_tree)
        if not holder_id:
            messagebox.showwarning("Select Member", "Please select a member to remove.")
            return
        if messagebox.askyesno("Confirm Removal", f"Remove member '{holder_id}'?"):
            self._run_action(lambda: self.registry_service.remove_member(holder_id),
                             "Member Removed", f"Member '{holder_id}' has been removed.")

    # -------------------------------------------------------------
    # TAB 3: ALLOCATIONS
    # -------------------------------------------------------------
    def _build_allocations_tab(self):
        top_frame = ttk.LabelFrame(self.tab_allocations, text="New Plot Allocation Workflow", padding=10)
        top_frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(top_frame, text="Select Site:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=4)
        self.alloc_site_var = tk.StringVar()
        self.alloc_site_combo = ttk.Combobox(top_frame, textvariable=self.alloc_site_var, state="readonly", width=30)
        self.alloc_site_combo.grid(row=0, column=1, sticky=tk.W, padx=5, pady=4)
        self.alloc_site_combo.bind("<<ComboboxSelected>>", self._on_alloc_site_changed)

        ttk.Label(top_frame, text="Available Plot:").grid(row=0, column=2, sticky=tk.W, padx=5, pady=4)
        self.alloc_plot_var = tk.StringVar()
        self.alloc_plot_combo = ttk.Combobox(top_frame, textvariable=self.alloc_plot_var, state="readonly", width=25)
        self.alloc_plot_combo.grid(row=0, column=3, sticky=tk.W, padx=5, pady=4)

        ttk.Label(top_frame, text="Registered Member:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=4)
        self.alloc_member_var = tk.StringVar()
        self.alloc_member_combo = ttk.Combobox(top_frame, textvariable=self.alloc_member_var, state="readonly", width=30)
        self.alloc_member_combo.grid(row=1, column=1, sticky=tk.W, padx=5, pady=4)

        btn_allocate = ttk.Button(top_frame, text="Confirm Allocation", command=self._handle_allocate_plot)
        btn_allocate.grid(row=1, column=3, sticky=tk.EW, padx=5, pady=4)

        # Active Allocations Grid
        bottom_frame = ttk.LabelFrame(self.tab_allocations, text="Active Plot Allocations Registry", padding=8)
        bottom_frame.pack(fill=tk.BOTH, expand=True)

        self.alloc_tree = ttk.Treeview(
            bottom_frame,
            columns=("id", "site", "plot", "holder", "start_date", "active"),
            show="headings",
            height=14
        )
        self.alloc_tree.heading("id", text="Alloc ID")
        self.alloc_tree.heading("site", text="Site ID")
        self.alloc_tree.heading("plot", text="Plot ID")
        self.alloc_tree.heading("holder", text="Member ID")
        self.alloc_tree.heading("start_date", text="Start Date")
        self.alloc_tree.heading("active", text="Status")

        self.alloc_tree.column("id", width=90, anchor=tk.CENTER)
        self.alloc_tree.column("site", width=80, anchor=tk.CENTER)
        self.alloc_tree.column("plot", width=80, anchor=tk.CENTER)
        self.alloc_tree.column("holder", width=80, anchor=tk.CENTER)
        self.alloc_tree.column("start_date", width=100, anchor=tk.CENTER)
        self.alloc_tree.column("active", width=90, anchor=tk.CENTER)

        self.alloc_tree.pack(fill=tk.BOTH, expand=True, side=tk.LEFT)

        side_btns = ttk.Frame(bottom_frame)
        side_btns.pack(side=tk.RIGHT, fill=tk.Y, padx=10, pady=10)
        ttk.Button(side_btns, text="Release Plot\n(Deallocate)", command=self._handle_release_plot).pack(fill=tk.X)
        ttk.Button(side_btns, text="Transfer to\nAnother Member", command=self._handle_transfer_plot).pack(fill=tk.X, pady=(8, 0))

    def _on_alloc_site_changed(self, event):
        val = self.alloc_site_var.get()
        if not val:
            return
        site_id = val.split(" - ")[0]
        avail_plots = self.store.plots.get_available_plots_for_site(site_id)
        plot_options = [f"{p.plot_id} - {p.plot_number} ({p.size_sqm:.0f} sqm)" for p in avail_plots]
        self.alloc_plot_combo.configure(values=plot_options)
        if plot_options:
            self.alloc_plot_combo.current(0)
        else:
            self.alloc_plot_var.set("")

    def _handle_allocate_plot(self):
        try:
            site_raw = self.alloc_site_var.get()
            plot_raw = self.alloc_plot_var.get()
            mem_raw = self.alloc_member_var.get()

            if not site_raw or not plot_raw or not mem_raw:
                messagebox.showwarning("Incomplete Selection", "Please select Site, Plot, and Member.")
                return

            site_id = site_raw.split(" - ")[0]
            plot_id = plot_raw.split(" - ")[0]
            holder_id = mem_raw.split(" - ")[0]

            alloc, invoice = self.allocation_service.allocate_plot(
                site_id=site_id,
                plot_id=plot_id,
                holder_id=holder_id,
                notes="Allocated via GreenRoots Desktop Administration UI",
            )
            self.refresh_all_views()
            inv_msg = f"\nInvoice #{invoice.invoice_id} generated for £{invoice.total_due:.2f}." if invoice else ""
            messagebox.showinfo("Allocation Successful", f"Plot {plot_id} successfully allocated to {holder_id}.{inv_msg}")
        except GreenRootsException as gre:
            messagebox.showerror("Allocation Policy Error", str(gre))
        except Exception as ex:
            messagebox.showerror("Unexpected Error", str(ex))

    def _handle_release_plot(self):
        sel = self.alloc_tree.selection()
        if not sel:
            messagebox.showwarning("Select Allocation", "Please select an active allocation from the list.")
            return
        alloc_id = self.alloc_tree.item(sel[0])["values"][0]
        if messagebox.askyesno("Confirm Deallocation", f"Are you sure you wish to release plot allocation '{alloc_id}'?"):
            try:
                self.allocation_service.release_plot(alloc_id, reason="Released via Admin Interface")
                self.refresh_all_views()
                messagebox.showinfo("Released", f"Allocation '{alloc_id}' successfully terminated and plot marked Available.")
            except Exception as ex:
                messagebox.showerror("Error", str(ex))

    def _handle_transfer_plot(self):
        alloc_id = self._selected_value(self.alloc_tree)
        if not alloc_id:
            messagebox.showwarning("Select Allocation", "Please select an active allocation to transfer.")
            return
        alloc = self.store.allocations.get(alloc_id)
        if not alloc or not alloc.is_active:
            messagebox.showwarning("Not Active", "Only active allocations can be transferred.")
            return
        options = [f"{m.holder_id} - {m.full_name}" for m in self.store.members.get_all()
                   if m.holder_id != alloc.holder_id]
        if not options:
            messagebox.showwarning("No Other Members", "Register at least one other member before transferring an allocation.")
            return

        def save(v):
            new_id = v["member"].split(" - ")[0]
            _, invoice = self.allocation_service.transfer_allocation(alloc_id, new_id)
            msg = f" New invoice {invoice.invoice_id}: £{invoice.total_due:.2f}." if invoice else ""
            self.status_var.set(f"Plot {alloc.plot_id} transferred to {new_id}.{msg}")
        self._form_dialog(f"Transfer Plot {alloc.plot_id} (from {alloc.holder_id})",
                          [("member", "New Member:", options[0], options)], save)

    # -------------------------------------------------------------
    # TAB 4: BILLING & PAYMENTS
    # -------------------------------------------------------------
    def _build_finance_tab(self):
        top_ctrl = ttk.Frame(self.tab_finance, padding=(0, 0, 0, 8))
        top_ctrl.pack(fill=tk.X)

        btn_record_pmt = ttk.Button(
            top_ctrl,
            text="+ Record Payment / Instalment",
            style="Primary.TButton",
            command=self._show_payment_dialog
        )
        btn_record_pmt.pack(side=tk.LEFT, padx=(0, 10))

        btn_view_receipt = ttk.Button(
            top_ctrl,
            text="View Receipt Voucher",
            command=self._show_receipt_viewer
        )
        btn_view_receipt.pack(side=tk.LEFT)

        self.invoice_tree = ttk.Treeview(
            self.tab_finance,
            columns=("id", "site", "plot", "holder", "base", "fac", "disc", "total", "paid", "balance", "status"),
            show="headings",
            height=16
        )
        self.invoice_tree.heading("id", text="Invoice ID")
        self.invoice_tree.heading("site", text="Site")
        self.invoice_tree.heading("plot", text="Plot")
        self.invoice_tree.heading("holder", text="Member")
        self.invoice_tree.heading("base", text="Base (£)")
        self.invoice_tree.heading("fac", text="Fac (£)")
        self.invoice_tree.heading("disc", text="Disc (£)")
        self.invoice_tree.heading("total", text="Total (£)")
        self.invoice_tree.heading("paid", text="Paid (£)")
        self.invoice_tree.heading("balance", text="Balance (£)")
        self.invoice_tree.heading("status", text="Status")

        for col, w in [
            ("id", 80), ("site", 70), ("plot", 70), ("holder", 75),
            ("base", 65), ("fac", 60), ("disc", 65), ("total", 70),
            ("paid", 70), ("balance", 75), ("status", 90)
        ]:
            self.invoice_tree.column(col, width=w, anchor=tk.CENTER if col in ("id", "site", "plot", "holder", "status") else tk.E)

        self.invoice_tree.pack(fill=tk.BOTH, expand=True)

    def _show_payment_dialog(self):
        sel = self.invoice_tree.selection()
        if not sel:
            messagebox.showwarning("Select Invoice", "Please highlight an invoice in the table to record a payment.")
            return

        inv_id = self.invoice_tree.item(sel[0])["values"][0]
        inv = self.store.invoices.get(inv_id)
        if not inv or inv.outstanding_balance == 0:
            messagebox.showinfo("Paid in Full", f"Invoice {inv_id} is already settled in full.")
            return

        dlg = tk.Toplevel(self)
        dlg.title(f"Record Payment for Invoice {inv_id}")
        dlg.geometry("420x360")
        dlg.transient(self)
        dlg.grab_set()

        frame = ttk.Frame(dlg, padding=15)
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frame, text=f"Invoice ID: {inv.invoice_id}").grid(row=0, column=0, columnspan=2, sticky=tk.W, pady=2)
        ttk.Label(frame, text=f"Total Due: £{inv.total_due:.2f} | Arrears: £{inv.outstanding_balance:.2f}").grid(row=1, column=0, columnspan=2, sticky=tk.W, pady=2)

        ttk.Label(frame, text="Payment Amount (£):").grid(row=2, column=0, sticky=tk.W, pady=6)
        amt_entry = ttk.Entry(frame)
        amt_entry.insert(0, f"{inv.outstanding_balance:.2f}")
        amt_entry.grid(row=2, column=1, sticky=tk.EW, pady=6)

        ttk.Label(frame, text="Payment Arrangement:").grid(row=3, column=0, sticky=tk.W, pady=6)
        ptype_var = tk.StringVar(value=PaymentType.ONE_OFF.value)
        ptype_combo = ttk.Combobox(frame, textvariable=ptype_var, values=[PaymentType.ONE_OFF.value, PaymentType.INSTALMENT.value], state="readonly")
        ptype_combo.grid(row=3, column=1, sticky=tk.EW, pady=6)

        ttk.Label(frame, text="Payment Method:").grid(row=4, column=0, sticky=tk.W, pady=6)
        pmeth_var = tk.StringVar(value=PaymentMethod.DEBIT_CARD.value)
        pmeth_combo = ttk.Combobox(frame, textvariable=pmeth_var, values=[m.value for m in PaymentMethod], state="readonly")
        pmeth_combo.grid(row=4, column=1, sticky=tk.EW, pady=6)

        def process():
            try:
                amt = float(amt_entry.get())
                pmt, receipt = self.finance_service.record_payment(
                    invoice_id=inv.invoice_id,
                    amount=amt,
                    payment_method=PaymentMethod(pmeth_var.get()),
                    payment_type=PaymentType(ptype_var.get()),
                    notes="Simulated payment settlement via GUI"
                )
                self.refresh_all_views()
                dlg.destroy()
                self._display_receipt_popup(receipt)
            except GreenRootsException as gre:
                messagebox.showerror("Financial Rule Violation", str(gre))
            except Exception as ex:
                messagebox.showerror("Error", str(ex))

        btn_confirm = ttk.Button(frame, text="Authorize & Post Payment", command=process)
        btn_confirm.grid(row=5, column=0, columnspan=2, pady=15)

    def _display_receipt_popup(self, receipt):
        self._display_receipt_history_popup([receipt], title="Official Payment Confirmation Receipt")

    def _display_receipt_history_popup(self, receipts, title: str = "Receipt History & Vouchers"):
        pop = tk.Toplevel(self)
        pop.title(title)
        pop.geometry("580x500")
        pop.transient(self)

        txt = scrolledtext.ScrolledText(pop, wrap=tk.WORD, font=("Courier New", 9))

        def show_receipt(idx: int):
            txt.configure(state=tk.NORMAL)
            txt.delete("1.0", tk.END)
            txt.insert(tk.END, receipts[idx].generate_printable_receipt())
            txt.configure(state=tk.DISABLED)

        if len(receipts) > 1:
            sel_bar = ttk.Frame(pop, padding=(10, 10, 10, 0))
            sel_bar.pack(fill=tk.X)
            ttk.Label(sel_bar, text=f"Select Receipt ({len(receipts)} total):").pack(side=tk.LEFT, padx=(0, 8))
            options = [
                f"{i + 1}. {r.receipt_id} | {r.timestamp} | £{r.amount_paid:.2f} | {r.payment_method}"
                for i, r in enumerate(receipts)
            ]
            sel_var = tk.StringVar(value=options[-1])
            combo = ttk.Combobox(sel_bar, textvariable=sel_var, values=options, state="readonly", width=52)
            combo.pack(side=tk.LEFT, fill=tk.X, expand=True)
            combo.bind("<<ComboboxSelected>>", lambda _e: show_receipt(combo.current()))

        txt.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        show_receipt(len(receipts) - 1)

    def _show_receipt_viewer(self):
        inv_id = self._selected_value(self.invoice_tree)
        if inv_id:
            try:
                inv_receipts = self.finance_service.get_receipts_for_invoice(inv_id)
            except GreenRootsException as gre:
                messagebox.showerror("Receipt Error", str(gre))
                return
            if not inv_receipts:
                messagebox.showinfo("No Receipts", f"No payment receipts recorded for invoice {inv_id} yet.")
                return
            self._display_receipt_history_popup(inv_receipts, title=f"Receipts for Invoice {inv_id}")
            return
        receipts = self.finance_service.get_all_receipts()
        if not receipts:
            messagebox.showinfo("No Receipts", "No payment receipts generated in this session yet.")
            return
        self._display_receipt_history_popup(receipts, title="All Session Payment Receipts")

    # -------------------------------------------------------------
    # TAB 5: ANNOUNCEMENTS
    # -------------------------------------------------------------
    def _build_announcements_tab(self):
        top_frame = ttk.LabelFrame(self.tab_announcements, text="Publish New Notice / Bulletin", padding=10)
        top_frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(top_frame, text="Title:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=4)
        self.ann_title_entry = ttk.Entry(top_frame, width=35)
        self.ann_title_entry.grid(row=0, column=1, sticky=tk.W, padx=5, pady=4)

        ttk.Label(top_frame, text="Category:").grid(row=0, column=2, sticky=tk.W, padx=5, pady=4)
        self.ann_cat_var = tk.StringVar(value=AnnouncementCategory.MAINTENANCE.value)
        self.ann_cat_combo = ttk.Combobox(
            top_frame,
            textvariable=self.ann_cat_var,
            values=[c.value for c in AnnouncementCategory],
            state="readonly",
            width=25
        )
        self.ann_cat_combo.grid(row=0, column=3, sticky=tk.W, padx=5, pady=4)

        ttk.Label(top_frame, text="Description:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=4)
        self.ann_desc_entry = ttk.Entry(top_frame, width=35)
        self.ann_desc_entry.grid(row=1, column=1, sticky=tk.W, padx=5, pady=4)

        ttk.Label(top_frame, text="Target Site:").grid(row=1, column=2, sticky=tk.W, padx=5, pady=4)
        self.ann_site_var = tk.StringVar(value="All Sites")
        self.ann_site_combo = ttk.Combobox(top_frame, textvariable=self.ann_site_var, state="readonly", width=25)
        self.ann_site_combo.grid(row=1, column=3, sticky=tk.W, padx=5, pady=4)

        btn_pub = ttk.Button(top_frame, text="Publish Announcement", command=self._handle_publish_announcement)
        btn_pub.grid(row=2, column=3, sticky=tk.EW, padx=5, pady=4)

        # Announcements list
        bottom_frame = ttk.LabelFrame(self.tab_announcements, text="Current Site Announcements Board", padding=8)
        bottom_frame.pack(fill=tk.BOTH, expand=True)

        self.ann_tree = ttk.Treeview(
            bottom_frame,
            columns=("id", "date", "cat", "target", "title", "desc"),
            show="headings",
            height=14
        )
        self.ann_tree.heading("id", text="ID")
        self.ann_tree.heading("date", text="Date Published")
        self.ann_tree.heading("cat", text="Category")
        self.ann_tree.heading("target", text="Target Site")
        self.ann_tree.heading("title", text="Title")
        self.ann_tree.heading("desc", text="Content")

        self.ann_tree.column("id", width=80, anchor=tk.CENTER)
        self.ann_tree.column("date", width=120, anchor=tk.CENTER)
        self.ann_tree.column("cat", width=130, anchor=tk.CENTER)
        self.ann_tree.column("target", width=90, anchor=tk.CENTER)
        self.ann_tree.column("title", width=180)
        self.ann_tree.column("desc", width=300)

        self.ann_tree.pack(fill=tk.BOTH, expand=True)

        ann_btns = ttk.Frame(bottom_frame)
        ann_btns.pack(fill=tk.X, pady=(6, 0))
        ttk.Button(ann_btns, text="Edit Notice", command=self._edit_announcement).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(ann_btns, text="Remove Notice", command=self._remove_announcement).pack(side=tk.LEFT)

    @staticmethod
    def _parse_announcement_site(target: str) -> Optional[str]:
        return None if not target or target == "All Sites" else target.split(" - ")[0]

    def _handle_publish_announcement(self):
        title = self.ann_title_entry.get().strip()
        desc = self.ann_desc_entry.get().strip()
        cat = AnnouncementCategory(self.ann_cat_var.get())

        if not title:
            messagebox.showwarning("Missing Title", "Please enter an announcement title.")
            return

        site_id = self._parse_announcement_site(self.ann_site_var.get())
        try:
            self.announcement_service.publish_announcement(
                title=title,
                description=desc,
                category=cat,
                site_id=site_id,
                author="Executive Site Committee"
            )
        except GreenRootsException as gre:
            messagebox.showerror("Announcement Error", str(gre))
            return
        self.ann_title_entry.delete(0, tk.END)
        self.ann_desc_entry.delete(0, tk.END)
        self.refresh_all_views()
        messagebox.showinfo("Published", "Notice disseminated to registered subscribers.")

    def _edit_announcement(self):
        ann_id = self._selected_value(self.ann_tree)
        if not ann_id or not self.store.announcements.exists(ann_id):
            messagebox.showwarning("Select Notice", "Please select a notice to edit.")
            return
        ann = self.store.announcements.get(ann_id)
        site_opts = ["All Sites"] + [f"{s.site_id} - {s.name}" for s in self.store.sites.get_all()]
        current_target = "All Sites"
        if ann.site_id:
            match = next((opt for opt in site_opts if opt.startswith(f"{ann.site_id} - ")), ann.site_id)
            current_target = match

        def save(v):
            self.announcement_service.update_announcement(
                ann_id,
                title=v["title"],
                description=v["description"],
                category=AnnouncementCategory(v["category"]),
                site_id=self._parse_announcement_site(v["target"]),
            )
            self.status_var.set(f"Notice {ann_id} updated.")

        self._form_dialog(f"Edit Notice {ann_id}", [
            ("title", "Title:", ann.title, None),
            ("description", "Description:", ann.description, None),
            ("category", "Category:", ann.category.value, [c.value for c in AnnouncementCategory]),
            ("target", "Target Site:", current_target, site_opts),
        ], save)

    def _remove_announcement(self):
        ann_id = self._selected_value(self.ann_tree)
        if not ann_id:
            messagebox.showwarning("Select Notice", "Please select a notice to remove.")
            return
        if messagebox.askyesno("Confirm Removal", f"Remove notice '{ann_id}' from the bulletin board?"):
            self._run_action(lambda: self.announcement_service.remove_announcement(ann_id),
                             "Notice Removed", f"Notice '{ann_id}' has been removed.")

    # -------------------------------------------------------------
    # TAB 6: REPORTS & VISUAL ANALYTICS
    # -------------------------------------------------------------
    def _build_reports_tab(self):
        btn_refresh_charts = ttk.Button(self.tab_reports, text="Refresh Visual Analytics", command=self._render_charts)
        btn_refresh_charts.pack(anchor=tk.E, pady=(0, 6))

        self.chart_container = ttk.Frame(self.tab_reports)
        self.chart_container.pack(fill=tk.BOTH, expand=True)
        self.canvas1 = None
        self.canvas2 = None

    def _render_charts(self):
        # Clear existing canvases
        for child in self.chart_container.winfo_children():
            child.destroy()

        if not MATPLOTLIB_AVAILABLE:
            banner = ttk.Label(
                self.chart_container,
                text="[INFO] Matplotlib library is not currently installed in this environment.\n"
                     "Install with 'pip install matplotlib' to view embedded GUI charts.\n"
                     "All operational and financial summary metrics are active in the Status Bar and Sites tab.",
                font=("Segoe UI", 10, "italic"),
                justify=tk.CENTER
            )
            banner.pack(expand=True, pady=40)
            return

        fig1 = self.report_service.create_occupancy_chart()
        self.canvas1 = FigureCanvasTkAgg(fig1, master=self.chart_container)
        self.canvas1.draw()
        self.canvas1.get_tk_widget().pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)

        fig2 = self.report_service.create_financial_chart()
        self.canvas2 = FigureCanvasTkAgg(fig2, master=self.chart_container)
        self.canvas2.draw()
        self.canvas2.get_tk_widget().pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5)

    # -------------------------------------------------------------
    # TAB 7: DATA MANAGEMENT (EXPORT / IMPORT)
    # -------------------------------------------------------------
    def _build_data_tab(self):
        frame = ttk.LabelFrame(self.tab_data, text="User-Initiated In-Memory Backup & CSV Operations", padding=15)
        frame.pack(fill=tk.BOTH, expand=True)

        desc = (
            "In strict compliance with module requirements, application data resides solely\n"
            "in Python memory structures. You may initiate on-demand JSON snapshots and CSV exports below."
        )
        ttk.Label(frame, text=desc, font=("Segoe UI", 9, "italic")).pack(anchor=tk.W, pady=(0, 15))

        btn_box = ttk.Frame(frame)
        btn_box.pack(anchor=tk.W)

        ttk.Button(btn_box, text="Export JSON System Snapshot", command=self._export_json).grid(row=0, column=0, padx=5, pady=5)
        ttk.Button(btn_box, text="Import JSON System Snapshot", command=self._import_json).grid(row=0, column=1, padx=5, pady=5)
        ttk.Button(btn_box, text="Export Plots Roster (CSV)", command=self._export_plots_csv).grid(row=1, column=0, padx=5, pady=5)
        ttk.Button(btn_box, text="Export Members Roster (CSV)", command=self._export_members_csv).grid(row=1, column=1, padx=5, pady=5)

        self.data_log = scrolledtext.ScrolledText(frame, height=12, wrap=tk.WORD, font=("Segoe UI", 9))
        self.data_log.pack(fill=tk.BOTH, expand=True, pady=15)

    def _export_json(self):
        fpath = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON Files", "*.json")])
        if fpath:
            try:
                stats = self.persistence_service.export_all_to_json(fpath)
                self.data_log.insert(tk.END, f"[SUCCESS] Exported JSON snapshot to {fpath}: {stats}\n")
            except OSError as exc:
                messagebox.showerror("Export Failed", f"Could not export JSON snapshot: {exc}")

    def _import_json(self):
        fpath = filedialog.askopenfilename(filetypes=[("JSON Files", "*.json")])
        if fpath:
            if messagebox.askyesno("Confirm Restore", "Importing will replace current in-memory entities. Proceed?"):
                try:
                    stats = self.persistence_service.import_all_from_json(fpath, clear_existing=True)
                    self.refresh_all_views()
                    self.data_log.insert(tk.END, f"[SUCCESS] Restored in-memory store from {fpath}: {stats}\n")
                except Exception as exc:
                    messagebox.showerror("Import Failed", f"Could not restore JSON snapshot: {exc}")

    def _export_plots_csv(self):
        fpath = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV Files", "*.csv")])
        if fpath:
            try:
                cnt = self.persistence_service.export_plots_to_csv(fpath)
                self.data_log.insert(tk.END, f"[SUCCESS] Exported {cnt} plot records to CSV: {fpath}\n")
            except OSError as exc:
                messagebox.showerror("Export Failed", f"Could not export plots CSV: {exc}")

    def _export_members_csv(self):
        fpath = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV Files", "*.csv")])
        if fpath:
            try:
                cnt = self.persistence_service.export_members_to_csv(fpath)
                self.data_log.insert(tk.END, f"[SUCCESS] Exported {cnt} member records to CSV: {fpath}\n")
            except OSError as exc:
                messagebox.showerror("Export Failed", f"Could not export members CSV: {exc}")

    # -------------------------------------------------------------
    # GLOBAL REFRESH ROUTINE
    # -------------------------------------------------------------
    def refresh_all_views(self):
        # Refresh Sites
        for item in self.sites_tree.get_children():
            self.sites_tree.delete(item)

        sites = self.store.sites.get_all()
        for s in sites:
            self.sites_tree.insert(
                "",
                tk.END,
                values=(
                    s.site_id,
                    s.name,
                    s.postcode,
                    s.total_plots,
                    f"{s.occupancy_rate_percentage:.0f}%",
                ),
            )
        site_ids = [s.site_id for s in sites]
        if self._selected_site_id not in site_ids:
            self._selected_site_id = site_ids[0] if site_ids else None
        for item in self.sites_tree.get_children():
            if str(self.sites_tree.item(item)["values"][0]) == self._selected_site_id:
                self.sites_tree.selection_set(item)
        if self._selected_site_id:
            self._populate_plots_for_site(self._selected_site_id)
        else:
            for item in self.plots_tree.get_children():
                self.plots_tree.delete(item)

        # Refresh Members
        self._filter_members()

        # Refresh Allocations
        for item in self.alloc_tree.get_children():
            self.alloc_tree.delete(item)

        for a in self.store.allocations.get_all():
            self.alloc_tree.insert(
                "",
                tk.END,
                values=(
                    a.allocation_id,
                    a.site_id,
                    a.plot_id,
                    a.holder_id,
                    a.start_date,
                    "Active" if a.is_active else "Terminated",
                ),
            )

        # Update Combo Boxes
        site_opts = [f"{s.site_id} - {s.name}" for s in sites]
        self.alloc_site_combo.configure(values=site_opts)
        if site_opts:
            self.alloc_site_combo.current(0)
            self._on_alloc_site_changed(None)

        prev_target = self.ann_site_var.get()
        ann_opts = ["All Sites"] + site_opts
        self.ann_site_combo.configure(values=ann_opts)
        if prev_target not in ann_opts:
            self.ann_site_var.set("All Sites")

        mem_opts = [f"{m.holder_id} - {m.full_name} ({m.member_type.value})" for m in self.store.members.get_all()]
        self.alloc_member_combo.configure(values=mem_opts)
        if mem_opts:
            self.alloc_member_combo.current(0)

        # Refresh Invoices
        for item in self.invoice_tree.get_children():
            self.invoice_tree.delete(item)

        for inv in self.store.invoices.get_all():
            self.invoice_tree.insert(
                "",
                tk.END,
                values=(
                    inv.invoice_id,
                    inv.site_id,
                    inv.plot_id,
                    inv.holder_id,
                    f"{inv.base_charge:.2f}",
                    f"{inv.facility_charge:.2f}",
                    f"{inv.concession_discount:.2f}",
                    f"{inv.total_due:.2f}",
                    f"{inv.amount_paid:.2f}",
                    f"{inv.outstanding_balance:.2f}",
                    inv.status.value,
                ),
            )

        # Refresh Announcements
        for item in self.ann_tree.get_children():
            self.ann_tree.delete(item)

        for ann in self.store.announcements.get_all():
            target_str = ann.site_id or "All Sites"
            self.ann_tree.insert(
                "",
                tk.END,
                values=(
                    ann.announcement_id,
                    ann.published_date,
                    ann.category.value,
                    target_str,
                    ann.title,
                    ann.description,
                ),
            )

        # Re-render charts
        self._render_charts()

        # Update status
        overview = self.report_service.get_network_overview()
        self.status_var.set(
            f"Active Sites: {overview['total_sites']} | Plots: {overview['total_plots']} "
            f"({overview['occupied_plots']} Occupied, {overview['available_plots']} Avail) | "
            f"Occupancy: {overview['occupancy_rate_percentage']}% | "
            f"Collected: £{overview['total_collected']:,.2f} | Arrears: £{overview['total_arrears']:,.2f}"
        )
