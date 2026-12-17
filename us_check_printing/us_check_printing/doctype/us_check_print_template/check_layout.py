# Copyright (c) 2026, UnifyXperts and contributors
# For license information, please see license.txt

"""The Jinja of the check Print Format, made from the positions of a US Check Print Template.

The result is itself a Jinja template. Python's str.format fills in the positions, so the Jinja
braces of the print are doubled here.
"""

PAGE_STYLE = """<style>
@page {
    size: auto;
    margin: 0mm !important;
}

html, body, .print-format, .page-break {
    margin: 0 !important;
    padding: 0 !important;
}
</style>
"""

# The stub: the invoices that the check pays, then the check number, date and totals.
# A check prints it twice, above and below the check, for the payee and for the payer.
STUB_TABLE = """<div style="position:absolute; top:{top}cm; width:100%;">
	<table style="width:100%; border-collapse: collapse; font-size:11px;">
		<thead>
			<tr>
				<th style="text-align:left;"><b>Reference</b></th>
				<th style="text-align:left;"><b>Date</b></th>
				<th style="text-align:left;"><b>Description</b></th>
				<th style="text-align:right;"><b>Amount</b></th>
				<th style="text-align:right;"><b>Net Amount</b></th>
			</tr>
		</thead>
		<tbody>
			{{% for row in doc.references %}}
			<tr>
				<td>{{{{ (row.reference_name or "") | e }}}}</td>
				<td>{{{{ frappe.utils.formatdate(frappe.db.get_value(row.reference_doctype, row.reference_name, "posting_date")) or "" }}}}</td>
				<td>{{{{ row.reference_doctype or "" }}}}</td>
				<td style="text-align:right;">{{{{ row.get_formatted("allocated_amount", doc) }}}}</td>
				<td style="text-align:right;">{{{{ row.get_formatted("allocated_amount", doc) }}}}</td>
			</tr>
			{{% endfor %}}
			<tr>
				<td colspan="5" style="height:10px;"></td>
			</tr>
			<tr>
				<td><b>Check #</b></td>
				<td><b>Date</b></td>
				<td></td>
				<td style="text-align:right;"><b>Gross</b></td>
				<td style="text-align:right;"><b>Check Amount</b></td>
			</tr>
			<tr>
				<td>{{{{ (doc.reference_no or "") | e }}}}</td>
				<td>{{{{ frappe.utils.formatdate(doc.posting_date) or "" }}}}</td>
				<td style="text-align:center;"><b>Totals →</b></td>
				<td style="text-align:right;">{{{{ doc.get_formatted("total_allocated_amount") }}}}</td>
				<td style="text-align:right;">{{{{ doc.get_formatted("paid_amount") }}}}</td>
			</tr>
		</tbody>
	</table>
</div>
"""

CHECK = """<div style="position: relative; top:{starting_position_from_top_edge}cm">
	<div style="width:{cheque_width}cm;height:{cheque_height}cm;">
		<span style="top:{date_dist_from_top_edge}cm; left:{date_dist_from_left_edge}cm; position: absolute;">
			{{{{ frappe.utils.formatdate(doc.reference_date) or "" }}}}
		</span>
		<span style="top:{check_ref_dist_from_top_edge}cm; left:{check_ref_dist_from_left_edge}cm;
			position: absolute; min-width: 6cm;">
			{{{{ (doc.reference_no or "") | e }}}}
		</span>
		<span style="top:{payer_name_from_top_edge}cm; left:{payer_name_from_left_edge}cm;
			position: absolute; min-width: 6cm;">
			{{{{ doc.party_name | e }}}}
		</span>
		<span style="top:{amt_in_words_from_top_edge}cm; left:{amt_in_words_from_left_edge}cm;
			position: absolute; display: block; width: {amt_in_word_width}cm;
			line-height:{amt_in_words_line_spacing}cm; word-wrap: break-word;">
			{{{{ frappe.utils.money_in_words(doc.base_paid_amount or doc.base_received_amount) }}}}
		</span>
		<span style="top:{amt_in_figures_from_top_edge}cm; left:{amt_in_figures_from_left_edge}cm;
			position: absolute; min-width: 4cm;">
			{{{{ doc.get_formatted("base_paid_amount") or doc.get_formatted("base_received_amount") }}}}
		</span>
	</div>
</div>
"""

POSITION_FIELDS = (
	"cheque_width",
	"cheque_height",
	"date_dist_from_top_edge",
	"date_dist_from_left_edge",
	"check_ref_dist_from_top_edge",
	"check_ref_dist_from_left_edge",
	"payer_name_from_top_edge",
	"payer_name_from_left_edge",
	"amt_in_words_from_top_edge",
	"amt_in_words_from_left_edge",
	"amt_in_word_width",
	"amt_in_words_line_spacing",
	"amt_in_figures_from_top_edge",
	"amt_in_figures_from_left_edge",
)

FULL_PAGE_SIZES = ("A4", "Letter")


def make_print_format_html(template) -> str:
	"""Return the Jinja of the check Print Format for a US Check Print Template."""
	positions = {field: template.get(field) or 0 for field in POSITION_FIELDS}
	positions["starting_position_from_top_edge"] = (
		template.starting_position_from_top_edge or 0 if template.cheque_size in FULL_PAGE_SIZES else 0
	)
	return (
		PAGE_STYLE
		+ STUB_TABLE.format(top=template.table_1_distance_from_top_edge or 0)
		+ CHECK.format(**positions)
		+ STUB_TABLE.format(top=template.table_2_distance_from_top_edge or 0)
	)
