// Wasco Material Request exchange-rate client script v4
// Fixes the v3 ReferenceError: the form handlers were assigned to an undeclared identifier
// instead of the `wasco_mr_exchange` namespace, so the Material Request handlers were never registered.
// WASCO Material Request exchange-rate client script v3
// Adds load-time logging and a bootstrap that works even when the script is injected after the form onload event.
// Based on v2 (sha256 d6b617087247e569174a6889afed9081638f2ba588316ebbdb4e4987ccb87557). Same namespace, same behaviour, plus load-order resilience.
try {
	window.wasco_mr_exchange = window.wasco_mr_exchange || {};

	var wasco_mr_exchange = window.wasco_mr_exchange;
	var wascoMethod = "wasco.api.exchange_rate.get_material_request_exchange_rate";
	var wascoDefaultCurrency = "USD";
	var wascoPairs = [
		{
			label: "USD/NGN",
			from_field: "wasco_usd_ngn_currency",
			to_currency: "NGN",
			rate_field: "wasco_usd_ngn_exchange_rate"
		},
		{
			label: "USD/MYR",
			from_field: "wasco_usd_myr_currency",
			to_currency: "MYR",
			rate_field: "wasco_usd_myr_exchange_rate"
		}
	];

	console.log("[WASCO] script loaded v3 at " + new Date().toISOString());
	console.log("[WASCO] script load: Material Request");

	function wascoResolved(value) {
		return {
			then: function (resolve) {
				return wascoResolved(resolve(value));
			}
		};
	}

	function wascoIsEmpty(value) {
		return (
			value === null ||
			value === undefined ||
			value === "" ||
			(typeof value === "number" && isNaN(value))
		);
	}

	function wascoIsNew(frm) {
		if (typeof frm.is_new === "function") {
			return frm.is_new();
		}
		return Boolean(frm.doc && frm.doc.__islocal);
	}

	function wascoPad(value) {
		return value < 10 ? "0" + value : String(value);
	}

	function wascoNormalizeDate(value) {
		if (!value) {
			return "";
		}

		if (Object.prototype.toString.call(value) === "[object Date]") {
			if (isNaN(value.getTime())) {
				return "";
			}
			return (
				value.getFullYear() +
				"-" +
				wascoPad(value.getMonth() + 1) +
				"-" +
				wascoPad(value.getDate())
			);
		}

		if (typeof value === "string") {
			return value.slice(0, 10);
		}

		return "";
	}

	function wascoShowMissingRate(label) {
		var message = __("Exchange rate not found for {0}", [label]);

		if (typeof frappe.show_message === "function") {
			frappe.show_message({
				message: message,
				indicator: "orange"
			});
			return;
		}

		if (typeof frappe.msgprint === "function") {
			frappe.msgprint({
				message: message,
				indicator: "orange"
			});
		}
	}

	function wascoSetField(frm, fieldname, value, action) {
		console.log("[WASCO] field " + action + ":", fieldname, value);
		return frm.set_value(fieldname, value, false, false, false).then(
			function () {
				frm.refresh_field(fieldname);
				return value;
			}
		);
	}

	function wascoFetchRate(frm, pair) {
		var transactionDate = wascoNormalizeDate(frm.doc.transaction_date);

		console.log("[WASCO] refresh start:", pair.label);

		if (!transactionDate) {
			console.log("[WASCO] no transaction_date; skipping fetch");
			return wascoResolved(null);
		}

		var fromCurrency = frm.doc[pair.from_field] || wascoDefaultCurrency;
		var args = {
			from_currency: fromCurrency,
			to_currency: pair.to_currency,
			transaction_date: transactionDate
		};

		console.log(
			"[WASCO] outgoing request:",
			wascoMethod,
			JSON.stringify(args)
		);

		return frappe
			.call({
				method: wascoMethod,
				args: args
			})
			.then(function (response) {
				console.log("[WASCO] raw response:", response);

				var rawRate = null;
				if (response && response.message) {
					rawRate = response.message.exchange_rate;
				}
				if (rawRate === null || rawRate === undefined) {
					rawRate = response ? response.exchange_rate : null;
				}

				console.log("[WASCO] extracted rate:", rawRate);
				var rate = Number(rawRate);

				if (!isFinite(rate) || rate <= 0) {
					return wascoSetField(frm, pair.rate_field, null, "clear").then(
						function () {
							wascoShowMissingRate(pair.label);
							return null;
						}
					);
				}

				return wascoSetField(frm, pair.rate_field, rate, "set").then(
					function () {
						return rate;
					}
				);
			});
	}

	function wascoRefreshPair(frm, pair) {
		return wascoFetchRate(frm, pair);
	}

	function wascoRefreshPairs(frm, pairs) {
		var chain = wascoResolved(null);

		pairs.forEach(function (pair) {
			chain = chain.then(function () {
				return wascoRefreshPair(frm, pair);
			});
		});

		return chain;
	}

	function wascoApplyDefaults(frm) {
		var chain = wascoResolved(null);

		if (!wascoIsNew(frm)) {
			return chain;
		}

		wascoPairs.forEach(function (pair) {
			chain = chain.then(function () {
				if (wascoIsEmpty(frm.doc[pair.from_field])) {
					return wascoSetField(
						frm,
						pair.from_field,
						wascoDefaultCurrency,
						"set"
					);
				}
				return null;
			});
		});

		return chain;
	}

	function wascoAutoFillEmptyRates(frm) {
		var emptyPairs = wascoPairs.filter(function (pair) {
			return wascoIsEmpty(frm.doc[pair.rate_field]);
		});

		return wascoRefreshPairs(frm, emptyPairs);
	}

	function wascoRunGuarded(frm, operation) {
		if (frm.wasco_loading) {
			console.log("[WASCO] operation already running");
			return wascoResolved(null);
		}

		frm.wasco_loading = true;
		return wascoResolved(null)
			.then(operation)
			.then(function (result) {
				frm.wasco_loading = false;
				return result;
			})
			.catch(function (error) {
				frm.wasco_loading = false;
				console.error("[WASCO] operation error:", error);
				throw error;
			});
	}

	// v3: returns true when this form already holds both rates for its current
	// transaction_date, so a refresh can be skipped without firing a request.
	function wascoRatesCurrent(frm) {
		var transactionDate = wascoNormalizeDate(frm.doc.transaction_date);

		if (!transactionDate) {
			return false;
		}

		if (frm.wasco_last_fetch_date !== transactionDate) {
			return false;
		}

		return wascoPairs.every(function (pair) {
			return !wascoIsEmpty(frm.doc[pair.rate_field]);
		});
	}

	// v3: the shared rate-refresh routine, callable for any given form.
	function wascoRefreshForm(frm) {
		if (!frm || !frm.doc) {
			return wascoResolved(null);
		}

		if (frm.wasco_loading) {
			console.log("[WASCO] operation already running");
			return wascoResolved(null);
		}

		if (wascoRatesCurrent(frm)) {
			console.log("[WASCO] rates already current; skipping fetch");
			return wascoResolved(null);
		}

		var transactionDate = wascoNormalizeDate(frm.doc.transaction_date);

		return wascoRunGuarded(frm, function () {
			return wascoApplyDefaults(frm).then(function () {
				return wascoAutoFillEmptyRates(frm);
			});
		})
			.then(function (result) {
				if (transactionDate) {
					frm.wasco_last_fetch_date = transactionDate;
				}
				return result;
			})
			.catch(function (error) {
				console.error("[WASCO] refresh_form error:", error);
				return null;
			});
	}

	// v3: find the currently open Material Request form.
	function wascoFindOpenForm() {
		try {
			if (
				typeof window !== "undefined" &&
				window.cur_frm &&
				window.cur_frm.doc &&
				window.cur_frm.doc.doctype === "Material Request"
			) {
				return window.cur_frm;
			}
		} catch (error) {
			console.error("[WASCO] bootstrap error:", error);
		}

		try {
			if (
				typeof frappe !== "undefined" &&
				frappe &&
				frappe.ui &&
				frappe.ui.form &&
				typeof frappe.ui.form.get_form === "function"
			) {
				var frm = frappe.ui.form.get_form("Material Request");
				if (frm && frm.doc && frm.doc.doctype === "Material Request") {
					return frm;
				}
			}
		} catch (error) {
			console.error("[WASCO] bootstrap error:", error);
		}

		return null;
	}

	// v3: refresh the open form even when onload already fired.
	function wascoBootstrap() {
		var frm = wascoFindOpenForm();

		if (!frm) {
			console.log("[WASCO] bootstrap: no open Material Request form");
			return wascoResolved(null);
		}

		console.log("[WASCO] bootstrap: refreshing open Material Request form");
		return wascoRefreshForm(frm);
	}

	wasco_mr_exchange.METHOD = wascoMethod;
	wasco_mr_exchange.PAIRS = wascoPairs;
	wasco_mr_exchange.normalizeDate = wascoNormalizeDate;
	wasco_mr_exchange.refreshPair = wascoRefreshPair;
	wasco_mr_exchange.refreshPairs = wascoRefreshPairs;
	wasco_mr_exchange.refresh_form = wascoRefreshForm;
	wasco_mr_exchange.find_open_form = wascoFindOpenForm;
	wasco_mr_exchange.bootstrap = wascoBootstrap;

	frappe.ui.form.on("Material Request", {
		onload: function (frm) {
			frm.wasco_loading = false;

			wascoRunGuarded(frm, function () {
				return wascoApplyDefaults(frm).then(function () {
					return wascoAutoFillEmptyRates(frm);
				});
			}).catch(function () {});

			setTimeout(function () {
				console.log("[WASCO] delayed re-check after load");
				wascoRunGuarded(frm, function () {
					return wascoAutoFillEmptyRates(frm);
				}).catch(function () {});
			}, 1200);
		},

		refresh: function (frm) {
			wascoRunGuarded(frm, function () {
				return wascoAutoFillEmptyRates(frm);
			}).catch(function () {});
		},

		transaction_date: function (frm) {
			wascoRunGuarded(frm, function () {
				return wascoRefreshPairs(frm, wascoPairs);
			}).catch(function () {});
		},

		wasco_usd_ngn_currency: function (frm) {
			wascoRunGuarded(frm, function () {
				return wascoRefreshPair(frm, wascoPairs[0]);
			}).catch(function () {});
		},

		wasco_usd_myr_currency: function (frm) {
			wascoRunGuarded(frm, function () {
				return wascoRefreshPair(frm, wascoPairs[1]);
			}).catch(function () {});
		}
	});

	wascoBootstrap();

	setTimeout(function () {
		wascoBootstrap();
	}, 500);

	setTimeout(function () {
		wascoBootstrap();
	}, 2000);
} catch (error) {
	console.error("[WASCO] load error:", error);
	console.error("[WASCO] bootstrap error:", error);
}
