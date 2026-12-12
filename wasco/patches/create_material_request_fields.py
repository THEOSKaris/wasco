import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

CUSTOM_FIELDS = {
	"Material Request": [
		{
			"fieldname": "wasco_usd_ngn_currency",
			"fieldtype": "Link",
			"label": "USD/NGN Currency",
			"options": "Currency",
			"default": "USD",
			"insert_after": "transaction_date",
			"description": (
				"Source currency for the NGN exchange rate. "
				"For Material Request information and approval only."
			),
			"read_only": 0,
			"allow_on_submit": 1,
			"no_copy": 1,
		},
		{
			"fieldname": "wasco_usd_ngn_exchange_rate",
			"fieldtype": "Float",
			"label": "USD/NGN Exchange Rate",
			"precision": 9,
			"insert_after": "wasco_usd_ngn_currency",
			"description": (
				"Exchange rate from the selected source currency to NGN. "
				"The user may edit this value for Material Request approval."
			),
			"read_only": 0,
			"allow_on_submit": 1,
			"no_copy": 1,
		},
		{
			"fieldname": "wasco_usd_myr_currency",
			"fieldtype": "Link",
			"label": "USD/MYR Currency",
			"options": "Currency",
			"default": "USD",
			"insert_after": "wasco_usd_ngn_exchange_rate",
			"description": (
				"Source currency for the MYR exchange rate. "
				"For Material Request information and approval only."
			),
			"read_only": 0,
			"allow_on_submit": 1,
			"no_copy": 1,
		},
		{
			"fieldname": "wasco_usd_myr_exchange_rate",
			"fieldtype": "Float",
			"label": "USD/MYR Exchange Rate",
			"precision": 9,
			"insert_after": "wasco_usd_myr_currency",
			"description": (
				"Exchange rate from the selected source currency to MYR. "
				"The user may edit this value for Material Request approval."
			),
			"read_only": 0,
			"allow_on_submit": 1,
			"no_copy": 1,
		},
	]
}


def create_fields():
	"""Create missing WASCO fields without changing or deleting existing ones.

	update=False leaves existing Custom Fields untouched. Missing fields are
	created. This module does not delete Custom Fields or Property Setters.
	"""
	create_custom_fields(CUSTOM_FIELDS, update=False)

def execute():
	"""Create the WASCO Material Request custom fields."""
	create_fields()
