# FreshScan AI automation

## Running now

| Automation | Trigger | Purpose |
| --- | --- | --- |
| CI | Pull requests and pushes to `main` | Frontend lint/build, backend Ruff and every test under `backend/tests/` |
| Linked issue check | Pull requests to `main`, including edits and updates | Validate the PR body with a read-only token and no checkout; fork runs may need maintainer approval |
| Greetings | New issues and same-repository pull requests | Welcome contributors where the event token can write comments; fork PR greetings are skipped |
| Backend deployment | Backend changes merged into `main` | Push the backend subtree to Hugging Face Spaces after backend CI passes |
| Map data monitor | Daily at 03:17 UTC and manually | Check deployed health and market response contracts; fail visibly if unverified locations receive a trust score |

Dependency upgrades are reviewed and submitted through regular maintainer or contributor PRs. Check published security advisories when choosing their priority.

Run the map monitor locally with `python scripts/check-map-api.py`. Set `FRESHSCAN_API_BASE` to check a non-production instance.

For contribution reviews, install `backend/requirements-ci.txt` and run
`npm run check`. CI uses the same backend runner. Pull request CI runs supersede
older runs for that PR; main deployment runs are not cancelled by a new push.
See the [maintainer review guide](MAINTAINER_REVIEW.md) for the acceptance and
post-merge checklist.

The monitor validates API contracts and availability. It does not assert a minimum number of OpenStreetMap fish locations: OSM coverage varies by area. The map shows bundled Kolkata locations as **samples** if no vendor database is available. OpenStreetMap locations and samples have no FreshScan trust score.

## Good next automation tasks for contributors

1. Recalculate vendor trust metrics after a verified scan is saved, with idempotent updates and tests. Do not count client-submitted or demo scores as verified evidence.
2. Add a small, versioned model evaluation fixture and run regression checks when model code or weights change. Report accuracy and confidence drift rather than blocking on one sample.
3. Add map data provenance and deduplication so OSM locations can be reconciled with verified vendor records without merging unrelated businesses.

These need separate issue designs and maintainer review before implementation.
