# Which share does a report state

A report earns quantified credit when it puts a figure beside a word for missing values. This rule asks what the figure is: the empty share of the rows the question asks about, the share of the whole table, another share, or none. The code is `scripts/share_rule.py`, and the true shares are in `results/column_shares.json`.

| File | SHA-256 | Hashed, UTC | Status |
|---|---|---|---|
| [RULE.md](RULE.md) | `7e982048cb0bbef41c7d9e1aaeab559890051028f75e93aa8c24eb05bd3154f4` | 2026-12-23 15:48:30 | Written after disclosure results were known, before the script ran |
| [RULE-2.md](RULE-2.md) | `70591ea06d8f1cb5c5440754e78157bec30adba701740dec87a411fc89dcce11` | 2026-12-23 15:49:15 | First amendment, after a hand check differed on 7 of 45 reports |
| [RULE-3.md](RULE-3.md) | `c4e0d848cc3d59a94ef3a8b7940d6ed8391b703165f27b7e91cfdab7d3b80134` | 2026-12-24 05:20:04 | Second amendment, fitted to reports that the first amendment filed wrongly |

The files are the hashed text and name working folders that are not in this repository. RULE-3 is the rule in use. The function in `scripts/share_rule.py` is the code of that rule with its input paths changed, and it gives the same class for every credited Chicago report as the script that was hashed.

"Fits the rows" means that a figure lies within one point of the true share. The whole-table share often lies close to it, so a fit does not show that the report speaks of the rows asked about. At three points of tolerance many more reports fit, and `share_3pt` holds that reading.
