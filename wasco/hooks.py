app_name = "wasco"
app_title = "WASCO"
app_publisher = "TheosKaris"
app_description = "WASCO customizations for ERPNext"
app_email = "jude.omoshare@theoskaris.com"
app_license = "MIT"
required_apps = []

# include js/assets
doctype_js = {"Material Request": "public/js/material_request.js", "Budget": "public/js/budget.js"}

# Extensions to existing doctypes (survive Frappe/ERPNext upgrades)
extend_doctype_class = {
    "Budget": ["wasco.overrides.budget.WascoBudget"],
}

# Server-side document events
doc_events = {
    "Material Request": {
        "validate": "wasco.overrides.material_request.validate_material_request",
    },
}

# Installation
# after_install now points at wasco.setup.create_custom_fields.
after_install = "wasco.setup.create_custom_fields"

# Testing
