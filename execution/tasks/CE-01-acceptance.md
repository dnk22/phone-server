# CE-01-ACCEPT — finish verification of existing connection manager

Status: READY for acceptance only once exact PR #12 candidate (or integrated dev) is checked out. No feature implementation. Owner authorization: 2026-12-29. Prior runtime head 76f58de1cc52450013218dca37d7b4ccf0068448; governance-only updates may follow. Verify actual SHA and runtime diff, don't assume merged.

## Existing evidence (do not rerun unchanged purely to fill logs)
Agent 23/23 PASS, Core non-DB 24/24 PASS, OpenAPI 69 paths/110 schemas PASS, real TLS/WSS smoke with simulated relay PASS (two trusted endpoints, bad Master/key and TLS rejected, identity preserved). No real Database/Automation relay or hardware acceptance; PR #12 exact evidence applies only if relevant inputs unchanged. PR #10's unverified browser/USB/LAN regression also remains tracked.

## Local Qwen acceptance work (no code edits)
1. Read the [CE contract](../../docs/project/connectivity-extensions.md), [Core setup](../../backend-master/fast-api/README.md#ce-01-verified-master-endpoint-fallback) and [Agent setup](../../device-agent/README.md#ce-01--verified-master-endpoint-fallback). Inspect dev/PR SHA, worktree and actual test prerequisites. Never print credentials.
2. Use the dedicated disposable PostgreSQL test instance/database named phone_server_test, via the existing [DB guide](../../deploy/postgresql/README.md). Verify exact host, port, database and isolated role before migration/seed/test; never point tests at phone production DB. Set APP_ENV=test and DATABASE_URL/MIGRATION_DATABASE_URL only from the operator-approved isolated environment. If unavailable record BLOCKED instead of changing user DB. From backend-master/fast-api run the existing migration/seed procedure for test DB then `python -m unittest discover -s tests -v`. Specifically report:
   - test_deployments.DuplicateTicket.test_second_live_ticket_rejected
   - test_deployments.Exclusive.test_concurrent_start
   - test_local_postgres.LocalPostgresTest.test_session_and_permissions
   - test_nodes.Nodes.test_claim_and_revoke
   - test_usb_links.USBLinks.test_confirmed_link_preserves_credentials_and_rejects_duplicates
3. Verify actual DB-backed verified WSS enroll/reissue, revoked credential refusal, session replacement (old command/results rejected), existing node IDs and USB mapping unchanged. Use disposable fixture or explicitly authorized test record; do not issue/revoke existing nodes. If no integration test exists, report NOT RUN with proposed isolated procedure; do not implement feature fixes during acceptance. Repeat exact-head affected unit/smoke only if runtime inputs differ. Core OpenAPI must remain consistent.
4. Report any code defect with path/line, expected/observed, reproducible command. Do not fix or commit code without a corrective task. Do not merge.

## CI/owner verification (not local agent execution)
- Playwright: GitHub Actions Web Browser Regression after merge on dev/main. No local playwright install/run. Link workflow URL and exact CI head, or CI_PENDING/BLOCKED. Do not make browser pass a local prerequisite.
- Owner real approved disposable/recoverable Android: backup identity/Agent config, confirm USB/alternate SSH recovery, upgrade Master ingress first and migrate Agent while old verified TLS origin works; set two approved origins with proper certificates. Check original Agent online/ID, Wi-Fi off/on and changed node IP, known alternate Master endpoint, reconnect without invite, fresh network telemetry; verify original ID/USB association, reboot/restart as authorized and legacy rollback with original route. Verify SSH host key and actual reachable SSH/ADB separately; CE-01 only refreshes reported IP and supports preconfigured management endpoints, no mDNS or remote SSH/ADB resolver yet. Record limitations as such. Do not interrupt protected K20/access.
- Owner PR #10 USB/LAN stream: viewer video/audio, touch/navigation and last viewer cleanup on authorized devices; not a proof of WAN. Browser CI also covers existing FE regressions.

## Handoff
Report base/head, environment (redacted), each gate PASS/FAIL/BLOCKED/NOT RUN with command/exit/output, CI link or pending, findings and owner gates, unchanged worktree (allow existing unrelated work). Decision VERIFIED / VERIFICATION INCOMPLETE; CE-02 remains held pending explicit owner acceptance of remaining gates. Record evidence in PR or this execution task only; no new roadmap in docs.
