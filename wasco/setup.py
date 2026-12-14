"""WASCO installation setup."""


def create_custom_fields():
    try:
        from wasco.patches.create_material_request_fields import create_fields as create_material_request_fields
    except ImportError:
        create_material_request_fields = None

    if create_material_request_fields:
        create_material_request_fields()

    from wasco.patches.create_budget_fields import create_fields as create_budget_fields
    from wasco.patches.create_material_request_budget_fields import create_fields as create_material_request_budget_fields

    create_budget_fields()
    create_material_request_budget_fields()
