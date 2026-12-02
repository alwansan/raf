# GT bounded ledger (28 November 2026)

Live RESTORATION_PLAN.json and state.json retain active checkpoints and source/device guard fields. Historical records are stored in bounded JSON parts; identical records are shared. Use `from scripts.gt_restoration_plan_check import _read` for the complete logical mapping (legacy standalone documents also work). Raw JSON consumers needing historical keys must use this reader; live keys remain directly accessible. Do not reinsert duplicate history in the live files. The manifest binds paths, sorted keys and exact Git blob identities. Missing, oversized, symlinked, changed, overlapping or malformed parts fail closed. The 256 KiB per-document bound and source/device checks are unchanged. Prior complete documents remain available at 2e1ff13fc8cc3b17fbcbe9c4fb3ad443f1a35fdb. Migration checked by exact per-key JSON value roundtrip; CI pending.

2026-12-01: 22 completed Fire34 historical checkpoint rows moved without value changes to `ledger/20261201-common-01.json` (shared by plan/state). Exact key/value roundtrip checked against 770715c03af51c1cae71121362f1075e4811b87b; bounded reader, SHA/key checks, 256 KiB limit and acceptance rules unchanged. Actual 46528341923 receipt retained; Plan Guard on previous head failed at document size, revalidation pending.

2026-12-01: seven completed rank2 historical checkpoint rows moved without value changes to `ledger/20261201-common-02.json` (shared plan/state). Exact per-key value roundtrip against f5320a129026f02cd83731a8698496a6e00815c3; blob 558ad825d834fef1251a61cdf202f2d9fa4b6d20. Initial Plan46595107081 failed document size; 256 KiB bound and source/device rules unchanged. Current provider checkpoints and all receipts stay live.

Plan Guard 46595241147 on 8a2335a0 completed successfully after the seven-row migration; original limits unchanged.

2026-12-01: three completed source-provider rank2 checkpoint rows moved unchanged to `ledger/20261201-common-03.json`, shared by plan/state, blob 842d29107aabfae75c58c2ed350066ea12ee4db8. Exact per-key roundtrip against 27feae7cdf7b8ce989925f25c7cc3966ca43ef2f; 256 KiB bound and all guards unchanged. Adapter retry 46629156136 remains live; historical receipts retained.

2026-12-01: two completed shared rank2 source-texture reference rows moved unchanged to `ledger/20261201-common-04.json`, blob a1c2e7d2caad183ac7429d2ee1d2c5ab3d8cb2a7, identical in both plan/state. Exact per-key value roundtrip against 682221e1ebbeb30f9a2abcdc501cd55da5b36c78; active native transfer and new B46 admission stay live, 256 KiB bound and all plan guards unchanged.

2026-12-02: Plan Guard 46934887874 failed at the unchanged 256 KiB size limit. Moved 16 identical completed/superseded history rows from both live documents to `ledger/20261202-common-03.json`, blob `da8119c5771ccf5c86899142c61bb3379e1ab72b`. Exact logical key/value roundtrip against `681d10c72d693279f6109308662e5623920083f9` before applying the new height result and repair status; all previous manifests and guards unchanged. Live plan/state sizes 263449/253185 -> 242083/231819 bytes. Actual height run 46934887928 retained; Plan Guard revalidation pending.

2026-12-02: Plan Guard 46935376948 PASS on f54d12a0, 11/11 tests, unchanged guard and 256 KiB bound; archived values retained. Receipt `../sessions/20261202-terrain-source/terrain-ledger-repair-actual-46935376948.json`.
