"""Repair the displayed currency symbol of Total (USD) / Total (MYR).

Why this patch exists
---------------------
Both fields are ``Currency`` fields. A Currency field with no Currency source
in ``options`` renders the company / system default currency symbol, which on
this site is NGN (the naira sign). Hard-coding "USD" or "MYR" in ``options`` is
not supported by Frappe: ``options`` must be the fieldname of a Link field
pointing at the Currency doctype.

This patch:
1. creates the two hidden Link fields ``wasco_total_usd_currency`` (default USD)
   and ``wasco_total_myr_currency`` (default MYR), and any other missing field;
2. writes ``options`` directly onto the existing Custom Field records of
   ``total_usd`` / ``total_myr``, because ``create_custom_fields`` is not
   reliable about rewriting ``options`` on fields that already exist;
3. backfills those hidden fields on existing Material Requests, including
   submitted ones, so old documents also show the right symbol;
4. clears the doctype cache so the change takes effect without a rebuild.

Run by patches.txt after the existing field-creation patches.
"""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from wasco.patches.create_material_request_budget_fields import MATERIAL_REQUEST_FIELDS

# (Currency field, hidden Link field that supplies its symbol, currency stored)
CURRENCY_OPTIONS = (
    ("total_usd", "wasco_total_usd_currency", "USD"),
    ("total_myr", "wasco_total_myr_currency", "MYR"),
)


def execute():
    create_missing_fields()
    ensure_currency_options()
    backfill_currency_sources()
    clear_caches()


def create_missing_fields():
    """Create the hidden Link fields and anything else not yet present."""
    try:
        create_custom_fields({"Material Request": MATERIAL_REQUEST_FIELDS}, update=True)
    except TypeError:
        # Older/newer Frappe without the ``update`` argument.
        create_custom_fields({"Material Request": MATERIAL_REQUEST_FIELDS})


def ensure_currency_options():
    """Point ``options`` of each Currency field at its hidden Link field.

    ``create_custom_fields`` only guarantees that missing Custom Fields are
    created; it does not reliably rewrite ``options`` on ones that already
    exist. Setting the value on the Custom Field record itself always works,
    which is what actually fixes the symbol on a live site.
    """
    for currency_field, source_field, _currency in CURRENCY_OPTIONS:
        if not frappe.db.get_value(
            "Custom Field", {"dt": "Material Request", "fieldname": source_field}
        ):
            frappe.logger("wasco").warning(
                "Material Request.{0} missing; cannot set options on {1}".format(
                    source_field, currency_field
                )
            )
            continue

        name = frappe.db.get_value(
            "Custom Field", {"dt": "Material Request", "fieldname": currency_field}
        )
        if not name:
            frappe.logger("wasco").warning(
                "Material Request.{0} missing; skipped".format(currency_field)
            )
            continue

        current = frappe.db.get_value("Custom Field", name, "options")
        if current == source_field:
            continue

        frappe.db.set_value("Custom Field", name, "options", source_field)
        frappe.logger("wasco").info(
            "Material Request.{0}.options: {1!r} -> {2!r}".format(
                currency_field, current, source_field
            )
        )


def backfill_currency_sources():
    """Fill the hidden Currency source fields where they are still empty."""
    for _currency_field, fieldname, currency in CURRENCY_OPTIONS:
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
