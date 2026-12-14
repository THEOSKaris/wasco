"""Create custom fields on Budget."""

from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


def create_fields():
    create_custom_fields(
        {
            "Budget": [
            {
                "fieldname": "custom_budget_override",
                "label": "Budget Override (Company Level)",
                "fieldtype": "Check",
                "insert_after": "budget_amount",
                "default": "0",
                "print_hide": 1,
            },
            {
                "fieldname": "custom_balance_budget",
                "label": "Balance Budget",
                "fieldtype": "Currency",
                "options": "Company:company:default_currency",
                "insert_after": "custom_budget_override",
                "non_negative": 1,
                "allow_on_submit": 1,
                "description": "Manual entry is allowed. If the value is less than 1 it is set to the Budget Amount.",
            },
        ]
        },
        update=False,
    )


def execute():
    create_fields()
