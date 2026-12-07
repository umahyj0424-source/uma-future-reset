# UMA FUTURE RESET — RSCI v0.8.0 alpha

Static GitHub Pages prototype. Existing RSCI_v0.7.0 files are unchanged.

- Enable Pages in Settings > Pages > Deploy from a branch > main / (root) after merging.
- No build step. For local testing run a local HTTP server from repository root (python -m http.server 8000).
- Browser worker uses pinned Pyodide v0.26.4 from jsDelivr and loads the existing Python model/data files.
- Actual account-specific beam search with max one rental; also tests stored top decks. Personal acquisition screening is limited to stored candidates; explicit card acquisition can be rerun.
- General reroll tiers, low-cost acquisition eligibility, future ownership plans, and account comparison are NOT implemented in this alpha.
- The model is not a win rate or complete scenario simulation. Search is approximate; 100 is a stored reference, not a guaranteed optimum. Unreviewed skill coverage and provisional effects remain.
- No analytics or server-side account storage. Account selection uses localStorage.
