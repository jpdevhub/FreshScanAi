# Reviewing FreshScan AI contributions

## Establish the baseline

Use Node 20.19+ or 22.12+ and Python 3.12+. Start from a clean checkout of current
`main`. Install frontend dependencies with `npm ci`, create and activate a Python
virtual environment, and install the lightweight backend review dependencies:

```sh
python -m pip install -r backend/requirements-ci.txt
npm run check
```

The runner finds `.venv/Scripts/python.exe` on Windows, `.venv/bin/python` on
macOS/Linux, or a system Python 3.12+. Set `FRESHSCAN_PYTHON` to an interpreter path
when the review environment lives elsewhere. It never installs dependencies or
changes branches. Backend checks run with empty Supabase credentials and auth
bypass disabled. PyTorch, model downloads, and live service access are unnecessary
for this baseline.

| Command | Purpose |
| --- | --- |
| `npm run check` | Frontend lint/build, backend Ruff, every test in `backend/tests/` |
| `npm run check:frontend` | Frontend lint/build only |
| `npm run check:backend` | Backend Ruff and isolated tests only |
| `npm run check:services` | Read-only deployed health and market contracts |

Service checks use production by default. Set `FRESHSCAN_API_BASE` to check another
instance. They do not sign in, upload images, insert scans, or prove model accuracy.

## Review one contribution

1. Verify the linked issue, assignment, acceptance criteria, scope, and current
   reviewed commit. Inspect the diff before running contributor code. Keep unrelated
   features and generated files out of the PR.
2. Compare against current `main`. If it conflicts, request a rebase. Preserve the
   contributor's authorship and work outside an unrelated local working branch.
3. Run `npm run check` on the proposed integration. For failures already present on
   `main`, record a reproducible baseline instead of attributing them to the author.
4. Verify the affected user flow. UI changes need desktop/mobile evidence and
   loading/error/empty states. Backend behavior needs regression tests. Include new
   lightweight tests under `backend/tests/` so CI discovers them.
5. For schema changes, identify the fresh-install and existing-deployment migration
   paths, apply them to a disposable local database, and verify queries and access
   rules. Do not assume a successful HTTP health check proves schema compatibility.
6. For AI changes, require versioned fixtures and model-output evidence. Keep demo
   and client-reported values separate from verified predictions. Test unavailable
   models and failed persistence, not only successful inference.
7. Record findings against the reviewed commit. Re-run checks after fixes or a
   changed base. Approve only when the acceptance criteria are satisfied.

Follow [SECURITY.md](../SECURITY.md) for sensitive findings. Never copy production
credentials into a PR, test fixture, workflow log, or review comment. Fork CI must
not receive production secrets or use a privileged PR event to run contributor code.

## Merge and verify

Require an independent approval and successful `Frontend Lint`, `Frontend Build`,
`Backend Lint and Tests`, and `check-issue` results. Check that unresolved review
requests have actually been addressed. A Vercel authorization failure needs to be
distinguished from a compilation failure; record infrastructure limitations clearly.

The linked-issue check verifies that an issue exists in this repository. Template
comments, fenced examples, checklist lines, and PR numbers do not satisfy it.
Maintainers still verify that the contribution actually addresses the issue.

Use the exact reviewed head to prevent a new unreviewed commit from being merged:

```sh
gh pr merge NUMBER --repo jpdevhub/FreshScanAi --squash --match-head-commit REVIEWED_SHA
```

Do not use an administrative bypass to merge the maintainer's own readiness PR.
The repository requires another reviewer for that change. Keep branch rules intact.

After a backend merge, inspect the main CI deployment job and the Hugging Face
runtime revision, confirm models are loaded, and run `npm run check:services`.
Changes involving authentication or persistence also need an approved test account
and a scan-to-history round trip in the appropriate environment.

## Known readiness limits

- [#190](https://github.com/jpdevhub/FreshScanAi/issues/190): a frontend behavior-test
  harness is still needed. Lint/build do not replace UI verification.
- [#191](https://github.com/jpdevhub/FreshScanAi/issues/191): reconcile the master
  schema with Supabase migrations before calling a fresh local database verified.
- [#181](https://github.com/jpdevhub/FreshScanAi/issues/181): Windows/WSL setup fixes
  need platform evidence. The review runner supports both interpreter layouts, but
  does not validate the full application setup on another operating system.

Treat these as explicit review constraints; do not mark an affected PR ready based
only on an unrelated green smoke test.
