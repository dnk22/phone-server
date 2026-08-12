# Video Download Stream Worker

Cloudflare Worker for direct Video Download delivery. It accepts only encrypted,
short-lived tickets created by Multimedia Service, forwards an optional `Range`
header, and streams the upstream response body without buffering the file.

## Local check

Use the same local development secret configured for Multimedia Service:

```sh
npm install
npx wrangler dev --port 8787 \
  --var STREAM_TICKET_SECRET:local-development-stream-ticket-secret-change-me
```

For a deployed environment, configure the secret outside source control:

```sh
npx wrangler secret put STREAM_TICKET_SECRET
```

`STREAM_DEBUG` defaults to `false` in `wrangler.toml`. For temporary ticket
diagnostics, set it to `true`, deploy, inspect a fresh `/d/<token>` response,
then restore it to `false` and deploy again. Debug responses include only the
filename, content type, expiry, and upstream hostname.

The Worker deliberately has no generic proxy endpoint and accepts no caller
supplied upstream URL or headers.
