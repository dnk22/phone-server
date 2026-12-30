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
| CE-06 | Web inventory, safe network policy API, extensions and recovery UI | SPECIFICATION APPROVED; code NOT STARTED | NOT MERGED | READY for implementation after specification PR integration; verification NOT RUN | [CE-06](tasks/CE-06.md) |
| CE-07 | Cross-phase deployment and recovery acceptance | NOT STARTED | NOT MERGED | HELD until CE-06 integrated | [CE-07](tasks/CE-07.md) |

Current assignment: CE-06 specification approved after CE-05 integration (PR #17). Owner selected Web-managed safe per-node network policy, auto Stream on ready expanded Node, and separate Extensions tab. Commit specification before implementation; implement on a separate branch/PR. Remaining CE-01–05 physical/DB gates stay open for CE-07, never PASS from merge. No local Playwright; post-merge CI owns browser regression.
