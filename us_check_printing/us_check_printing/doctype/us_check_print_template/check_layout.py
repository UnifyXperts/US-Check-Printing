# Copyright (c) 2026, UnifyXperts and contributors
# For license information, please see license.txt

"""The Jinja of the check Print Format, made from the positions of a US Check Print Template.

The result is itself a Jinja template. Python's str.format fills in the positions, so the Jinja
braces of the print are doubled in the parts that it formats.
"""

import json
import re

from frappe.utils import cint, flt

from us_check_printing.check_values import get_value_options

# The margins go only on paper. On screen, Frappe centers the page of the print preview with them.
PAGE_STYLE = """<style>
@page {
    size: auto;
    margin: 0mm !important;
}

html, body, .print-format, .page-break {
    padding: 0 !important;
}

@media print {
    html, body, .print-format, .page-break {
        margin: 0 !important;
    }
}
</style>
"""

# The stub, as US remittance stubs print it: the date and payee, the documents the check pays and
# the check amount. The bank line prints lower down, with the check number on the last stub.
# The side margins keep the columns off the paper edge, where a printer cannot print.
STUB = """<div style="position:absolute; top:{top}{unit}; left:0.3in; right:0.65in; font-size:11px;">
	<div style="font-weight:bold; padding-left:0.3in;">
		{{{{ check.date }}}}&nbsp;&nbsp;&nbsp;&nbsp;{{{{ check.payee }}}}
	</div>
	<table style="width:100%; border-collapse:collapse; margin-top:0.12in; font-size:11px;">
		<thead>
			<tr>
				<th style="text-align:center;">Date</th>
				<th style="text-align:left;">Doc Type</th>
				<th style="text-align:left;">Reference</th>
				<th style="text-align:left;">Supplied By</th>
				<th style="text-align:right;">Original Amt.</th>
				<th style="text-align:right;">Balance Due</th>
				<th style="text-align:right;">Payment</th>
			</tr>
		</thead>
		<tbody>
			{{% for row in check.references %}}
			<tr>
				<td style="text-align:center;">{{{{ row.date }}}}</td>
				<td>{{{{ row.doc_type }}}}</td>
				<td>{{{{ row.reference }}}}</td>
				<td>{{{{ row.supplied_by }}}}</td>
				<td style="text-align:right;">{{{{ row.original_amount }}}}</td>
				<td style="text-align:right;">{{{{ row.balance_due }}}}</td>
				<td style="text-align:right;">{{{{ row.payment }}}}</td>
			</tr>
			{{% endfor %}}
			<tr>
				<td colspan="5"></td>
				<td style="text-align:right; padding-top:0.12in;">Check Amount</td>
				<td style="text-align:right; padding-top:0.12in;">{{{{ check.check_amount }}}}</td>
			</tr>
		</tbody>
	</table>
	<div style="position:absolute; top:{footer_top}{unit}; left:0; right:0; display:flex;">
		<b style="padding-left:0.55in; flex:1;">{{{{ check.bank_line }}}}</b>{check_number}
	</div>
</div>
"""

STUB_CHECK_NUMBER = """
		<span style="width:2.4in;">Check Number:</span><span style="width:1in; text-align:right;">{{ check.check_number }}</span>"""

# No field sets a min-width. A field that runs past the paper edge makes the page wider than the
# paper, and the browser then shrinks the whole print to fit, which moves every field off the check.
CHECK = """<div style="position: relative; top:{starting_position_from_top_edge}{unit};">
	<div style="width:{cheque_width}{unit};height:{cheque_height}{unit};">
		<span style="top:{date_dist_from_top_edge}{unit}; left:{date_dist_from_left_edge}{unit}; position: absolute;">
			{{{{ check.date }}}}
		</span>
{check_number}		<span style="top:{payer_name_from_top_edge}{unit}; left:{payer_name_from_left_edge}{unit};
			position: absolute; white-space: nowrap;">
			{{{{ check.payee }}}}
		</span>
		<span style="top:{amt_in_words_from_top_edge}{unit}; left:{amt_in_words_from_left_edge}{unit};
			position: absolute; display: block; width: {amt_in_word_width}{unit};
			line-height:{amt_in_words_line_spacing}{unit}; word-wrap: break-word;">
			{amount_in_words}
		</span>
		<span style="top:{amt_in_figures_from_top_edge}{unit}; left:{amt_in_figures_from_left_edge}{unit};
			position: absolute; white-space: nowrap;">
			{{{{ check.amount_in_figures }}}}
		</span>{extras}
	</div>
</div>
"""

# The check number. Check stock with the number printed on it needs none, so the Settings tab turns
# it off. The last stub prints the check number either way.
CHECK_NUMBER = """		<span style="top:{top}{unit}; left:{left}{unit}; position: absolute; white-space: nowrap;">
			{{{{ check.check_number }}}}
		</span>
"""

# Parts of the check that the Settings tab turns on. Each takes its own position.
PAYEE_ADDRESS = """
		<span style="top:{top}{unit}; left:{left}{unit}; position: absolute; line-height: 1.3;">
			{{{{ check.payee_address }}}}
		</span>"""

MEMO = """
		<span style="top:{top}{unit}; left:{left}{unit}; width:{width}{unit}; position: absolute;
			white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
			{{{{ check.memo }}}}
		</span>"""

# A signature prints only from a private file URL without quotes or braces, so it is safe here.
SIGNATURE_URL = re.compile(r"/private/files/[^\"'<>{}%]+")
SIGNATURE = """
		<img src="{url}" alt="" style="top:{top}{unit}; left:{left}{unit}; width:{width}{unit}; position: absolute;">"""

POSITION_FIELDS = (
	"cheque_width",
	"cheque_height",
	"date_dist_from_top_edge",
	"date_dist_from_left_edge",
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

FONTS = {
	"Arial": "Arial, sans-serif",
	"Courier New": "'Courier New', monospace",
	"Helvetica": "Helvetica, Arial, sans-serif",
	"Times New Roman": "'Times New Roman', serif",
	"Verdana": "Verdana, sans-serif",
}

WORDS = "{{ check.amount_in_words }}"

# Asterisks after the words fill the rest of their last line. A hidden copy of the words sets
# the height, so the asterisks that run on to a further line are cut off.
PROTECTED_WORDS = """<span style="display:block; position:relative; overflow:hidden;">
				<span style="visibility:hidden;">{words}</span>
				<span style="position:absolute; top:0; left:0; right:0;">{words}
					<span style="word-break:break-all;">{asterisks}</span></span>
			</span>"""

# The Print Format collects the values of the Payment Entry, then prints the body.
VALUES = "{{% set check = us_check_values(doc, {options}) %}}\n"

# Moves the whole print by the offsets of the template.
PAGE = """<div style="position:relative; left:{horizontal_offset}{unit}; top:{vertical_offset}{unit};{text_style}">
{content}</div>
"""


def make_print_format_html(template) -> str:
	"""Return the Jinja of the check Print Format for a US Check Print Template."""
	return CheckLayout(template).make_html()


class CheckLayout:
	"""The Jinja of a check print, made from the settings of a US Check Print Template.

	The body prints the values in `check`, which check_values.py collects. It holds only numbers
	and fixed text from this file, so rendering it with Jinja is safe.
	"""

	def __init__(self, template):
		self.template = template
		self.unit = UNITS.get(template.unit, "cm")

	def make_html(self) -> str:
		options = json.dumps(get_value_options(self.template))
		return PAGE_STYLE + VALUES.format(options=options) + self.make_body()

	def make_body(self) -> str:
		stubs = self.template.stubs or "Above and Below"
		above = stubs in ("Above and Below", "Above")
		below = stubs in ("Above and Below", "Below")
		content = self.make_check()
		if above:
			content = self.make_stub(self.distance("table_1_distance_from_top_edge"), not below) + content
		if below:
			content += self.make_stub(self.distance("table_2_distance_from_top_edge"), True)
		return PAGE.format(
			horizontal_offset=self.distance("horizontal_offset"),
			vertical_offset=self.distance("vertical_offset"),
			unit=self.unit,
			text_style=self.get_text_style(),
			content=content,
		)

	def make_stub(self, top, with_check_number: bool) -> str:
		return STUB.format(
			top=top,
			unit=self.unit,
			footer_top=self.distance("stub_footer_from_top"),
			check_number=STUB_CHECK_NUMBER if with_check_number else "",
		)

	def make_check(self) -> str:
		positions = {field: self.distance(field) for field in POSITION_FIELDS}
		positions["starting_position_from_top_edge"] = (
			self.distance("starting_position_from_top_edge")
			if self.template.cheque_size in FULL_PAGE_SIZES
			else 0
		)
		return CHECK.format(
			unit=self.unit,
			check_number=self.make_check_number(),
			amount_in_words=self.get_amount_in_words(),
			extras=self.make_extras(),
			**positions,
		)

	def make_check_number(self) -> str:
		if not self.template.print_check_number:
			return ""
		return CHECK_NUMBER.format(
			top=self.distance("check_ref_dist_from_top_edge"),
			left=self.distance("check_ref_dist_from_left_edge"),
			unit=self.unit,
		)

	def make_extras(self) -> str:
		extras = ""
		if self.template.print_payee_address:
			extras += PAYEE_ADDRESS.format(
				top=self.distance("payee_address_from_top_edge"),
				left=self.distance("payee_address_from_left_edge"),
				unit=self.unit,
			)
		if self.template.print_memo:
			extras += MEMO.format(
				top=self.distance("memo_from_top_edge"),
				left=self.distance("memo_from_left_edge"),
				width=self.distance("memo_width"),
				unit=self.unit,
			)
		if self.template.signature and SIGNATURE_URL.fullmatch(self.template.signature):
			extras += SIGNATURE.format(
				url=self.template.signature,
				top=self.distance("signature_from_top_edge"),
				left=self.distance("signature_from_left_edge"),
				width=self.distance("signature_width"),
				unit=self.unit,
			)
		return extras

	def distance(self, field: str) -> float:
		"""Return a distance of the template as a number.

		The preview passes the unsaved form, where a field can hold text. The layout is Jinja, so
		only numbers may go into it.
		"""
		return flt(self.template.get(field))

	def get_text_style(self) -> str:
		style = ""
		if font := FONTS.get(self.template.font_family):
			style += f" font-family:{font};"
		if self.template.font_size:
			style += f" font-size:{cint(self.template.font_size)}pt;"
		return style

	def get_amount_in_words(self) -> str:
		if not self.template.protect_amount:
			return WORDS
		return PROTECTED_WORDS.format(words=WORDS, asterisks="*" * 200)
