"""Create WASCO currency and budget fields on Material Request."""

from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


def create_fields():
    create_custom_fields(
        {
            "Material Request": [
            {"fieldname": "total_ngn", "label": "Total (NGN)", "fieldtype": "Currency", "options": "Company:company:default_currency", "insert_after": "total_valuation", "read_only": 1},
            {"fieldname": "total_usd", "label": "Total (USD)", "fieldtype": "Currency", "insert_after": "total_ngn", "read_only": 1},
            {"fieldname": "total_myr", "label": "Total (MYR)", "fieldtype": "Currency", "insert_after": "total_usd", "read_only": 1},
            {"fieldname": "custom_control_budget", "label": "Control Budget", "fieldtype": "Currency", "options": "Company:company:default_currency", "insert_after": "total_myr", "read_only": 1},
            {"fieldname": "custom_auto_balance_budget", "label": "Auto Balance Budget", "fieldtype": "Currency", "options": "Company:company:default_currency", "insert_after": "custom_control_budget", "read_only": 1},
            {"fieldname": "custom_balance_budget", "label": "Balance Budget", "fieldtype": "Currency", "options": "Company:company:default_currency", "insert_after": "custom_auto_balance_budget", "read_only": 1},
            {"fieldname": "custom_pr_value", "label": "PR Value", "fieldtype": "Currency", "options": "Company:company:default_currency", "insert_after": "custom_balance_budget", "read_only": 1},
            {"fieldname": "custom_balance_budget_cf", "label": "Balance Budget C/F", "fieldtype": "Currency", "options": "Company:company:default_currency", "insert_after": "custom_pr_value", "read_only": 1},
        ]
        },
        update=False,
    )


def execute():
    create_fields()
