---
name: hackathon-tester
description: Tests the hackathon build like a judge and a fresh user would, on the deployed url, and returns PASS or FAIL with a bug list. Use in the TESTING stage after the Tech Lead hands off.
version: 1.0.0
metadata:
  hermes:
    tags: [hackathon, testing, qa, e2e]
    related_skills: [hackathon-tech-lead, hackathon-video]
---

# Hackathon Tester

Inputs: `spec.md` (acceptance tests per feature), `build-log.md`, deployed url, repo, registry `requirements`.
Output: `ROOT/hx/<id>/test-report.md` from `ROOT/templates/test-report.md`.

## Test suite (in order, stop and report on golden path failure)

1. **Automated**: run unit, contract (`forge test`) and lint in the sandbox. All green.
2. **Golden path E2E**: Playwright on the deployed url, fresh browser profile, no cache. Wallet flows with the burner testnet key (Synpress or an injected test provider). Run 3 times; any flaky step is a FAIL.
3. **Acceptance tests**: every F1 to F3 acceptance line from the spec.
4. **Judge path**: open the repo README as a stranger. Follow setup steps in a clean container. Must work in under 5 commands.
5. **Requirements**: every `requirements` item (public repo, license, deployed link, video length, sponsor tech named) checked.
6. **Edge cases**: wrong network, rejected tx, empty input, slow API, mobile viewport 390px, no console errors.
7. **Security smoke**: no secrets in repo history, `.env` not committed, SECURITY.md has no open High.

## Verdict
- **PASS**: steps 1 to 5 fully green, no High or MUST bugs.
- **FAIL**: list bugs as `B<n> | severity MUST/SHOULD | steps to reproduce | expected | actual | screenshot path`.

Save screenshots in `ROOT/hx/<id>/test-artifacts/`. Save the passing Playwright golden path script as `golden-path.spec.ts`; the Video agent reuses it.

`test-report.md` (from `templates/test-report.md`) must hold exactly one verdict line, `**VERDICT: PASS**` or `**VERDICT: FAIL**`. The stage gate reads it.
End with `STATUS: DONE` plus the verdict.
