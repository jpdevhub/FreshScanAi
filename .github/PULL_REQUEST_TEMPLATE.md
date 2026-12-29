<!--
  Please ensure you have read CONTRIBUTING.md before opening a PR.
-->

## Description

<!-- Provide a clear description of what this PR does and why it is needed. Link to the relevant issue (e.g., Closes #123). If it includes UI changes, please include screenshots here. -->

## Verification

<!-- List the commands you ran and the user flow you checked. Explain any checks you could not run. -->

## SWoC Season 7

<!-- Maintainer applies the programme label and one difficulty label after reviewing the actual work. Do not claim a difficulty from line count. -->

## Checklist

- [ ] `npm run lint` passes with no errors
- [ ] `npm run build` compiles without TypeScript errors
- [ ] Backend changes: `cd backend && python -m pytest tests/test_ci.py -v` passes, plus relevant tests for changed behavior
- [ ] No `.env` files, API keys, secrets, model weights, or `__pycache__` in this diff
- [ ] Branch is rebased on `main`, not merged
- [ ] PR description links to a GitHub issue (e.g., `Closes #123`)
