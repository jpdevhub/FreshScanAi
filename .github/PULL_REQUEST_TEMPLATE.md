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
- [ ] `npm run check` passes (frontend lint/build, backend Ruff, and every test in `backend/tests/`)
- [ ] UI changes include desktop/mobile evidence and loading/error/empty states
- [ ] Schema changes include a migration and a verified rollout order
- [ ] No `.env` files, API keys, secrets, model weights, or `__pycache__` in this diff
- [ ] Branch is rebased on `main`, not merged
- [ ] PR description links to an existing issue using Closes, Fixes, or Refs
