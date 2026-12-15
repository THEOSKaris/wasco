"""Create WASCO currency and budget fields on Material Request.

Currency display note
----------------------
A Frappe "Currency" field shows the symbol of the currency named in its
``options``. When ``options`` is empty the control falls back to the company /
system default currency (NGN on this site), which is why Total (USD) and
Total (MYR) were displaying the NGN symbol.

``options`` cannot be a hard-coded currency code such as "USD"; it must be the
fieldname of a Link field pointing at the Currency doctype. So each of those two
fields now gets a hidden Link companion field holding "USD" / "MYR".
"""

from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

MATERIAL_REQUEST_FIELDS = [
    {
        "fieldname": "total_ngn",
        "label": "Total (NGN)",
        "fieldtype": "Currency",
        "options": "Company:company:default_currency",
        "insert_after": "total_valuation",
        "read_only": 1,
    },
    # Hidden Currency source for Total (USD) -> drives the "$" symbol.
    {
        "fieldname": "wasco_total_usd_currency",
        "label": "Total (USD) Currency",
        "fieldtype": "Link",
        "options": "Currency",
        "default": "USD",
        "hidden": 1,
        "print_hide": 1,
        "allow_on_submit": 1,
        "insert_after": "total_ngn",
    },
    {
        "fieldname": "total_usd",
        "label": "Total (USD)",
        "fieldtype": "Currency",
        "options": "wasco_total_usd_currency",
        "insert_after": "wasco_total_usd_currency",
        "read_only": 1,
    },
    # Hidden Currency source for Total (MYR) -> drives the "RM" symbol.
    {
        "fieldname": "wasco_total_myr_currency",
        "label": "Total (MYR) Currency",
        "fieldtype": "Link",
        "options": "Currency",
        "default": "MYR",
        "hidden": 1,
        "print_hide": 1,
        "allow_on_submit": 1,
        "insert_after": "total_usd",
    },
    {
        "fieldname": "total_myr",
        "label": "Total (MYR)",
        "fieldtype": "Currency",
        "options": "wasco_total_myr_currency",
        "insert_after": "wasco_total_myr_currency",
        "read_only": 1,
    },
    {
        "fieldname": "custom_control_budget",
        "label": "Control Budget",
        "fieldtype": "Currency",
        "options": "Company:company:default_currency",
        "insert_after": "total_myr",
        "read_only": 1,
    },
    {
        "fieldname": "custom_auto_balance_budget",
        "label": "Auto Balance Budget",
        "fieldtype": "Currency",
        "options": "Company:company:default_currency",
        "insert_after": "custom_control_budget",
        "read_only": 1,
    },
    {
        "fieldname": "custom_balance_budget",
        "label": "Balance Budget",
        "fieldtype": "Currency",
        "options": "Company:company:default_currency",
        "insert_after": "custom_auto_balance_budget",
        "read_only": 1,
    },
    {
        "fieldname": "custom_pr_value",
        "label": "PR Value",
        "fieldtype": "Currency",
        "options": "Company:company:default_currency",
        "insert_after": "custom_balance_budget",
        "read_only": 1,
    },
    {
        "fieldname": "custom_balance_budget_cf",
        "label": "Balance Budget C/F",
        "fieldtype": "Currency",
        "options": "Company:company:default_currency",
        "insert_after": "custom_pr_value",
        "read_only": 1,
    },
]


def create_fields(update=False):
    """Create (or, with update=True, refresh) the WASCO Material Request fields."""
    create_custom_fields(
        {"Material Request": MATERIAL_REQUEST_FIELDS},
        update=update,
    )


def execute():
    create_fields()
