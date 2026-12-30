# Connectivity & Extension execution roadmap

Owner-approved target: Tailscale-first WAN, optional Cloudflare; Web management; Master Producer; USB-only allowed; safe assisted Android setup. Authority: [CE contract](../docs/project/connectivity-extensions.md). This file is the execution index, not a second architecture specification.

| ID | Objective | Implementation | Integration | Verification / admission | Task |
| --- | --- | --- | --- | --- | --- |
| CE-00 | Architecture, contract and graph | IMPLEMENTED | INTEGRATED (PR #11) | PASS design/structural | [contract](../docs/project/connectivity-extensions.md) |
| CE-01 | Master identity and endpoint recovery | IMPLEMENTED (PR #12) | INTEGRATED (`971dbfe3`) | PARTIAL; acceptance only, no new feature code | [CE-01 acceptance](tasks/CE-01-acceptance.md) |
| CE-02 | LAN discovery, assisted enrollment, USB management/recovery | IMPLEMENTED candidate | NOT MERGED | CANDIDATE; owner authorized implementation on 2026-12-30; physical/DB gates open | [CE-02](tasks/CE-02.md) |
| CE-03 | Independent extension deployment catalog and jobs | NOT STARTED | NOT MERGED | HELD until CE-02 integrated; relevant recovery gates accepted | [CE-03](tasks/CE-03.md) |
| CE-04 | Tailscale-first WAN and optional Cloudflare assisted setup | NOT STARTED | NOT MERGED | HELD until CE-03 integrated | [CE-04](tasks/CE-04.md) |
| CE-05 | Stream setup capability and verified transports | NOT STARTED | NOT MERGED | HELD until CE-04 integrated and USB/LAN/overlay prerequisites verified | [CE-05](tasks/CE-05.md) |
| CE-06 | Web inventory/connectivity/extensions and recovery UI | NOT STARTED | NOT MERGED | HELD until CE-03–05 interfaces integrated | [CE-06](tasks/CE-06.md) |
| CE-07 | Cross-phase deployment and recovery acceptance | NOT STARTED | NOT MERGED | HELD until CE-06 integrated | [CE-07](tasks/CE-07.md) |

Current assignment: owner explicitly requested CE-02 implementation on 2026-12-30. CE-01 stays PARTIAL; the request authorizes candidate development, not acceptance of CE-01 or CE-02 physical/DB gates. Review and verify CE-02 PR before integration. Update status only from actual evidence. Owner can explicitly accept open physical gates or change admission; must not label them PASS. If a gate fails, report finding and ask for scoped corrective task. Do not automatically advance. CE-02+ local checks: unit/regression plus necessary non-browser contracts/build; browser integration is GitHub Actions post-merge. CI absence/failure remains an open verification gate; owner coordinates correction. Hardware and provider setup are separate assisted/authorized owner gates.
