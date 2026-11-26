# Local backup and monitoring

The one-click launcher also starts monitor.py. It makes an initial backup, then a snapshot every hour while the laptop and monitor remain running. If the laptop was off, it catches up when started again. Files are in the runtime backups directory.

Retention: latest 24 snapshots plus the newest snapshot per day, with a maximum age of seven days. These are local ZIP files, not off-device backups.

Each ZIP contains a consistent SQLite snapshot, private templates/engine, numbering counters only from the shared special-contract database, application code, public templates and privacy configuration. Other legacy-service customer records are excluded from new snapshots. The manifest records SHA-256 hashes. token.dpapi, logs, and other runtime credentials are excluded.

Recovery rehearsal: verify the ZIP with operations.verify_backup, then write runtime/companies.sqlite3 from the ZIP into a separate empty test directory and run PRAGMA quick_check. Never overwrite the active database during a rehearsal.

Real recovery: stop bot, Mini App and monitor; preserve the existing runtime first; choose and verify the backup; restore the main database and code into an isolated directory. Reconfigure paths in special-config.json and recreate the encrypted token on the destination Windows account. The special numbering database is shared with the older contract service: do not overwrite a live numbering database or roll its counters backwards. Reconcile numbering with that service before activation. Start one bot instance and check private document ownership and the archive channel.

Health checks cover bot polling freshness, local Mini App, public HTTPS tunnel and backup errors. A service problem must appear in three consecutive checks before an alert. One recovery message follows restoration. Repeated identical internal error messages are limited to one per 15 minutes. Telegram delivery requires the alert-channel configuration and bot posting permission. A Telegram outage can delay alerts. A powered-off laptop cannot send alerts.

events.jsonl contains source, exception type, timestamp and numeric HTTP status only. It rotates at 1 MB. Error messages, token-bearing URLs and document content are not logged.

Privacy: keep privacy-config.json when restoring so the consent gate remains enabled. Before starting service after recovery, run retention.maintain on the restored copy and reconcile outstanding erasure/withdrawal requests with the operator. Older backups can contain data already removed from the live database. Test restore copies must also be removed when no longer needed. Telegram channel copies require manual management and cannot be promised the same automatic deletion deadline.
