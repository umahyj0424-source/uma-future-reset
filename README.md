# UMA FUTURE RESET — RSCI v0.8.2 alpha
Korean-server calendar view; original RSCI_v0.7.0 data unchanged on disk. Runtime overlays release and event dates and recomputes KR reference candidates. Existing release_ko and announced December pickup dates take precedence; future releases otherwise use JP+476 days estimates. One unknown historical card excluded. See site/kr_schedule.json. Dec 2026 LoH-12 not scored.
Existing JP plans migrated once, with original local backup. Verify migrated dates.
Reroll board: near-best (within two relative points) deck inclusion share summed over events, 60% usage rate + 40% normalized marginal gain. Main style 70%, other styles 10% each; reviewed cases renormalized. Synthetic rosters and restricted candidate library, not observed usage or win rates. Tier thresholds heuristic. PNG export via native Canvas (text/type color, no artwork). No server storage. GitHub Pages main/root, pinned Pyodide.

## v0.8.3
In-memory skill availability gates, source-linked general skill supplements, soft role penalties, selection-aware skill union, full rescoring of old candidates and guide decks, 32-case audit tab. Hypothesis, not calibrated win probability. No card forced into the deck. No full scenario simulation. Original v0.7.0 data untouched.

External wisdom-slot evidence (17 cases, 2 scenario-general) is displayed as a comparison, not a forced scoring prior. Same-slot guide alternatives are included in reference search. Distinct mid/late skill roles for specialized late-surging cards outside the Dreams/long-distance exceptions. Known Forever Young event pairs included. Guide disagreement remains visible.

## v0.8.4 Skill economy
FT/NT/SP/FR = 35/15/35/15. Budget proxy 450 + 45 × summed benchmark SP + initial SP; assumed whole-family costs 300/150 (gold/white). Hint training level 1 + card bonus, capped 5; published discount 0/10/20/30/35/40%, availability proxy .55+.0025×rate capped .90. No event hint discount assumed. Budget-constrained deterministic greedy purchase selection; skill/role overlap subtracted. No actual prices or observed Pt budgets, not a calibrated simulator. Source https://altema.jp/umamusume/hint. Old deck candidates rescored; original files unchanged.
