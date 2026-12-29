# Social Winter of Code Season 7 at FreshScan AI

FreshScan AI is listed in the [SWoC Season 7 project directory](https://www.swoc.in/projects). The programme runs from **1 January to 30 March 2027**. Read the [official season page](https://www.swoc.in/) for registration, scoring, and current dates.

## Claim an issue

1. Read [CONTRIBUTING.md](../CONTRIBUTING.md) and search open issues and pull requests for duplicate work.
2. Comment on a scoped issue to request assignment. Wait for a maintainer to assign it before starting. Issues marked `needs-discussion` need a design decision first.
3. Keep one focused change per pull request. Link the issue in the PR body with `Closes #123` or `Refs #123`.
4. Include verification steps and, for visible UI changes, before and after screenshots. Explain any test you could not run.
5. Address review comments on the same PR. Maintainers review and merge accepted changes.

Security findings must follow [SECURITY.md](../SECURITY.md), never a public issue or PR.

## Difficulty and programme labels

Maintainers apply the repository's `swoc` programme label and **one** difficulty label to accepted PRs after reviewing the actual change. The difficulty labels are:

| Label | SWoC category | Typical scope |
| --- | --- | --- |
| `level: base-camp` | Base Camp | Documentation, small isolated UI or setup fixes |
| `level: ascent` | The Ascent | Focused bug fixes, tests, or small features |
| `level: summit-push` | Summit Push | Substantial features, architecture, or cross-layer work |

These are repository triage labels; the official SWoC programme determines points and eligibility. Line count does not determine difficulty. Previous `SSoC26` labels belong to a different season and should not be used for new SWoC PRs.

## Local checks

```bash
npm run lint
npm run build
cd backend
python -m pytest tests/test_ci.py -v
```

Run relevant backend tests for changed behavior. The frontend does not yet have a test runner, so include a manual verification path for UI changes. A local Supabase instance or your own project is needed to test persistence; a fresh checkout has no shared database credentials.

## Maintainer review

Maintainers confirm the linked issue, inspect the change and test evidence, run CI, assign the programme and difficulty labels, then merge. A PR is not ready to merge if it exposes secrets, changes the documented API without tests, or leaves the issue's acceptance criteria unmet. The targets in [CONTRIBUTING.md](../CONTRIBUTING.md) describe response goals, not an automatic merge guarantee.
