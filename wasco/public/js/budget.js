// WASCO: ERPNext's Budget form makes cost_center mandatory whenever
// budget_against == "Cost Center" (erpnext/accounts/doctype/budget/budget.js,
// toggle_reqd_fields). A WASCO override Budget is intentionally company-level:
// the server clears cost_center/project and stores no dimension. So while the
// override checkbox is ticked, the dimension fields must be optional and hidden
// in the form; when it is unticked, ERPNext's normal behaviour is restored.
frappe.ui.form.on("Budget", {
	refresh(frm) {
		setTimeout(() => apply_wasco_override_fields(frm), 0);
	},

	custom_budget_override(frm) {
		setTimeout(() => apply_wasco_override_fields(frm), 0);
	},

	budget_against(frm) {
		setTimeout(() => apply_wasco_override_fields(frm), 0);
	},
});

function apply_wasco_override_fields(frm) {
	if (!frm || !frm.doc) {
		return;
	}

	if (frm.doc.custom_budget_override) {
		frm.toggle_reqd("cost_center", false);
		frm.toggle_reqd("project", false);
		frm.set_df_property("cost_center", "hidden", 1);
		frm.set_df_property("project", "hidden", 1);
		return;
	}

	frm.set_df_property("cost_center", "hidden", 0);
	frm.set_df_property("project", "hidden", 0);
	frm.toggle_reqd("cost_center", frm.doc.budget_against == "Cost Center");
	frm.toggle_reqd("project", frm.doc.budget_against == "Project");
}
