# Hashes of the design and the plan

The hashes are the project's own record and were not registered with a third party. Each amendment was added at the end, so every earlier version is the beginning of the present file, and one command checks it.

| Version | SHA-256 | Written, UTC | State of the run | Check |
|---|---|---|---|---|
| Design | `8667ae55c6c6374788dbdbdae233e8cbf8c01d84522daf1aec1ba635a5c687e3` | 2026-12-23 19:32:53 | Before any episode of any arm | `head -c 8820 docs/prompt_arms/DESIGN.md \| sha256sum` |
| Design with A1 | `1907578e4eec3518e139a020f2f3b3820c6d300627f841bc4fb775317f5246a8` | 2026-12-23 23:37:49 | Before any paid call | `head -c 13360 docs/prompt_arms/DESIGN.md \| sha256sum` |
| Design with A1 and A2 | `c3a18e639803997f1a72d1e56df8b6e8f2913c91c28e7062a7ebfe848818243a` | 2026-12-23 23:44:09 | After the pilot, before the main run | `sha256sum docs/prompt_arms/DESIGN.md` |
| Claude plan | `65fb22acab8eaa1c0c2143e99e379ab36bba67206c3ec7787eab760fe93bd487` | 2026-12-24 06:25:27 | Before any paid Claude call | `head -c 3758 docs/prompt_arms/PLAN-CLAUDE.md \| sha256sum` |
| Claude plan with amendment 1 | `7172490e2f471ecb8b84f6f1853b1b8771ec7d8172040f0d9fe10e7da4cf7599` | 2026-12-24 06:46:19 | After the first pilot, before the main run | `head -c 4472 docs/prompt_arms/PLAN-CLAUDE.md \| sha256sum` |
| Claude plan with amendments 1 and 2 | `6e2d3d971e5a1c12302104d7685279ba1f3ddb8e33d2a2298d3843a1ccce58d4` | 2026-12-24 06:53:51 | After both pilots, before the main run | `sha256sum docs/prompt_arms/PLAN-CLAUDE.md` |

[INPUTS.sha256](INPUTS.sha256) holds the hashes of the arm texts, the questions, the null counts and the gold file. They equal the ones recorded with the plan. The launcher refuses to start when one differs.
