<img src="./us_check_printing/public/images/logo.svg" alt="US Check Printing logo" width="64" align="left"/>

# US Check Printing

**Print US checks and their stubs from ERPNext payments, placed to fit your own check paper.** A Frappe app for ERPNext v16 by UnifyXperts.

[![CI](https://github.com/UnifyXperts/US-Check-Printing/actions/workflows/ci.yml/badge.svg?branch=version-16&event=push)](https://github.com/UnifyXperts/US-Check-Printing/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/UnifyXperts/US-Check-Printing)](https://github.com/UnifyXperts/US-Check-Printing/releases)
[![License: GPL v3](https://img.shields.io/badge/License-GPL_v3-blue.svg)](license.txt)

[User guide](https://github.com/UnifyXperts/US-Check-Printing/wiki) · [Install](#install) · [Releases](https://github.com/UnifyXperts/US-Check-Printing/releases) · [Report a problem](https://github.com/UnifyXperts/US-Check-Printing/issues/new/choose)

---

## From payment to printed check

1. Make a **US Check Print Template** for each bank account's check paper. Enter where the date, payee, amount and check number print.
2. Click **Create Print Format**. The template makes a Print Format for Payment Entry with the bank's name.
3. Open a submitted **Payment Entry** of type Pay, and print it with that Print Format.

The check prints with a stub above it, below it, or both. The stub lists the invoices that the check pays. Saving the template updates its Print Format, so the next check uses the new settings.

The templates are in the **Setup** section of the **Accounting** sidebar.

## Next to ERPNext's Cheque Print Template

ERPNext has its own Cheque Print Template. This app is made for US checks and the paper that US banks and check printers sell:

| Area | What this app adds |
| --- | --- |
| Stubs | A stub above or below the check, or both, with the invoices paid, the supplier's own invoice numbers and the totals |
| Amount | The US form "One Thousand Two Hundred Thirty-Seven and 05/100", and asterisks that fill the empty space, so no one can add to the amount |
| Paper | Distances in inches or centimeters, and an offset that moves the whole print for a printer that prints off its mark |
| Envelope | The payee's address, placed for a window envelope |
| Extras | A memo line, a signature image, a font and a date format |

## Settings

The **Layout** tab holds the positions of the check fields and the stubs. The **Settings** tab holds the rest. Every option starts off, or at the value that prints as a plain check.

| Section | Settings |
| --- | --- |
| Alignment | Unit, Horizontal Offset, Vertical Offset |
| Text | Font, Font Size, Date Format |
| Amount | Amount in Words Format, Show Currency Symbol, Fill Empty Space with Asterisks |
| Payee Address | Print Payee Address, and its position |
| Memo | Print Memo, Memo Text (supplier invoice numbers or remarks), and its position |
| Signature | Signature image, and its position and width |
| Stub | Print Stubs, Reference Column, Show Invoice Total in Amount Column |

## Requirements

- Frappe v16 and ERPNext v16
- Python 3.14

## Install

```bash
bench get-app https://github.com/UnifyXperts/US-Check-Printing --branch version-16
bench --site <site> install-app us_check_printing
```

Uninstalling the app deletes the check Print Formats it made, because they call the app's print functions.

## Roles

| Role | Can do |
| --- | --- |
| Accounts Manager, System Manager | Make and change templates, and create their Print Formats |
| Accounts User | Read the templates and print checks with them |

The signature image must be a private file. Only users who can read the template see it, and a PDF shows it only to them.

## Troubleshooting

| Problem | What to do |
| --- | --- |
| The whole check prints too far left, right, up or down | Set the Horizontal Offset and Vertical Offset on the Settings tab. They move everything at once. |
| One field prints in the wrong place | Change its distances on the Layout tab, and print a test check on plain paper held over a check. |
| The amount in words runs off the line | Make its Width larger, or its font smaller. |
| "Print Format Name Taken" | A Print Format with the bank's name already exists for another DocType. Rename that Print Format. |
| "Signature Not Private" | Remove the image, and attach it again with **Is Private** checked. |

## User guide

The [wiki](https://github.com/UnifyXperts/US-Check-Printing/wiki) has the full guide: setting up a template, measuring check paper, every setting, and printing.

## Develop

Contributions are welcome. [CONTRIBUTING.md](CONTRIBUTING.md) explains how to set up a test site, run the tests and send a pull request. To report a security problem, see [SECURITY.md](SECURITY.md).

## License

GPL-3.0. See [license.txt](license.txt).
