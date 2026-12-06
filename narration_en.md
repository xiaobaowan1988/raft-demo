# English narration (timed)

**00:00**  With a single server, one power failure takes the service down, and the data may be lost. So we keep backups on several machines.

**00:15**  How do several machines keep identical data? Elect one Leader. All writes go to it. It records them as numbered log entries, and replicates them to the Followers in order.

**00:28**  What if the Leader crashes? A Follower whose randomized timeout fires first becomes a Candidate, increments the term, and asks for votes. A majority wins. Majority voting means at most one Leader per term, and term numbers force a revived old Leader to step down.

**00:46**  The Leader must not report success after writing only its own log. An entry is committed once it is stored on a majority of nodes. Then even if the Leader crashes immediately, at least one surviving node still holds it.

**01:06**  But a majority is not enough for entries from older terms. Here, S1 writes a in term two, replicates it only to S2, and crashes. S5 wins term three, writes b, and crashes. S1 restarts, wins term four, and copies a to S3. Now three nodes hold a. If we commit it and S1 crashes, S5 wins with its newer term three log, and overwrites a. A committed entry is lost. So the rule is: a Leader counts replicas only to commit entries from its current term. Older entries then commit indirectly.

**01:45**  A new Leader must hold every committed entry. A candidate sends the term and index of its last log entry, and a voter whose own log is newer refuses to vote.

**01:57**  After a node reconnects, its log may diverge. The Leader sends the previous entry's index and term. If the Follower cannot match it, it rejects, and the Leader steps nextIndex back until the logs agree. Then it overwrites the conflicting entries, and leaderCommit advances the commit point.

**02:21**  Three concepts, two RPCs. A teaching reconstruction.
