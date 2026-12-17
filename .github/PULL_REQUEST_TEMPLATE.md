## Summary

<!-- What changed and why, in two or three sentences. Link the issue if there is one. -->

## Verification (commands and redacted results)

<!--
Include each command, exit status and relevant test summary. Use synthetic
examples. Remove private paths, personal details, secrets and team profiles.
Run the checks that apply.

  python3 -m compileall -q tools adapters engine tests
  python3 -m unittest discover -s tests -t .
  python3 tools/repo/skills/skills.py lint engine packs labs
  python3 tools/repo/skills/skills.py registry --check
  python3 adapters/generate.py --check
  python3 tools/repo/site/build.py --check
  claude plugin validate --strict PLUGIN_DIR    (each plugin you changed)
-->

```text

```

## Leak gate output

<!--
Run the CI check after staging your intended changes. It includes fixtures
unless their exact contents match a reviewed exception. Share only status
and counts. Report sensitive findings privately through SECURITY.md.

  python3 .github/scripts/check_public_files.py
  python3 tools/repo/leakgate/leakgate.py bench
-->

```text

```

## Eval Δ (if skills changed)

<!--
For each changed skill, use a redacted summary or write "Unmeasured" if no
eval ran. PR checks do not run model evals. Never paste raw results or
model names. If no skill changed, write "No skills changed".
-->

| Skill | With-skill score | Δ vs no skill | Runs per arm | Date |
| --- | --- | --- | --- | --- |
|  |  |  |  |  |

## Checklist

- [ ] CI is green, or each red job is explained above.
- [ ] Tests cover the change, including at least one failure case.
- [ ] `CHANGELOG.md` has an entry under "Unreleased" if behavior changed.
- [ ] Nothing private is added: no names, email addresses, home-directory paths, keys or model identifiers.
