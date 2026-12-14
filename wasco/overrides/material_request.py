"""Server-side calculations and validations for WASCO Material Requests."""

import frappe
from frappe import _
from frappe.utils import flt, getdate


def validate_material_request(doc, method=None):
    """Validate expense accounts and compute WASCO currency and budget fields."""
    _validate_expense_accounts(doc)
    total_ngn, total_usd, total_myr = _calculate_totals(doc)
    doc.set("total_ngn", _round_currency(total_ngn))
    doc.set("total_usd", _round_currency(total_usd))
    doc.set("total_myr", _round_currency(total_myr))

    try:
        control_budget, auto_balance_budget = _calculate_budgets(doc)
        carry_forward = _get_carry_forward(doc)
    except Exception:
        frappe.log_error(title="WASCO Material Request budget calculation failed")
        doc.set("custom_control_budget", None)
        doc.set("custom_auto_balance_budget", None)
        doc.set("custom_balance_budget", 0)
        doc.set("custom_pr_value", _round_currency(total_ngn))
        doc.set("custom_balance_budget_cf", None)
        frappe.msgprint(
            _("Unable to calculate budget fields for Material Request."), alert=True
        )
        return

    doc.set("custom_control_budget", _round_currency(control_budget))
    doc.set("custom_auto_balance_budget", _round_currency(auto_balance_budget))
    doc.set("custom_balance_budget", _round_currency(carry_forward))
    doc.set("custom_pr_value", _round_currency(total_ngn))
    doc.set("custom_balance_budget_cf", _round_currency(carry_forward - total_ngn))


def _validate_expense_accounts(doc):
    for row in doc.get("items") or []:
        if not row.get("expense_account"):
            frappe.throw(
                _("Row #{0}: Expense Account is mandatory.").format(row.get("idx")),
                title=_("Expense Account Required"),
            )


def _calculate_totals(doc):
    total_ngn = sum(flt(row.get("amount")) for row in doc.get("items") or [])

    ngn_per_usd = flt(doc.get("wasco_usd_ngn_exchange_rate"))
    if ngn_per_usd <= 0:
        total_usd = None
        frappe.msgprint(
            _("USD/NGN Exchange Rate is missing or invalid; Total (USD) cannot be calculated."),
            alert=True,
        )
    else:
        total_usd = total_ngn / ngn_per_usd

    myr_per_usd = flt(doc.get("wasco_usd_myr_exchange_rate"))
    if total_usd is None or myr_per_usd <= 0:
        total_myr = None
        frappe.msgprint(
            _("USD/MYR Exchange Rate is missing or invalid; Total (MYR) cannot be calculated."),
            alert=True,
        )
    else:
        total_myr = total_usd * myr_per_usd

    return total_ngn, total_usd, total_myr


def _calculate_budgets(doc):
    accounts = list({row.get("expense_account") for row in doc.get("items") or [] if row.get("expense_account")})
    if not accounts:
        return 0, 0

    budgets = frappe.get_all(
        "Budget",
        filters={"company": doc.get("company"), "docstatus": 1, "account": ["in", accounts]},
        fields=[
            "name",
            "docstatus",
            "account",
            "budget_amount",
            "custom_balance_budget",
            "cost_center",
            "project",
            "budget_start_date",
            "budget_end_date",
            "from_fiscal_year",
            "to_fiscal_year",
        ],
        order_by="modified desc",
    )
    budgets = [budget for budget in budgets if _budget_covers_transaction(budget, doc)]
    if not budgets:
        return 0, 0

    control_total = 0
    auto_total = 0
    matched_budgets = {}
    for row in doc.get("items") or []:
        budget = _match_budget_for_item(budgets, row)
        if budget:
            matched_budgets[budget.get("name")] = budget
    for budget in matched_budgets.values():
        control_total += flt(budget.get("budget_amount"))
        auto_total += flt(budget.get("custom_balance_budget"))
    return control_total, auto_total


def _budget_covers_transaction(budget, doc):
    transaction_date = doc.get("transaction_date")
    if not transaction_date:
        return True

    transaction_date = getdate(transaction_date)
    start_date = budget.get("budget_start_date")
    end_date = budget.get("budget_end_date")

    if not start_date or not end_date:
        from_fiscal_year = budget.get("from_fiscal_year")
        to_fiscal_year = budget.get("to_fiscal_year")

        if from_fiscal_year and frappe.db.exists("Fiscal Year", from_fiscal_year):
            fiscal = frappe.get_doc("Fiscal Year", from_fiscal_year)
            start_date = start_date or fiscal.start_date

        if to_fiscal_year and frappe.db.exists("Fiscal Year", to_fiscal_year):
            fiscal = frappe.get_doc("Fiscal Year", to_fiscal_year)
            end_date = end_date or fiscal.end_date

    if not start_date or not end_date:
        return True

    return getdate(start_date) <= transaction_date <= getdate(end_date)


def _match_budget_for_item(budgets, row):
    account = row.get("expense_account")
    account_budgets = [budget for budget in budgets if budget.get("account") == account]
    submitted = [budget for budget in account_budgets if budget.get("docstatus") == 1]
    if submitted:
        account_budgets = submitted
    if not account_budgets:
        return None

    dimensioned = []
    company_level = []
    for budget in account_budgets:
        budget_cost_center = budget.get("cost_center")
        budget_project = budget.get("project")
        if not budget_cost_center and not budget_project:
            company_level.append(budget)
        elif (
            budget_cost_center == row.get("cost_center")
            and budget_project == row.get("project")
        ):
            dimensioned.append(budget)
    return (dimensioned or company_level or [None])[0]


def _get_carry_forward(doc):
    filters = {"company": doc.get("company"), "docstatus": 1}
    if doc.get("name"):
        filters["name"] = ("!=", doc.get("name"))
    previous = frappe.get_all(
        "Material Request",
        filters=filters,
        fields=["name", "custom_balance_budget_cf"],
        order_by="modified desc",
        limit=1,
    )
    if not previous:
        return 0
    return flt(previous[0].get("custom_balance_budget_cf"))


def _round_currency(value):
    if value is None:
        return None
    return round(flt(value), 2)
