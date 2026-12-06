# YouTube Listing

**Title**: Deriving Raft Consensus From Scratch (7-Act Animation)

**Description**:
Starting from a single server that crashes, this animation builds up the core of Raft step by step: roles, terms, the log, and the two RPCs, RequestVote and AppendEntries.

Note: this is a teaching reconstruction, not the original line of reasoning from the Raft authors. The paper designs Raft by decomposing consensus into leader election, log replication, safety, and membership changes, and by reducing the state space.
Paper: "In Search of an Understandable Consensus Algorithm" — https://raft.github.io/raft.pdf

Not covered: persistence, client idempotency and linearizable reads, log snapshots, membership changes.

Narration is English (synthesized voice), and the on-screen captions are English too. A separate English subtitle track (SRT) is optional.

Chapters:
00:00 Act 0: The single-server problem
00:15 Act 1: Leader-based log replication
00:28 Act 2: Leader election and terms
00:46 Act 3: Committing with a majority
01:06 Act 4: Only commit entries from the current term (Figure 8)
01:45 Act 5: The election restriction
01:57 Act 6: Log matching and overwriting conflicts
02:21 Summary

**Tags**: Raft, consensus algorithm, distributed systems, distributed consensus, Manim, animation, explainer

**Thumbnail**: generate with `manim -s -qh raft_derivation.py RaftThumbnail` (English title: "Raft From Scratch").

**Subtitles (optional)**: in YouTube Studio → Subtitles → Add language → English → Upload file → With timing, then choose `RaftStory_EN.srt`.
