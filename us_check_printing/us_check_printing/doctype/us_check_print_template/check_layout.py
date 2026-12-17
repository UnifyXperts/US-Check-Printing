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
# A check prints it above the check, below it, or both, as the Settings tab says.
STUB_TABLE = """<div style="position:absolute; top:{top}{unit}; width:100%;">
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
			{{% set reference_dates = us_check_reference_dates(doc) %}}
			{{% for row in doc.references %}}
			<tr>
				<td>{{{{ ({reference}) | e }}}}</td>
				<td>{{{{ reference_dates.get((row.reference_doctype, row.reference_name), "") }}}}</td>
				<td>{{{{ row.reference_doctype or "" }}}}</td>
				<td style="text-align:right;">{{{{ row.get_formatted("{amount_field}", doc) }}}}</td>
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

CHECK = """<div style="position: relative; top:{starting_position_from_top_edge}{unit};{text_style}">
	<div style="width:{cheque_width}{unit};height:{cheque_height}{unit};">
		<span style="top:{date_dist_from_top_edge}{unit}; left:{date_dist_from_left_edge}{unit}; position: absolute;">
			{{{{ frappe.utils.formatdate(doc.reference_date{date_format}) or "" }}}}
		</span>
		<span style="top:{check_ref_dist_from_top_edge}{unit}; left:{check_ref_dist_from_left_edge}{unit};
			position: absolute; min-width: 6cm;">
			{{{{ (doc.reference_no or "") | e }}}}
		</span>
		<span style="top:{payer_name_from_top_edge}{unit}; left:{payer_name_from_left_edge}{unit};
			position: absolute; min-width: 6cm;">
			{{{{ doc.party_name | e }}}}
		</span>
		<span style="top:{amt_in_words_from_top_edge}{unit}; left:{amt_in_words_from_left_edge}{unit};
			position: absolute; display: block; width: {amt_in_word_width}{unit};
			line-height:{amt_in_words_line_spacing}{unit}; word-wrap: break-word;">
			{amount_in_words}
		</span>
		<span style="top:{amt_in_figures_from_top_edge}{unit}; left:{amt_in_figures_from_left_edge}{unit};
			position: absolute; min-width: 4cm;">
			{amount_in_figures}
		</span>{extras}
	</div>
</div>
"""

# Parts of the check that the Settings tab turns on. Each takes its own position.
PAYEE_ADDRESS = """
		<span style="top:{top}{unit}; left:{left}{unit}; position: absolute; line-height: 1.3;">
			{{{{ us_check_payee_address(doc) }}}}
		</span>"""

MEMO = """
		<span style="top:{top}{unit}; left:{left}{unit}; width:{width}{unit}; position: absolute;
			white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
			{{{{ us_check_memo(doc, "{source}") }}}}
		</span>"""

MEMO_SOURCES = ("Supplier Invoice Numbers", "Remarks")

# The template accepts only a private file URL without quotes or braces, so it is safe here.
SIGNATURE = """
		<img src="{url}" alt="" style="top:{top}{unit}; left:{left}{unit}; width:{width}{unit}; position: absolute;">"""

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

UNITS = {"Centimeters": "cm", "Inches": "in"}

STUB_REFERENCES = {
	"Document Name": 'row.reference_name or ""',
	"Supplier Invoice No": 'row.bill_no or row.reference_name or ""',
}

FONTS = {
	"Arial": "Arial, sans-serif",
	"Courier New": "'Courier New', monospace",
	"Helvetica": "Helvetica, Arial, sans-serif",
	"Times New Roman": "'Times New Roman', serif",
	"Verdana": "Verdana, sans-serif",
}

AMOUNT_IN_WORDS = {
	"System Format": "{{ frappe.utils.money_in_words(doc.base_paid_amount or doc.base_received_amount) }}",
	"Dollars and xx/100": "{{ us_check_amount_in_words(doc.base_paid_amount or doc.base_received_amount) }}",
}

# Asterisks after the words fill the rest of their last line. A hidden copy of the words sets
# the height, so the asterisks that run on to a further line are cut off.
PROTECTED_WORDS = """<span style="display:block; position:relative; overflow:hidden;">
				<span style="visibility:hidden;">{words}</span>
				<span style="position:absolute; top:0; left:0; right:0;">{words}
					<span style="word-break:break-all;">{asterisks}</span></span>
			</span>"""

# The formatdate formats of the Date Format options. System Format passes none.
DATE_FORMATS = {"MM/DD/YYYY": "mm/dd/yyyy", "Month D, YYYY": "MMMM d, yyyy"}

# Moves the whole print by the offsets of the template.
PAGE = """<div style="position:relative; left:{horizontal_offset}{unit}; top:{vertical_offset}{unit};">
{content}</div>
"""


def make_print_format_html(template) -> str:
	"""Return the Jinja of the check Print Format for a US Check Print Template."""
	return CheckLayout(template).make_html()


class CheckLayout:
	"""The Jinja of a check Print Format, made from the settings of a US Check Print Template."""

	def __init__(self, template):
		self.template = template
		self.unit = UNITS.get(template.unit, "cm")

	def make_html(self) -> str:
		stubs = self.template.stubs or "Above and Below"
		content = self.make_check()
		if stubs in ("Above and Below", "Above"):
			content = self.make_stub(self.template.table_1_distance_from_top_edge) + content
		if stubs in ("Above and Below", "Below"):
			content += self.make_stub(self.template.table_2_distance_from_top_edge)
		return PAGE_STYLE + PAGE.format(
			horizontal_offset=self.template.horizontal_offset or 0,
			vertical_offset=self.template.vertical_offset or 0,
			unit=self.unit,
			content=content,
		)

	def make_stub(self, top) -> str:
		return STUB_TABLE.format(
			top=top or 0,
			unit=self.unit,
			reference=STUB_REFERENCES.get(self.template.stub_reference) or STUB_REFERENCES["Document Name"],
			amount_field="total_amount" if self.template.stub_shows_invoice_total else "allocated_amount",
		)

	def make_check(self) -> str:
		positions = {field: self.template.get(field) or 0 for field in POSITION_FIELDS}
		positions["starting_position_from_top_edge"] = (
			self.template.starting_position_from_top_edge or 0
			if self.template.cheque_size in FULL_PAGE_SIZES
			else 0
		)
		return CHECK.format(
			unit=self.unit,
			text_style=self.get_text_style(),
			date_format=self.get_date_format_argument(),
			amount_in_words=self.get_amount_in_words(),
			amount_in_figures=self.get_amount_in_figures(),
			extras=self.make_extras(),
			**positions,
		)

	def make_extras(self) -> str:
		extras = ""
		if self.template.print_payee_address:
			extras += PAYEE_ADDRESS.format(
				top=self.template.payee_address_from_top_edge or 0,
				left=self.template.payee_address_from_left_edge or 0,
				unit=self.unit,
			)
		if self.template.print_memo:
			extras += MEMO.format(
				top=self.template.memo_from_top_edge or 0,
				left=self.template.memo_from_left_edge or 0,
				width=self.template.memo_width or 0,
				source=self.template.memo_source
				if self.template.memo_source in MEMO_SOURCES
				else MEMO_SOURCES[0],
				unit=self.unit,
			)
		if self.template.signature:
			extras += SIGNATURE.format(
				url=self.template.signature,
				top=self.template.signature_from_top_edge or 0,
				left=self.template.signature_from_left_edge or 0,
				width=self.template.signature_width or 0,
				unit=self.unit,
			)
		return extras

	def get_text_style(self) -> str:
		style = ""
		if font := FONTS.get(self.template.font_family):
			style += f" font-family:{font};"
		if self.template.font_size:
			style += f" font-size:{int(self.template.font_size)}pt;"
		return style

	def get_amount_in_words(self) -> str:
		words = AMOUNT_IN_WORDS.get(self.template.amount_in_words_format) or AMOUNT_IN_WORDS["System Format"]
		if not self.template.protect_amount:
			return words
		return PROTECTED_WORDS.format(words=words, asterisks="*" * 200)

	def get_amount_in_figures(self) -> str:
		show_symbol = self.template.show_currency_symbol
		if show_symbol and not self.template.protect_amount:
			return '{{ doc.get_formatted("base_paid_amount") or doc.get_formatted("base_received_amount") }}'
		return f"{{{{ us_check_amount_in_figures(doc, {bool(show_symbol)}, {bool(self.template.protect_amount)}) }}}}"

	def get_date_format_argument(self) -> str:
		date_format = DATE_FORMATS.get(self.template.date_format)
		return f', "{date_format}"' if date_format else ""
