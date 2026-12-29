# Coop Status Inventory (Verified from Termux)

- **Coop Free Phone / Video (`~/coop/phone_video`)**: LIVE locally on `127.0.0.1:8790` (`server.py`) and tunneled via `cloudflared` (`https://float-open-historic-chair.trycloudflare.com`). Needs restart guard + `calls.db` retention check + 2-device WebRTC test.
- **Coop Connect / CCN-01 (`~/coop/app/coop_connect/`, station `COOP-777891CA9225`)**: READ-ONLY / UNVERIFIED. `ccn01_controller.py`, `ccn01_diagnostic.py`, and `ccn01_monitor.py` only run `ip`/DNS checks and report `radio_station_hardware: NOT_VERIFIED`, `deployment_status: NOT_DEPLOYED`. No ISP partnership, AP control, or public app-store listing verified.
- **Coop TV / Cable (Broadcast)**: UNVERIFIED / SCATTERED. `coop_broadcast_manager_mvp.zip` not found; related scripts and zips exist across `~/coop`, `~/coop/app`, `~/coop/outbox`, and `~/downloads`.
