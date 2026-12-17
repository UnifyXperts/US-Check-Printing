## What Changes

<!-- What changes on the printed check or the stub. Name the setting if the change is an option. -->

## How You Tested It

<!-- The tests that you added or ran, and a test print, if the layout changed. -->

## Checklist

- [ ] The title starts with a conventional commit type, such as `feat:` or `fix:`.
- [ ] A new option is on the Settings tab of the template, and its default prints the check as before.
- [ ] The tests pass: `bench --site <site> run-tests --app us_check_printing`.
- [ ] `pre-commit run --all-files` passes.
- [ ] The user guide in the wiki is updated, if users see the change.
- [ ] A breaking change has a `BREAKING CHANGE:` footer that explains it.
