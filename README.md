# Raft demo

**▶ Live demo: https://xiaobaowan1988.github.io/raft-demo/**

- **`index.html`** — *Raft Playground*, a single-file interactive Raft simulator (no build step, no dependencies). Open it in a browser, or host it as-is on GitHub Pages: repo **Settings → Pages → Deploy from a branch → `/ (root)`**.
  - Real Raft rules: randomized election timeouts, RequestVote with the log up-to-date check, AppendEntries with consistency check and `nextIndex` back-off, majority commit, and the "only commit current-term entries by counting" rule.
  - Crash/restart nodes, cut links or split the network, tune delay/loss/timeouts, seeded and reproducible.
  - Guided scenarios: majority commit, partition & heal, split votes, election restriction, Figure 7 (log repair), Figure 8.
  - "Break the rules" toggles plus a safety ledger that flags when a committed entry is lost.
- **`raft_derivation.py`** — Manim animation script (`manim -pqh raft_derivation.py RaftStory`).
- `narration*.md`, `add_narration_en.py`, `youtube_description.md` — narration, TTS mixing and YouTube copy for the video.
