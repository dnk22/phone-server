# Connectivity & Extension execution roadmap

Owner-approved target: Tailscale-first WAN, optional Cloudflare; Web management; Master Producer; USB-only allowed; safe assisted Android setup. Authority: [CE contract](../docs/project/connectivity-extensions.md). This file is the execution index, not a second architecture specification.

| ID | Objective | Implementation | Integration | Verification / admission | Task |
| --- | --- | --- | --- | --- | --- |
| CE-00 | Architecture, contract and graph | IMPLEMENTED | INTEGRATED (PR #11) | PASS design/structural | [contract](../docs/project/connectivity-extensions.md) |
| CE-01 | Master identity and endpoint recovery | IMPLEMENTED (PR #12) | INTEGRATED (`971dbfe3`) | PARTIAL; acceptance only, no new feature code | [CE-01 acceptance](tasks/CE-01-acceptance.md) |
| CE-02 | LAN discovery, assisted enrollment, USB management/recovery | IMPLEMENTED (PR #14) | INTEGRATED (`8e0a63dd`) | PARTIAL; physical/DB gates deferred to CE-07 by owner | [CE-02](tasks/CE-02.md) |
| CE-03 | Independent extension deployment catalog and jobs | IMPLEMENTED (PR #15) | INTEGRATED (`81371b1d`) | PARTIAL; provider/hardware/DB gates deferred to CE-07 | [CE-03](tasks/CE-03.md) |
| CE-04 | Tailscale-first WAN and optional Cloudflare assisted setup | IMPLEMENTED (PR #16) | INTEGRATED (`78d22b01`) | PARTIAL; live provider/hardware acceptance open for CE-07 | [CE-04](tasks/CE-04.md) |
| CE-05 | Stream setup capability and verified transports | IMPLEMENTED (PR #17) | INTEGRATED (`2a460201`) | PARTIAL; Stream regression CI PASS (run 52672062184); physical/DB gates open for CE-07 | [CE-05](tasks/CE-05.md) |
| CE-06 | Web inventory, safe network policy API, extensions and recovery UI | IMPLEMENTED (PR #19) | INTEGRATED (`007f4497`) | PARTIAL; Stream CI PASS; Browser CI FAIL at install (suite NOT RUN); live DB/hardware open | [CE-06](tasks/CE-06.md) |
| CE-07 | Cross-phase deployment and recovery acceptance | SPECIFICATION COMPLETE; verification NOT STARTED | SPECIFICATION PR PENDING | READY for owner assignment; CE-01–06 aggregate gates and CI blocker tracked | [CE-07](tasks/CE-07.md) |

Current assignment: CE-07 integrated acceptance specification prepared after CE-06 integrated (PR #19, `007f4497`). Owner assigns an agent after specification review. CE-01–06 deferred gates remain open; track each case and actual evidence in CE-07, not in docs. Stream regression run 52677956117 PASS; Web Browser Regression run 52677956113 FAIL during Chromium install (browser suite NOT RUN); see CE07-F-001. No local Playwright, no physical or DB acceptance from merge, no automatic next phase.
