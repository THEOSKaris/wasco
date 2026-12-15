"""WASCO customizations for the ERPNext Budget controller."""

import frappe
from frappe import _
from frappe.utils import flt, getdate


class WascoBudget:
    """Mixin applied ahead of ERPNext's Budget controller."""

    def validate(self):
        if self.get("custom_budget_override"):
            self.validate_override()
        else:
            super().validate()
        self.apply_balance_budget()

    def validate_override(self):
        """Validate a company-level budget and bypass dimension enforcement."""
        # ERPNext v16: budget_against is a mandatory Select (Cost Center / Project).
        # Keep a valid value so Frappe's mandatory check passes; cost_center/project
        # stay empty to mark this record as a company-level (dimension-less) budget.
        self.budget_against = "Cost Center"
        self.cost_center = None
        self.project = None
        # A company-level budget has no dimension: keep Frappe's mandatory check
        # from blocking the save even if a site marks cost_center as mandatory.
        self.flags.ignore_mandatory = True

        budget_amount = flt(self.get("budget_amount"))
        if budget_amount <= 0:
            frappe.throw(_("Budget Amount must be greater than 0."))

        account = self.get("account")
        if not account:
            frappe.throw(_("Account is required for a company-level Budget."))

        company = self.get("company")
        if not frappe.db.exists(
            "Account", {"name": account, "company": company, "is_group": 0}
        ):
            frappe.throw(
                _("Account {0} does not exist, is a group, or does not belong to company {1}.").format(
                    frappe.bold(account), frappe.bold(company or "")
                )
            )

        self._set_fiscal_year_and_period()
        fiscal_year_field = frappe.get_meta("Budget").get_field("fiscal_year")
        if fiscal_year_field and not self.get("fiscal_year"):
            frappe.throw(_("Fiscal Year is required for a company-level Budget."))
        self._check_duplicate_budget(account)

    def _set_fiscal_year_and_period(self):
        """Set fiscal year and budget period for ERPNext v16 (from/to fiscal year)."""
        meta = frappe.get_meta("Budget")
        from_field = meta.get_field("from_fiscal_year")
        to_field = meta.get_field("to_fiscal_year")

        if not (from_field and to_field):
            fiscal_year_field = meta.get_field("fiscal_year")
            if fiscal_year_field:
                fiscal_year = self.get("fiscal_year")
                if not fiscal_year:
                    fiscal_year = self._find_fiscal_year(
                        self.get("budget_start_date"), self.get("budget_end_date")
                    )
                if fiscal_year:
                    self.fiscal_year = fiscal_year
            return

        from_fiscal_year = self.get("from_fiscal_year")
        to_fiscal_year = self.get("to_fiscal_year")

        if not (from_fiscal_year and to_fiscal_year):
            fy_filters = {"disabled": 0}
            if frappe.get_meta("Fiscal Year").get_field("company"):
                fy_filters["company"] = self.get("company")
            fiscal_years = frappe.get_all(
                "Fiscal Year",
                filters=fy_filters,
                fields=["name", "year_start_date", "year_end_date"],
                order_by="year_start_date desc",
            )
            if fiscal_years:
                if not from_fiscal_year:
                    from_fiscal_year = fiscal_years[0].get("name")
                if not to_fiscal_year:
                    to_fiscal_year = fiscal_years[-1].get("name")

        if from_fiscal_year:
            self.from_fiscal_year = from_fiscal_year
        if to_fiscal_year:
            self.to_fiscal_year = to_fiscal_year

        if from_fiscal_year and frappe.db.exists("Fiscal Year", from_fiscal_year):
            fiscal = frappe.get_doc("Fiscal Year", from_fiscal_year)
            self.budget_start_date = getattr(fiscal, "year_start_date", None) or getattr(fiscal, "start_date", None)
        if to_fiscal_year and frappe.db.exists("Fiscal Year", to_fiscal_year):
            fiscal = frappe.get_doc("Fiscal Year", to_fiscal_year)
            self.budget_end_date = getattr(fiscal, "year_end_date", None) or getattr(fiscal, "end_date", None)

    def _find_fiscal_year(self, start_date, end_date):
        if not start_date:
            return None
        start = getdate(start_date)
        end = getdate(end_date) if end_date else start
        for row in frappe.get_all(
            "Fiscal Year",
            filters={"disabled": 0},
            fields=["name", "year_start_date", "year_end_date"],
            order_by="year_start_date asc",
        ):
            fiscal_start = getdate(row.get("year_start_date") or row.get("start_date"))
            fiscal_end = getdate(row.get("year_end_date") or row.get("end_date"))
            if fiscal_start <= start and fiscal_end >= end:
                return row.name
        return None

    def _check_duplicate_budget(self, account):
        filters = {
            "company": self.get("company"),
            "account": account,
            "docstatus": ("<", 2),
        }
        fiscal_year_field = frappe.get_meta("Budget").get_field("fiscal_year")
        if fiscal_year_field and self.get("fiscal_year"):
            filters["fiscal_year"] = self.get("fiscal_year")
        if self.get("name"):
            filters["name"] = ("!=", self.get("name"))
        if frappe.get_all("Budget", filters=filters, limit=1):
            frappe.throw(_("Duplicate Budget for this Account and Fiscal Year."))

    def apply_balance_budget(self):
        value = self.get("custom_balance_budget")
        if value is not None and flt(value) < 0:
            frappe.throw(_("Balance Budget cannot be negative."))
        if value is None or flt(value) < 1:
            self.custom_balance_budget = self.get("budget_amount")
