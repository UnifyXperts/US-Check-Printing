# Contributing to US Check Printing

Thank you for your help. This page tells you how to set up the app, how to test a change, and how to send it.

Everyone who takes part must follow the [Code of Conduct](CODE_OF_CONDUCT.md).

## Set Up

You need a bench with Frappe and ERPNext v16, and a site for tests.

1. Get the app:

   ```bash
   bench get-app https://github.com/UnifyXperts/US-Check-Printing --branch develop
   ```

2. Install the app on the test site:

   ```bash
   bench --site <site> install-app us_check_printing
   bench --site <site> set-config allow_tests true
   ```

3. Install the code checks:

   ```bash
   pip install pre-commit
   pre-commit install
   ```

## Make a Change

- Start a branch from `develop`.
- A new print option is a field on the **Settings** tab of **US Check Print Template**. Its default prints the check as before, so existing checks do not change.
- Every value that goes into the Print Format is a number or a choice from a fixed list. Text that a user types is read when the check prints, through a function in `print_helpers.py`, and is escaped there.
- Every Float field of the template is a distance. The unit conversion converts all of them.
- Add or change a test for each change. A bug fix gets a test that fails without the fix.
- Change the user guide in the [wiki](https://github.com/UnifyXperts/US-Check-Printing/wiki) when the change affects users. Say in the pull request which pages you changed.
- Make one commit for each logical change.

## Test

Run all the tests:

```bash
bench --site <site> run-tests --app us_check_printing
```

Run one module:

```bash
bench --site <site> run-tests --app us_check_printing --module us_check_printing.us_check_printing.doctype.us_check_print_template.test_check_layout
```

The tests make their own data, and roll it back after each test.

Run the code checks before you push:

```bash
pre-commit run --all-files
```

To see a layout change, print a Payment Entry with the template's Print Format on plain paper, and hold it over a check.

## Send a Pull Request

1. Push your branch, and open a pull request to `develop`.
2. Start the title with a conventional commit type: `feat`, `fix`, `perf`, `refactor`, `docs`, `style`, `test`, `build`, `ci`, `chore` or `revert`. For example: `fix: keep the memo on one line`.
3. Say what changes on the printed check, and how you tested it.

CI runs the code checks, the Frappe semgrep rules and all the tests. A maintainer merges the pull request after they pass.

## Releases

`develop` goes to `version-16` in a release pull request. A release reads the commit types:

- `fix:` gives a patch version.
- `feat:` gives a minor version.
- `feat!:`, or a `BREAKING CHANGE:` footer, gives a major version. Explain the change in the footer.
- The other types give no release.

After a release, the Marketplace workflow opens a pull request on `frappe/marketplace`. It lists the new version in Frappe's app registry, which Pilot reads. The registry checks the release and merges the pull request.

## Security

Do not report a security problem in a public issue. See [SECURITY.md](SECURITY.md).
