# Security and operations

This repository is public. The `data` branch holds only metadata about public
repositories (paths, tree and blob SHAs, repository metadata); no third-party
file contents are stored.

API calls use fixed HTTPS origins, no redirects, server cooldowns and bounded
request counts. Source data is never executed. The collector retrieves tree
metadata, not source-code file contents. The Actions token is passed only to
api.github.com, never to third-party websites. HTML is escaped and CSV formulas
are neutralized. Data commits never force-push.

The collection workflow runs on schedule, on manual dispatch and on pushes to
`main`. It is not triggered by pull requests, so code from forks never runs
with write access to the `data` branch. The test workflow that runs on pull
requests has read-only permissions and no secrets.

GitHub Actions consumes the account's applicable minutes/storage allowance.
This code does not purchase capacity, change billing limits or use model inference.
If GitHub blocks further runs, the history stays preserved but observations may gap.
For large multi-year histories migrate raw snapshots to object storage. Maintain backups.
