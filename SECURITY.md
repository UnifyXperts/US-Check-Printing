# Security Policy

## Supported Versions

We fix security problems in the latest release of the `version-16` branch, and in `develop`.

## Report a Problem

Do not open a public issue, a discussion or a pull request for a security problem.

1. Open the **Security** tab of this repository, and click **Report a vulnerability**.
2. If you cannot use the form, send an email to support@unifyxperts.com.

Tell us:

- The version or the commit that you tested.
- The steps that show the problem.
- What an attacker can do with it.

We reply to your report, and we tell you when the fix is released. Do not publish the problem until the fix is released.

## Areas to Check

A check is a payment, so these parts of the app matter most:

- The signature image. The template accepts only a private file, so only users who can read the template see it.
- The check Print Format. It is Jinja that the app builds from the template. Only numbers and fixed choices go into it. The payee name, address and memo are escaped when the check prints.
- `create_or_update_cheque_print_format`. It accepts only POST, and needs write permission on the template.
- The templates. Only Accounts Manager and System Manager can change them.
