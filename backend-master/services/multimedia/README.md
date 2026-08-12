# Multimedia Service

Execution service for multimedia operations that must not run inside Core API.
The first feature is Video Download, implemented with the embedded `yt-dlp`
Python API and controlled ffmpeg post-processing.

## Commands

From the repository root:

```sh
make multimedia-install
make multimedia-run
```

The service listens on <http://127.0.0.1:8200> and exposes `GET /health`.
Core API calls it through `MULTIMEDIA_SERVICE_URL`.

Direct formats are never saved locally. The service encrypts the upstream URL
inside a short-lived stream ticket consumed by the Cloudflare Worker in
`deploy/cloudflare/video-download-worker`. Processing jobs use
`backend-master/data/multimedia/downloads` and are held in memory during this
phase.

Copy `.env.example` to `.env` for local overrides. Replace
`STREAM_TICKET_SECRET` before sharing an environment; production startup rejects
the committed development value.
