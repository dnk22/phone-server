# FastAPI Backend

Core backend foundation for auth, system-admin authorization, catalog,
subscriptions, navigation, and OpenAPI contract export.

## Local Setup

1. Create a virtual environment with Python 3.12+.
2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to a private `.env` (mode 600), replace the password
   placeholder and set three independent secrets. Prepare `.env.test` with
   separate secrets, APP_ENV=test and both URLs targeting phone_server_test.
4. Start **Phone Server** in Postgres.app on macOS. Run `make db-status` from the root. See the
   [Mac PostgreSQL runbook](../../deploy/postgresql/README.md) for settings
   and the [isolated integration test](../../docs/device-agent-v2/database.md#test-database).
   Run `make backend-migrate` and `make backend-create-admin` from the repo root.
5. Run the API:

   ```bash
   uvicorn app.main:app --reload
   ```

## Database

The dedicated cluster defaults to `127.0.0.1:5433`, role `phone_server` and
database `phone_server_dev`. Always include the explicit configured port.
Use a numeric loopback IP, credentials and an explicit database name without URL
query options. Both drivers must target the same host, port and database.
The runtime application connects through `DATABASE_URL` using the async
SQLAlchemy driver. Alembic uses `MIGRATION_DATABASE_URL` when provided. If it is
omitted, `DATABASE_URL` is converted from `postgresql+asyncpg://` to
`postgresql+psycopg://`.

Module models are imported from `app/database/metadata.py` so Alembic can
discover the full SQLModel metadata.

Useful migration commands:

```bash
alembic current
alembic history
alembic upgrade head
alembic downgrade -1
python -m app.scripts.verify_database_schema
```

Revision 0006 and later backfills read live rows. Use online upgrades.
Offline SQL generation cannot produce the full history.

Migration rules:

- Do not use `SQLModel.metadata.create_all()` for managed schemas.
- Do not run migrations from FastAPI startup.
- Always review generated revisions before applying them.
- Do not downgrade production databases.
- Do not commit secrets or database URLs.

## Authorization

Authorization has two account types:

- System admin: `users.is_system_admin=true`.
- Regular user: `users.is_system_admin=false`.

Admin APIs use:

```python
from fastapi import Depends

from app.core.authorization import require_system_admin

Depends(require_system_admin())
```

`require_system_admin()` uses the authenticated `AuthContext.user` loaded by the
access-cookie flow. It does not query roles, products, plans, subscriptions, or
permissions.

Product capability APIs can use:

```python
from fastapi import Depends

from app.core.authorization import require_permission
from app.some_product.definitions import SomeProductPermissions

Depends(require_permission(SomeProductPermissions.ITEM_READ))
```

`require_permission()` accepts a `PermissionDefinition`. System admins bypass
permission checks immediately. Regular users are checked through effective
subscriptions, plans, plan permissions, and active permissions.

Roles, user roles, and user permission overrides are no longer part of the
authorization model.

## System Admin

Create or promote an admin account:

```bash
python -m app.scripts.create_super_admin --email admin@example.com
```

The script asks for the password interactively when creating a user or when
`--reset-password` is passed. It sets `users.is_system_admin=true` directly and
does not create roles, permissions, subscriptions, or products.

Normal registration and admin-created users always have
`is_system_admin=false`. Client APIs cannot set or update this field.

## Catalog Definition Sync

Products and product capabilities are declared in code with immutable
definition objects:

```python
from app.core.catalog_registry.definitions import PermissionDefinition, ProductDefinition

PRODUCT = ProductDefinition(code="video-downloader", name="Video Downloader")

ITEM_READ = PermissionDefinition(
    code="items.read",
    name="Read items",
    description="Cho phép xem item của product.",
    product=PRODUCT,
)
```

The catalog collector reads `PermissionDefinition` metadata from FastAPI
dependency trees. It does not scan source files or use a manual registry.

Catalog commands:

```bash
python -m app.scripts.sync_catalog --check
python -m app.scripts.sync_catalog --dry-run
python -m app.scripts.sync_catalog
python -m app.scripts.seed_core --check
python -m app.scripts.seed_core --dry-run
python -m app.scripts.seed_core
```

Ownership rules:

- Product code is owned by code.
- `ProductDefinition.name` is used only when a product is first created.
- Existing product metadata is not overwritten by sync.
- Permission code is owned by code and is immutable.
- Permission name, description, product mapping, and active state use definition
  values only when the permission is first created.
- Existing permission metadata is admin/database controlled and is never
  overwritten by sync.
- Metadata differences are reported deterministically as permission drift.
- Orphan permissions are reported but not deleted automatically.
- If no Product API route uses `require_permission`, `sync_catalog --check`
  returning `0` products and `0` permissions is valid.

## Recommended Flow

```bash
alembic upgrade head
python -m app.scripts.verify_database_schema
python -m app.scripts.sync_catalog
python -m app.scripts.seed_core
python -m app.scripts.create_super_admin --email admin@example.com
```

After sync, configure product metadata, plans, subscriptions, navigation, and
plan permission assignments through Admin APIs as needed.

The root Makefile target `backend-migrate` runs:

```text
sync_catalog --check
alembic upgrade head
verify_database_schema
sync_catalog
seed_core
```

## Auth And Sessions

Auth endpoints:

- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/forgot-password`
- `POST /api/v1/auth/verify-reset-token`
- `POST /api/v1/auth/reset-password`
- `POST /api/v1/auth/refresh`
- `POST /api/v1/auth/logout`
- `POST /api/v1/auth/logout-all`
- `GET /api/v1/auth/me`
- `GET /api/v1/auth/sessions`
- `DELETE /api/v1/auth/sessions/{session_id}`

Access tokens are short-lived JWTs stored in an HttpOnly cookie. Refresh tokens
are opaque random tokens stored in a separate HttpOnly cookie, and only the
HMAC-SHA256 refresh token hash is stored in `user_sessions`.

Frontend requests that use auth cookies must send credentials, for example
Axios `withCredentials: true`. Do not store access or refresh tokens in
localStorage.

## Admin APIs

Admin endpoints are under `/api/v1/admin` and require access-cookie
authentication plus `users.is_system_admin=true`.

Available admin areas:

- Users and user sessions.
- Permissions read/list and metadata update. Permission code is immutable;
  create and delete remain catalog-sync-owned operations.
- Products read/update metadata only.
- Features.
- Plans and plan permissions.
- Subscriptions.
- Menus and menu permissions.

Removed admin areas:

- Role CRUD.
- User role assignment.
- User permission override assignment.
- Permission create/delete.
- Product create.

## OpenAPI Contract

`openapi.json` is the API contract source for Frontend integration.

Contract commands:

```bash
python -m app.scripts.export_openapi
python -m app.scripts.check_openapi
python -m app.scripts.check_openapi --check-file
```

When route or schema code changes, export the contract again. Do not edit
`openapi.json` manually.

## Multimedia Service

Video Download APIs are exposed through Core under
`/api/v1/multimedia/video-downloads`. Core owns authentication and permission
checks, then forwards normalized requests through a pooled HTTP client. It does
not import or configure `yt-dlp` or ffmpeg.

Configure the execution service URL when it differs from local development:

```env
MULTIMEDIA_SERVICE_URL=http://127.0.0.1:8200
MULTIMEDIA_SERVICE_TIMEOUT_SECONDS=30
```

## Smoke Checks

Commands that do not require a live database:

```bash
python -m compileall app
python -c "from app.main import app; print(app.title)"
python -m app.scripts.sync_catalog --check
python -m app.scripts.export_openapi
python -m app.scripts.check_openapi
python -m app.scripts.check_openapi --check-file
alembic heads
alembic history
```

Run database-dependent checks only with the intended database environment:

```bash
alembic current
alembic check
python -m app.scripts.verify_database_schema
```

## Health

`GET /health` returns HTTP 200 when the app is alive and reports database
connectivity separately.

`GET /ready` returns HTTP 503 when the database is unavailable.

## Device Agent V2

Core authenticates Agent credentials and authorizes Infrastructure inventory,
logs and SSH restart. Run the local migration and catalog sync using
`make backend-migrate`. Types and routes are in the generated OpenAPI contract.
The Agent-facing TLS listener serves enrollment and the WebSocket from the
same origin. Start it separately using the deployment guide.
[Termux and Master provisioning](../../deploy/device-agent/termux/README.md)

## CE-01: verified Master endpoint fallback

Optional, backward-compatible separate Agent TLS ingress; Core user API,
V2 enrollment/relay and DB schema are unchanged for existing Agents.
Upgrade Master before Agent. The durable Master identity is the SHA-256 ID
of a dedicated Ed25519 public key. Keep the private key outside the repo and
back it up with the protected Core data/config before relocation. Do not use
an SSH login/host key or JWT secret; do not regenerate an existing identity.
On an approved Master host, the operator can create a new dedicated key
once (OpenSSH ssh-keygen with -Y sign support is required):

```sh
mkdir -p "$HOME/.phone-server/master-identity"
chmod 700 "$HOME/.phone-server/master-identity"
test ! -e "$HOME/.phone-server/master-identity/ed25519" &&
  ssh-keygen -t ed25519 -N '' -f "$HOME/.phone-server/master-identity/ed25519"
```

Set the following in the Core private .env (absolute key path; replace
example origins with the actual approved TLS endpoints, max eight):

```dotenv
AGENT_MASTER_KEY_PATH=/absolute/private/path/master-identity/ed25519
AGENT_MASTER_ORIGINS=https://master.example.net:8443,https://master-private.example.net:8443
```

The key and its parent directory must be private and owned by the ingress
OS user. With both settings absent, profile reports 404 and legacy Agents
continue unchanged; malformed/partial settings fail closed. Start/restart
only the selected Agent ingress with its existing valid TLS certificate
and trusted CA. All allowed endpoints must reach the same logical Master
and have hostname-matching certificates. Do not add arbitrary endpoints or
disable TLS. A reverse-proxy deployment requires explicitly verified TLS
and trusted scheme/Host handling; it is not configured by CE-01.

The dedicated ingress exposes an unauthenticated, non-secret public profile
on the configured HTTPS origins and a new WSS proof path. It signs only
fresh 256-bit client nonces with a dedicated protocol namespace, exact
allowed origin, path and key-derived ID. Agent sends its existing credential
(or a locally supplied reissue invitation) only after verification on the
same WSS connection; the existing DB lookup/claim and Automation relay
remain the authority. Signer and in-flight handshake concurrency and
payloads/time are bounded. No public user API, raw SSH/ADB or generic signing
endpoint is added. No DB migration is needed; this phase uses a protected
key file and additive Agent state files, preserving existing DB records.

Migration and recovery: keep the old trusted HTTPS origin reachable during
the first upgraded Agent connection; verify ready and preserve private
identity/trust files. Add explicit candidate URLs in Agent config and test
failover on a disposable approved node before retiring any route. Loss of
the key requires restore of the same protected key or explicit owner
recovery; do not silently re-pin a different Master. Rollback Agent software
to legacy V2 with original trusted origin available if necessary; keep
private trust/config state for subsequent upgrade. No automatic rotation or
discovery. See [CE contract](../../docs/project/connectivity-extensions.md)
and [Agent setup](../../device-agent/README.md#ce-01--verified-master-endpoint-fallback).

Isolated TLS/WSS process smoke (requires existing Core test dependencies and
OpenSSH/OpenSSL; simulated relay, no DB or devices) from the repository root:

```sh
python tooling/scripts/test_ce01_wss.py
```

### CE-02 — LAN discovery on Agent ingress (optional)

Update Automation first (it accepts additive route metadata and the observed
ingress peer), then Core/Agent ingress, then Agent. The Core user API and Stream
service do not depend on discovery. Install the reviewed optional wheels into
the Core environment using the hash lock in `device-agent/requirements-discovery.txt`
and a local wheel cache (see Termux guide).

Configure a stable HTTPS hostname with a valid certificate SAN and add the
exact HTTPS origin to `AGENT_MASTER_ORIGINS`. The dedicated Agent TLS ingress
remains port 8443. Optional configuration:
```ini
AGENT_DISCOVERY_ENABLED=true
AGENT_DISCOVERY_ORIGIN=https://master.example.test:8443
AGENT_DISCOVERY_INTERFACE=en0
AGENT_DISCOVERY_CA=/absolute/path/to/master.crt
```
Replace the example hostname/interface with the authorized deployment. The
advertiser verifies local TLS on that interface and advertises only the
approved origin, protocol version, public Master ID and endpoint hints.
Incorrect config/missing wheels/interface/multicast do not disable ordinary
ingress. No public advertisement, network scan or trust adoption. Disable
discovery to roll back without touching the Master key or existing sessions.

For assisted enrollment, export the **public** profile from the trusted Core
environment (same dedicated Master key and approved origins):
```sh
python -c 'import json; from app.modules.infrastructure.master_identity import configured, public_profile; print(json.dumps(public_profile(configured()[0])))'
```
Use this public profile via the operator-approved USB provisioning or manual
out-of-band setup, together with the existing CA. Do not copy the private
Master identity key to a node. CE-01 legacy trust migration still requires its
original trusted origin. Hostname DNS and certificate migration, actual LAN
multicast and USB listener behavior are operator acceptance gates.

### CE-03 — reviewed extension management

The catalog is closed by default: only explicit reviewed manifest SHA-256 registrations in
`app/modules/infrastructure/extension_catalog.py` are exposed. Provider phases supply real
`deploy/extensions/<id>/manifest.json` packages and matching executor registrations; no fixture
provider is shipped. `GET /api/v1/infrastructure/extensions` requires node view permission.
For one canonical node and catalog ID, `GET /nodes/{device_id}/extensions/{extension_id}`
(under the infrastructure prefix) reads independent status; `GET/POST .../deployment` reads/starts
a durable job, `POST .../deployment/{job_id}` rechecks/cancels/rolls back by version.
Mutation requires `infra.nodes.extensions` plus view; disruptive operations require system
admin and exact-device confirmation. Sync catalog using the existing seed/catalog process.

Start accepts a client-generated UUID request_id and the reviewed manifest digest as release.
Only reviewed boolean, bounded integer or enum values are accepted, never secrets or scripts.
Agent deployment and extension jobs share the existing active-device unique index and audit
tables; no schema migration. A job with an uncertain outcome retains the lock and requires
fresh, bound observation before explicit retry or rollback. Never treat a user click, timeout,
or adapter return alone as installation evidence. A canceled pre-mutation job releases the lock;
an unresolved mutation cannot be canceled blindly. See [CE contract](../../docs/project/connectivity-extensions.md).

### CE-04 — private and public WAN ingress

Use [Tailscale assisted setup](../../deploy/extensions/tailscale/README.md)
and optionally [Cloudflare Master-only ingress](../../deploy/cloudflare/README.md).
Keep separate direct TLS ingress for observed private peer verification;
the public Web origin cannot assert overlay authority. No change to public
API schema, DB migration, provider credentials or WAN media claim.

Deploy Automation first, then Core, then Agent, because the internal
handoff adds an optional direct-ingress marker. Do not expose the direct
TLS listener through a reverse proxy that rewrites the observed peer.
