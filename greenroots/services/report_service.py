"""GreenRoots Community Allotment Management System
Reporting and Visual Analytics Service (Matplotlib Integration)
"""

from typing import Dict, Any, List
try:
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib.figure import Figure
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False
    Figure = Any

from greenroots.repository.in_memory_repo import GreenRootsDataStore
from greenroots.core.enums import PlotStatus


class ReportService:
    """Aggregates operational metrics and constructs analytical visualisations."""

    def __init__(self, data_store: GreenRootsDataStore):
        self._store = data_store

    def get_network_overview(self) -> Dict[str, Any]:
        """Provides high-level KPI metrics across the association."""
        sites = self._store.sites.get_all()
        plots = self._store.plots.get_all()
        members = self._store.members.get_all()
        allocations = self._store.allocations.filter(lambda a: a.is_active)
        invoices = self._store.invoices.get_all()

        total_plots = len(plots)
        occupied_plots = sum(1 for p in plots if p.status == PlotStatus.OCCUPIED)
        available_plots = sum(1 for p in plots if p.status == PlotStatus.AVAILABLE)
        maintenance_plots = sum(1 for p in plots if p.status == PlotStatus.UNDER_MAINTENANCE)

        occupancy_rate = (occupied_plots / total_plots * 100.0) if total_plots > 0 else 0.0

        total_billed = sum(i.total_due for i in invoices)
        total_collected = sum(i.amount_paid for i in invoices)
        total_arrears = sum(i.outstanding_balance for i in invoices)

        return {
            "total_sites": len(sites),
            "total_plots": total_plots,
            "occupied_plots": occupied_plots,
            "available_plots": available_plots,
            "maintenance_plots": maintenance_plots,
            "occupancy_rate_percentage": round(occupancy_rate, 1),
            "total_registered_members": len(members),
            "active_allocations": len(allocations),
            "total_billed": round(total_billed, 2),
            "total_collected": round(total_collected, 2),
            "total_arrears": round(total_arrears, 2),
        }

    def get_site_summary_table(self) -> List[Dict[str, Any]]:
        """Returns detailed row-by-row site metrics."""
        summary = []
        for site in self._store.sites.get_all():
            site_plots = self._store.plots.get_plots_for_site(site.site_id)
            total = len(site_plots)
            occ = sum(1 for p in site_plots if p.status == PlotStatus.OCCUPIED)
            avail = sum(1 for p in site_plots if p.status == PlotStatus.AVAILABLE)

            invoices = self._store.invoices.filter(lambda i: i.site_id == site.site_id)
            billed = sum(i.total_due for i in invoices)
            collected = sum(i.amount_paid for i in invoices)
            arrears = sum(i.outstanding_balance for i in invoices)

            summary.append({
                "site_id": site.site_id,
                "name": site.name,
                "postcode": site.postcode,
                "manager": site.site_manager,
                "total_plots": total,
                "occupied": occ,
                "available": avail,
                "occupancy_pct": round((occ / total * 100.0) if total > 0 else 0.0, 1),
                "billed": round(billed, 2),
                "collected": round(collected, 2),
                "arrears": round(arrears, 2),
            })
        return summary

    def create_occupancy_chart(self) -> Figure:
        """Constructs a grouped bar chart visualizing plot availability by site."""
        sites = self._store.sites.get_all()
        fig = Figure(figsize=(6.5, 3.8), dpi=100)
        ax = fig.add_subplot(111)

        if not sites:
            ax.text(0.5, 0.5, "No Site Data Available", ha="center", va="center")
            return fig

        site_names = [s.name[:14] + ".." if len(s.name) > 14 else s.name for s in sites]
        occupied = [s.occupied_plots_count for s in sites]
        available = [s.available_plots_count for s in sites]

        x = range(len(sites))
        width = 0.35

        ax.bar([i - width/2 for i in x], occupied, width, label="Occupied", color="#2e7d32")
        ax.bar([i + width/2 for i in x], available, width, label="Available", color="#81c784")

        ax.set_ylabel("Number of Plots", fontsize=9)
        ax.set_title("Plot Occupancy Breakdown by Allotment Site", fontsize=11, fontweight="bold", pad=10)
        ax.set_xticks(list(x))
        ax.set_xticklabels(site_names, rotation=15, ha="right", fontsize=8)
        ax.legend(fontsize=8)
        ax.grid(axis="y", linestyle="--", alpha=0.5)
        fig.tight_layout()
        return fig

    def create_financial_chart(self) -> Figure:
        """Constructs a financial doughnut chart illustrating revenue collection vs arrears."""
        fig = Figure(figsize=(6.5, 3.8), dpi=100)
        ax = fig.add_subplot(111)

        summary = self.get_network_overview()
        collected = summary["total_collected"]
        arrears = summary["total_arrears"]

        if collected == 0 and arrears == 0:
            ax.text(0.5, 0.5, "No Billing Data Recorded", ha="center", va="center")
            return fig

        labels = [f"Collected (£{collected:,.2f})", f"Arrears (£{arrears:,.2f})"]
        sizes = [collected, arrears]
        colors = ["#388e3c", "#d32f2f"]

        wedges, texts, autotexts = ax.pie(
            sizes,
            autopct="%1.1f%%",
            startangle=90,
            colors=colors,
            wedgeprops={"edgecolor": "white", "linewidth": 2, "width": 0.45},
            pctdistance=0.77,
        )
        for at in autotexts:
            at.set_fontsize(8)
            at.set_color("white")
            at.set_fontweight("bold")

        ax.legend(
            wedges,
            labels,
            loc="upper center",
            bbox_to_anchor=(0.5, -0.02),
            ncol=2,
            frameon=False,
            fontsize=8,
        )
        ax.set_title("Fees Collected vs Outstanding Arrears", fontsize=11, fontweight="bold", pad=10)
        fig.tight_layout()
        return fig
