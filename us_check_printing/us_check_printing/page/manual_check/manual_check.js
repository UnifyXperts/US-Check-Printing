// Copyright (c) 2026, UnifyXperts and contributors
// For license information, please see license.txt

frappe.pages["manual-check"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __("Manual Check"),
		single_column: true,
	});
	wrapper.manual_check = new ManualCheckPage(page);
};

const API = "us_check_printing.us_check_printing.page.manual_check.manual_check";
// The last template used, so the next check starts with it.
const TEMPLATE_KEY = "us_check_printing:manual_check_template";
// The preview draws a Letter page, 8.5 by 11 inches at 96 pixels an inch.
const PAPER = { width: 816, height: 1056 };

class ManualCheckPage {
	constructor(page) {
		this.page = page;
		this.bank_accounts = [];
		this.preview_request = 0;
		this.page.set_primary_action(__("Print Check"), () => this.print(), "printer");
		this.page.add_menu_item(__("Clear"), () => this.clear());
		this.page.add_menu_item(__("Printed Checks"), () =>
			frappe.set_route("List", "US Manual Check")
		);
		this.make_layout();
		frappe.xcall(`${API}.get_setup`, {}, "GET").then((setup) => this.setup(setup));
	}

	make_layout() {
		$(this.page.body).html(`
			<style>
				/* Desk caps the width of an input. This form column has room for full-width inputs. */
				.layout-main .manual-check-form .form-column.col-sm-12 > form > .input-max-width { max-width: none; }
			</style>
			<div class="manual-check" style="display: flex; gap: var(--padding-lg); align-items: flex-start;
				padding: var(--padding-md) 0;">
				<div class="manual-check-form" style="flex: 0 0 460px; min-width: 0;"></div>
				<div style="flex: 1; min-width: 0; position: sticky; top: 80px;">
					<div class="text-muted small" style="padding-bottom: var(--padding-sm);">
						${__("Preview with the positions of the check template. Paper details are not shown.")}
					</div>
					<div class="manual-check-preview" style="overflow: hidden; border: 1px solid var(--border-color);
						border-radius: var(--border-radius); background: #fff;"></div>
				</div>
			</div>`);
		this.$preview = $(this.page.body).find(".manual-check-preview");
	}

	setup(setup) {
		this.bank_accounts = setup.bank_accounts;
		this.form = new frappe.ui.FieldGroup({
			fields: this.get_fields(setup),
			body: $(this.page.body).find(".manual-check-form"),
		});
		this.form.make();
		const template = localStorage.getItem(TEMPLATE_KEY);
		if (setup.templates.includes(template)) this.form.set_value("check_template", template);
		else if (setup.templates.length === 1)
			this.form.set_value("check_template", setup.templates[0]);

		// Any typed change redraws the preview, including the cells of the stub table.
		$(this.page.body)
			.find(".manual-check-form")
			.on(
				"change input",
				frappe.utils.debounce(() => this.refresh_preview(), 400)
			);
		$(window).on(
			"resize",
			frappe.utils.debounce(() => this.fit_preview(), 200)
		);
		this.refresh_preview();
	}

	get_fields(setup) {
		return [
			{
				fieldname: "check_template",
				fieldtype: "Select",
				label: __("Check Template"),
				options: ["", ...setup.templates],
				reqd: 1,
				change: () => this.refresh_preview(),
			},
			{
				fieldname: "bank_account",
				fieldtype: "Select",
				label: __("Bank Account"),
				options: ["", ...setup.bank_accounts.map((row) => row.name)],
				change: () => this.set_bank_line(),
			},
			{
				fieldname: "bank_line",
				fieldtype: "Data",
				label: __("Bank Line"),
				description: __("Prints on each stub. Picking a Bank Account fills it."),
			},
			{ fieldtype: "Section Break" },
			{ fieldname: "check_number", fieldtype: "Data", label: __("Check Number"), reqd: 1 },
			{
				fieldname: "check_date",
				fieldtype: "Date",
				label: __("Check Date"),
				reqd: 1,
				default: "Today",
			},
			{ fieldtype: "Column Break" },
			{ fieldname: "amount", fieldtype: "Currency", label: __("Amount"), reqd: 1 },
			{ fieldname: "memo", fieldtype: "Data", label: __("Memo") },
			{ fieldtype: "Section Break" },
			{ fieldname: "payee", fieldtype: "Data", label: __("Payee"), reqd: 1 },
			{
				fieldname: "payee_address",
				fieldtype: "Small Text",
				label: __("Payee Address"),
				description: __("One line each. The payee name prints above it."),
			},
			{ fieldtype: "Section Break", label: __("Stub") },
			{
				fieldname: "references",
				fieldtype: "Table",
				label: __("Paid Documents"),
				cannot_add_rows: false,
				in_place_edit: true,
				data: [],
				fields: this.get_reference_fields(),
			},
		];
	}

	get_reference_fields() {
		const column = (fieldname, fieldtype, label, extra = {}) => ({
			fieldname,
			fieldtype,
			label,
			in_list_view: 1,
			columns: 1,
			...extra,
		});
		return [
			column("date", "Date", __("Date"), { columns: 2 }),
			column("doc_type", "Data", __("Doc Type"), { default: "Bill" }),
			column("reference", "Data", __("Reference"), { columns: 2 }),
			column("supplied_by", "Data", __("Supplied By")),
			column("original_amount", "Currency", __("Original Amt.")),
			column("balance_due", "Currency", __("Balance Due")),
			column("payment", "Currency", __("Payment"), { columns: 2 }),
		];
	}

	set_bank_line() {
		const account = this.bank_accounts.find(
			(row) => row.name === this.form.get_value("bank_account")
		);
		this.form.set_value("bank_line", account ? account.bank_line : "");
	}

	get_check() {
		const values = this.form.get_values(true) || {};
		values.references = (values.references || []).filter((row) =>
			Object.keys(row).some((key) => !["idx", "name", "doc_type"].includes(key) && row[key])
		);
		return values;
	}

	refresh_preview() {
		const check = this.get_check();
		if (!check.check_template) {
			this.$preview.html(
				`<div class="text-muted" style="padding: var(--padding-lg);">${__(
					"Pick a Check Template to see the preview."
				)}</div>`
			);
			return;
		}
		localStorage.setItem(TEMPLATE_KEY, check.check_template);
		// A reply that comes after a newer request is old, so it is ignored.
		const request = ++this.preview_request;
		frappe.xcall(`${API}.preview_check`, { values: JSON.stringify(check) }).then((html) => {
			if (request === this.preview_request) this.show_preview(html);
		});
	}

	show_preview(html) {
		this.$preview.html(`<div class="manual-check-paper"
			style="width: ${PAPER.width}px; height: ${PAPER.height}px; transform-origin: top left;
			font-family: Arial, sans-serif; font-size: 12px; color: #000;">${html}</div>`);
		this.fit_preview();
	}

	// Scales the page down to the width of the pane, so the whole check shows.
	fit_preview() {
		const $paper = this.$preview.find(".manual-check-paper");
		if (!$paper.length) return;
		const scale = Math.min(1, this.$preview.width() / PAPER.width);
		$paper.css("transform", `scale(${scale})`);
		this.$preview.css("height", PAPER.height * scale);
	}

	print() {
		const check = this.form.get_values();
		if (!check) return;
		check.references = this.get_check().references;
		frappe.confirm(this.get_confirm_message(check), () => this.save_and_print(check));
	}

	get_confirm_message(check) {
		const amount = format_currency(check.amount);
		let message = __("Print check {0} to {1} for {2}? It is saved as a printed check.", [
			frappe.utils.escape_html(check.check_number),
			frappe.utils.escape_html(check.payee),
			amount,
		]);
		const paid = check.references.reduce((total, row) => total + flt(row.payment), 0);
		if (check.references.length && flt(paid, 2) !== flt(check.amount, 2)) {
			message +=
				"<br><br>" +
				__("The stub payments add up to {0}, not {1}.", [format_currency(paid), amount]);
		}
		return message;
	}

	save_and_print(check) {
		frappe
			.xcall(`${API}.print_check`, { values: JSON.stringify(check) }, "POST", {
				freeze: true,
				freeze_message: __("Saving the check"),
			})
			.then((result) => {
				us_check_printing.print_check_html(result.html, check.check_number);
				frappe.show_alert({
					message: __("Saved as {0}", [result.name]),
					indicator: "green",
				});
				this.start_next_check(check.check_number);
			});
	}

	// Keeps the template and bank, and moves to the next check number.
	start_next_check(check_number) {
		for (const field of ["amount", "payee", "payee_address", "memo"]) {
			this.form.set_value(field, "");
		}
		// A Table control takes no set_value. Its rows are the data of its field.
		const references = this.form.get_field("references");
		references.df.data = [];
		references.grid.refresh();
		const next = /^\d+$/.test(check_number) ? String(cint(check_number) + 1) : "";
		this.form.set_value("check_number", next);
		this.refresh_preview();
	}

	clear() {
		this.form.set_value("check_number", "");
		this.start_next_check("");
	}
}
