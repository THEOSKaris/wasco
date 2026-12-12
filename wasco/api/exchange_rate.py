import frappe
from erpnext.setup.utils import get_exchange_rate

@frappe.whitelist()
def get_material_request_exchange_rate(from_currency=None, to_currency=None, transaction_date=None):
	"""Return an ERPNext exchange rate for Material Request only.

	This endpoint uses the standard ERPNext lookup and does not modify
	Purchase Order, Purchase Invoice, or any other purchase transaction.
	"""
	if not from_currency or not to_currency:
		return {"exchange_rate": None}

	if not transaction_date:
		transaction_date = frappe.nowdate()

	exchange_rate = get_exchange_rate(
		from_currency=from_currency,
		to_currency=to_currency,
		transaction_date=transaction_date,
		args="for_buying",
	)

	if not exchange_rate:
		# ERPNext returns 0.0 when no stored rate is found. Report it as
		# missing so the client never saves a zero rate on a Material Request.
		return {"exchange_rate": None}

	return {"exchange_rate": exchange_rate}
