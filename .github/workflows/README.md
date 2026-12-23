# CI workflow

The GitHub Actions checks run on the hosted Ubuntu 24.04 64-bit runner.
This is a Linux CI environment, not physical Raspberry Pi hardware or an ARM
runner.

| Trigger | Actions performed | Explanation |
|---|---|---|
| Local commit | When installed with `pre-commit install`, the local hook runs Ruff linting/formatting, TOML/YAML validation, end-of-file and whitespace checks, Codespell, and README table-of-contents maintenance. Proselint and Lychee's external URL check are available only as manual hooks. | Fast checks give feedback before changes are pushed. Tests and package builds are not run by the local hooks. Run the optional URL check with `pre-commit run --hook-stage manual lychee --all-files`. |
| Pull request | Runs workflow syntax/security checks (`actionlint` and `zizmor`), an offline local Markdown-link/anchor check, pre-commit, pytest with coverage on Python 3.11, 3.12, 3.13, and 3.14, the DGB startup smoke test in that matrix, Python 3.13 MQTT startup/configuration smoke tests against local Mosquitto, and a wheel/source distribution build with `twine check`. The Python 3.13 test job adds a coverage summary. | These checks are intended to be required before merging. The summary is written to the workflow job only; it does not post a PR comment. The action currently tracks `main` and is intentionally not pinned to a SHA yet. External URLs are not queried by CI. The MQTT smoke observes DGB behaviour; no Home Assistant, real GPIO, public broker, or broker authentication is used. |
| Push to `main` | The separate `Coverage report` workflow runs pytest on Python 3.13, retains its `.coverage` data briefly, and publishes the informational badge and coverage report to the `python-coverage-comment-action-data` branch. | This runs after changes land on `main`; the existing PR validation jobs remain read-only and PR-triggered. No coverage threshold is enforced. |
| Manual release preparation | After creating a GitHub Release as a draft, run `Prepare draft release assets` from the default branch with the matching tag. It finds the draft by its release record and requires its existing tag or draft target to resolve to the SHA of the default-branch workflow run. Tests and the single build check out that workflow SHA directly, and the package version is checked against the release tag. If GitHub has not created the tag ref yet, the workflow pins the draft to the validated SHA before uploading assets. The upload job accepts only missing or byte-identical assets, refuses unexpected or mismatched assets, and verifies the uploaded asset sizes and SHA-256 digests. | Only the upload job has `contents: write`; it never publishes the Release. Review the draft after the workflow succeeds, then publish it manually in GitHub. |
| Published GitHub Release | Verifies the attached wheel and source distribution by downloading, installing, and importing them. | The read-only verifier runs after publication; it does not create or upload release assets. |
| Python 3.13 test job | Saves the coverage XML report as the `coverage-report-python-3.13` workflow artifact for 30 days. | Coverage is retained for inspection without granting CI permission to write to the repository or README. |

The smoke broker is temporary and uses Mosquitto's default anonymous,
localhost-only listener. Authentication is intentionally not tested: the smoke
tests observe the MQTT discovery messages produced by DGB.

Repository branch protection and required-check settings are configured separately
from this workflow. Normal pull request merges to `main` require an approval,
Code Owner review, and the required PR checks. The `protect main` ruleset limits
its administrator bypass to pull requests; it does not permit direct pushes to
`main`. `.github/CODEOWNERS` assigns workflow changes and itself to
`@jvanoosterhout`. The `v*` tag ruleset is configured separately.

The CI workflow runs validation on pull requests and verifies assets on published
Releases; it does not run on ordinary branch or tag pushes. The separate coverage
workflow runs only on pushes to `main`, after changes have merged. Its publisher
job uses `contents: write` only to update the generated badge/report branch; the
test job is read-only and the token is passed only to the coverage publishing
action. The `python-coverage-comment-action-data` branch must not be protected;
the action creates it on its first successful run. Release preparation is started
manually after creating a draft Release, and the draft must be published manually
after the assets have been attached. Action references use full commit SHAs, with
the upstream version in a comment. `.github/dependabot.yml` schedules monthly
updates for GitHub Actions and Python dependencies, so reviewable update pull
requests can keep these pins current.
