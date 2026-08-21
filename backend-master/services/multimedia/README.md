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

For direct formats, the service resolves a portable upstream media URL and the
browser downloads it directly. Direct URLs are short-lived metadata and must be
used from the latest inspect response; the service does not relay or store that
media.

For backend formats, the service downloads and processes split streams, merges
video and audio, or extracts audio with yt-dlp and ffmpeg. Completed files use a
short-lived download ticket and are stored under
`backend-master/data/multimedia/downloads`. Jobs are held in memory during this
phase. An inspect response marks these formats with `strategy=backend` and does
not expose a fake download URL; clients start them through `POST
/video-downloads`. Cloudflare Worker is not part of the Video Downloader
transport flow.

Copy `.env.example` to `.env` for local overrides. Replace
`DOWNLOAD_TICKET_SECRET` before sharing an environment; production startup
rejects the committed development value.
