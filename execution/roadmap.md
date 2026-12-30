# Connectivity & Extension execution roadmap

Owner-approved target: Tailscale-first WAN, optional Cloudflare; Web management; Master Producer; USB-only allowed; safe assisted Android setup. Authority: [CE contract](../docs/project/connectivity-extensions.md). This file is the execution index, not a second architecture specification.

| ID | Objective | Implementation | Integration | Verification / admission | Task |
| --- | --- | --- | --- | --- | --- |
| CE-00 | Architecture, contract and graph | IMPLEMENTED | INTEGRATED (PR #11) | PASS design/structural | [contract](../docs/project/connectivity-extensions.md) |
| CE-01 | Master identity and endpoint recovery | IMPLEMENTED (PR #12) | INTEGRATED (`971dbfe3`) | PARTIAL; acceptance only, no new feature code | [CE-01 acceptance](tasks/CE-01-acceptance.md) |
| CE-02 | LAN discovery, assisted enrollment, USB management/recovery | IMPLEMENTED (PR #14) | INTEGRATED (`8e0a63dd`) | PARTIAL; physical/DB gates deferred to CE-07 by owner | [CE-02](tasks/CE-02.md) |
| CE-03 | Independent extension deployment catalog and jobs | IMPLEMENTED (PR #15) | INTEGRATED (`81371b1d`) | PARTIAL; provider/hardware/DB gates deferred to CE-07 | [CE-03](tasks/CE-03.md) |
| CE-04 | Tailscale-first WAN and optional Cloudflare assisted setup | IMPLEMENTED candidate | NOT MERGED | CANDIDATE; owner authorized implementation; live provider/hardware acceptance open | [CE-04](tasks/CE-04.md) |
| CE-05 | Stream setup capability and verified transports | NOT STARTED | NOT MERGED | HELD until CE-04 integrated and USB/LAN/overlay prerequisites verified | [CE-05](tasks/CE-05.md) |
| CE-06 | Web inventory/connectivity/extensions and recovery UI | NOT STARTED | NOT MERGED | HELD until CE-03–05 interfaces integrated | [CE-06](tasks/CE-06.md) |
| CE-07 | Cross-phase deployment and recovery acceptance | NOT STARTED | NOT MERGED | HELD until CE-06 integrated | [CE-07](tasks/CE-07.md) |

Current assignment: CE-04 after CE-03 integration; owner authorized next phase. Remaining CE-01–04 physical/DB gates stay open for CE-07, never PASS from merge. CE-05 held until CE-04 integration; real WAN ADB/stream requires its own verified transport. No local Playwright; post-merge CI owns browser regression.
