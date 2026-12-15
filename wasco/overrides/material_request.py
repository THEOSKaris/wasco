"""Server-side calculations and validations for WASCO Material Requests."""

import frappe
from frappe import _
from frappe.utils import flt, getdate


def validate_material_request(doc, method=None):
    """Validate expense accounts and compute WASCO currency and budget fields."""
    _validate_expense_accounts(doc)
    _set_currency_sources(doc)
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
    cf_base = carry_forward if flt(carry_forward) >= 1 else auto_balance_budget
    doc.set("custom_balance_budget_cf", _round_currency(cf_base - total_ngn))


def _validate_expense_accounts(doc):
    for row in doc.get("items") or []:
        if not row.get("expense_account"):
            frappe.throw(
                _("Row #{0}: Expense Account is mandatory.").format(row.get("idx")),
                title=_("Expense Account Required"),
            )


# Currency field -> hidden Link field that supplies its display symbol.
CURRENCY_SOURCES = (
    ("wasco_total_usd_currency", "USD"),
    ("wasco_total_myr_currency", "MYR"),
)


def _set_currency_sources(doc):
    """Keep the hidden Currency source fields set so $ and RM render correctly.

    A Frappe Currency field shows the symbol of the currency named in the Link
    field listed in its ``options``. Setting it here guarantees the symbols are
    right even on records created before those Link fields existed.
    """
    for fieldname, currency in CURRENCY_SOURCES:
        if doc.meta.has_field(fieldname) and not doc.get(fieldname):
            doc.set(fieldname, currency)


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
    """Return (control_budget, auto_balance_budget) for the Material Request.

    Control Budget = Budget Amount (budget_amount) of the matched Budget records.
    Auto Balance Budget = Balance Budget (custom_balance_budget) of those records.
    """
    fields = [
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
    ]
    budget_meta = frappe.get_meta("Budget")
    if budget_meta.get_field("custom_balance_budget"):
        pass
    else:
        fields.remove("custom_balance_budget")
    if budget_meta.get_field("custom_budget_override"):
        fields.append("custom_budget_override")

    budgets = frappe.get_all(
        "Budget",
        filters={"company": doc.get("company"), "docstatus": ["in", [0, 1]]},
        fields=fields,
        order_by="modified desc",
        limit=1000,
    )
    if not budgets:
        return 0, 0

    for pool in _budget_candidate_pools(budgets, doc):
        control_total, auto_total, matched = _sum_matched_budgets(doc, pool)
        if matched:
            return control_total, auto_total

    return 0, 0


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
            start_date = start_date or getattr(fiscal, "year_start_date", None) or getattr(fiscal, "start_date", None)

        if to_fiscal_year and frappe.db.exists("Fiscal Year", to_fiscal_year):
            fiscal = frappe.get_doc("Fiscal Year", to_fiscal_year)
            end_date = end_date or getattr(fiscal, "year_end_date", None) or getattr(fiscal, "end_date", None)

    if not start_date or not end_date:
        return True

    return getdate(start_date) <= transaction_date <= getdate(end_date)


def _match_budget_for_item(budgets, row):
    """Pick the most applicable Budget for one Material Request row."""
    account = row.get("expense_account")

    account_budgets = [
        budget for budget in budgets if budget.get("account") and budget.get("account") == account
    ]
    if not account_budgets:
        # Legacy Budget records may have no account set; they are still usable.
        account_budgets = [budget for budget in budgets if not budget.get("account")]
    if account_budgets:
        return _best_dimension_match(account_budgets, row)

    dimensioned = [
        budget
        for budget in budgets
        if (budget.get("cost_center") or budget.get("project"))
        and _dimension_score(budget, row) is not None
    ]
    if dimensioned:
        return _best_dimension_match(dimensioned, row)

    company_level = [
        budget
        for budget in budgets
        if budget.get("custom_budget_override")
        and not budget.get("cost_center")
        and not budget.get("project")
    ]
    if company_level:
        return _best_dimension_match(company_level, row)

    if len(budgets) == 1:
        return budgets[0]

    return None


def _budget_candidate_pools(budgets, doc):
    """Return Budget candidate sets in priority order.

    Submitted budgets beat drafts, and budgets whose period covers the
    transaction date beat budgets whose period does not.
    """
    pools = []
    for docstatus in (1, 0):
        subset = [budget for budget in budgets if budget.get("docstatus") == docstatus]
        if not subset:
            continue
        covered = [budget for budget in subset if _budget_covers_transaction(budget, doc)]
        if covered and covered != subset:
            pools.append(covered)
        pools.append(subset)
    return pools


def _sum_matched_budgets(doc, budgets):
    """Sum Budget Amount and Balance Budget over the distinct matched Budgets."""
    matched = {}
    for row in doc.get("items") or []:
        budget = _match_budget_for_item(budgets, row)
        if budget:
            matched[budget.get("name")] = budget

    if not matched:
        return 0, 0, False

    control_total = 0
    auto_total = 0
    for budget in matched.values():
        control_total += flt(budget.get("budget_amount"))
        auto_total += _balance_budget_value(budget)

    try:
        frappe.logger("wasco").info(
            "WASCO Material Request {0}: matched Budgets {1}".format(
                doc.get("name"), ", ".join(sorted(matched.keys()))
            )
        )
    except Exception:
        pass

    return control_total, auto_total, True


def _balance_budget_value(budget):
    """Balance Budget of a Budget record; fall back to Budget Amount when unset."""
    value = budget.get("custom_balance_budget")
    if value is None or flt(value) < 1:
        return flt(budget.get("budget_amount"))
    return flt(value)


def _best_dimension_match(budgets, row):
    """Prefer the exact dimension match, then the most general usable Budget."""
    best = None
    best_key = None
    for budget in budgets:
        score = _dimension_score(budget, row)
        if score is None:
            continue
        specificity = len([f for f in ("cost_center", "project") if budget.get(f)])
        key = (score, -specificity)
        if best_key is None or key > best_key:
            best = budget
            best_key = key
    return best


def _dimension_score(budget, row):
    """Score dimension compatibility of a Budget for a row; None means incompatible."""
    score = 0
    for field in ("cost_center", "project"):
        budget_value = budget.get(field)
        row_value = row.get(field)
        if budget_value and row_value:
            if budget_value != row_value:
                return None
            score += 2
        elif budget_value and not row_value:
            # Budget has a dimension but the row has none: usable, least specific.
            score += 0
        elif not budget_value and row_value:
            # Company-level Budget: usable for a dimensioned row.
            score += 1
    return score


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
