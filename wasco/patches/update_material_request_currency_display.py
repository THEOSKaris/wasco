"""Repair the displayed currency symbol of Total (USD) / Total (MYR).

Why this patch exists
---------------------
Both fields are ``Currency`` fields. A Currency field with no Currency source
in ``options`` renders the company / system default currency symbol, which on
this site is NGN (the naira sign). Hard-coding "USD" or "MYR" in ``options`` is
not supported by Frappe: ``options`` must be the fieldname of a Link field
pointing at the Currency doctype.

This patch:
1. re-applies the WASCO Material Request field definitions with update=True so
   the already-existing Custom Field records pick up the corrected ``options``;
2. creates the two hidden Link fields ``wasco_total_usd_currency`` (default USD)
   and ``wasco_total_myr_currency`` (default MYR);
3. backfills those hidden fields on existing Material Requests, including
   submitted ones, so old documents also show the right symbol;
4. clears the doctype cache so the change takes effect without a rebuild.

Run by patches.txt after the existing field-creation patches.
"""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from wasco.patches.create_material_request_budget_fields import MATERIAL_REQUEST_FIELDS

# (hidden Link fieldname, currency to store, Currency field that reads it)
CURRENCY_SOURCES = (
    ("wasco_total_usd_currency", "USD", "total_usd"),
    ("wasco_total_myr_currency", "MYR", "total_myr"),
)


def execute():
    create_fields_with_update()
    backfill_currency_sources()
    clear_caches()


def create_fields_with_update():
    """Create missing fields and refresh properties on existing ones."""
    create_custom_fields(
        {"Material Request": MATERIAL_REQUEST_FIELDS},
        update=True,
    )


def backfill_currency_sources():
    """Fill the hidden Currency source fields where they are still empty."""
    for fieldname, currency, _currency_field in CURRENCY_SOURCES:
        frappe.db.sql(
            """
            UPDATE `tabMaterial Request`
            SET `{field}` = %s
            WHERE IFNULL(`{field}`, '') = ''
            """.format(field=fieldname),
            (currency,),
        )


def clear_caches():
    frappe.clear_cache(doctype="Material Request")
    frappe.clear_cache(doctype="Custom Field")
