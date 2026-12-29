# Star Coop Weekly Closeout Checklist
1. Export cleared bank/processor activity (ACH, eCheck, wire, Cash App, PayPal).
2. Match payout_queue rows in coop.sqlite3; leave pending items unverified.
3. Settle only with a real tx_ref via your settlement script.
4. Tag unreferenced holds/anomalies as unverified_cashed_out or test_entry.
5. Keep rail_choice.json gitignored and .bak files in _backups/.
