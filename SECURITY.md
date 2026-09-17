# Security and operations

Keep this repository private. API calls use fixed HTTPS origins, no redirects,
server cooldowns and bounded request counts. Source data is never executed.
The adoption collector retrieves tree metadata, not source-code file contents.
The Actions token is passed only to api.github.com, never to third-party websites.
HTML is escaped and CSV formulas neutralized. Data commits never force-push.

GitHub Actions consumes the account's applicable minutes/storage allowance.
This code does not purchase capacity, change billing limits or use model inference.
If GitHub blocks further runs, the history stays preserved but observations may gap.
For large multi-year histories migrate raw snapshots to object storage. Maintain backups.
