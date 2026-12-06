# 用 flite（离线英文 TTS）合成旁白并按各幕起点混入视频。
# 依赖：apt install flite ffmpeg；V 为渲染好的 1080p 视频路径，输出 RaftStory_EN.mp4
import subprocess, json, re, sys
SEGS = [
 (0,   "With a single server, one power failure takes the service down, and the data may be lost. So we keep backups on several machines."),
 (15,  "How do several machines keep identical data? Elect one Leader. All writes go to it. It records them as numbered log entries, and replicates them to the Followers in order."),
 (28,  "What if the Leader crashes? A Follower whose randomized timeout fires first becomes a Candidate, increments the term, and asks for votes. A majority wins. Majority voting means at most one Leader per term, and term numbers force a revived old Leader to step down."),
 (46,  "The Leader must not report success after writing only its own log. An entry is committed once it is stored on a majority of nodes. Then even if the Leader crashes immediately, at least one surviving node still holds it."),
 (66,  "But a majority is not enough for entries from older terms. Here, S1 writes a in term two, replicates it only to S2, and crashes. S5 wins term three, writes b, and crashes. S1 restarts, wins term four, and copies a to S3. Now three nodes hold a. If we commit it and S1 crashes, S5 wins with its newer term three log, and overwrites a. A committed entry is lost. So the rule is: a Leader counts replicas only to commit entries from its current term. Older entries then commit indirectly."),
 (105, "A new Leader must hold every committed entry. A candidate sends the term and index of its last log entry, and a voter whose own log is newer refuses to vote."),
 (117, "After a node reconnects, its log may diverge. The Leader sends the previous entry's index and term. If the Follower cannot match it, it rejects, and the Leader steps nextIndex back until the logs agree. Then it overwrites the conflicting entries, and leaderCommit advances the commit point."),
 (141, "Three concepts, two RPCs. A teaching reconstruction."),
]
END = 146.4
def dur(f):
    return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f]))
inputs, filters, labels = [], [], []
for i,(t,txt) in enumerate(SEGS):
    open(f"s{i}.txt","w").write(txt)
    subprocess.run(["flite","-voice","slt","-f",f"s{i}.txt","-o",f"s{i}.wav"],check=True)
    d = dur(f"s{i}.wav")
    nxt = SEGS[i+1][0] if i+1 < len(SEGS) else END
    window = nxt - t - 0.6
    tempo = max(1.0, d/window)
    print(f"seg{i}: {len(txt.split())} words, {d:.1f}s, window {window:.1f}s, tempo {tempo:.2f}", "WARN" if tempo>1.25 else "")
    inputs += ["-i", f"s{i}.wav"]
    delay = int((t+0.3)*1000)
    filters.append(f"[{i+1}:a]atempo={tempo:.3f},adelay={delay}|{delay}[a{i}]")
    labels.append(f"[a{i}]")
fc = ";".join(filters) + ";" + "".join(labels) + f"amix=inputs={len(SEGS)}:normalize=0,volume=1.8,alimiter=limit=0.95[aout]"
V = "../media/videos/raft_linux/1080p60/RaftStory.mp4"
cmd = ["ffmpeg","-v","error","-y","-i",V] + inputs + ["-filter_complex",fc,"-map","0:v","-map","[aout]","-c:v","copy","-c:a","aac","-b:a","160k","-t",str(END),"RaftStory_EN.mp4"]
subprocess.run(cmd,check=True)
print("done")


# ---------- 英文字幕（SRT）：按每段音频的实际时长，在句子/分句间按字数分配 ----------
def split_cues(text, max_chars=84):
    out = []
    for sent in re.split(r"(?<=[.?!])\s+", text.strip()):
        if len(sent) <= max_chars:
            out.append(sent)
            continue
        parts, cur = re.split(r"(?<=,)\s+", sent), ""
        for p in parts:
            if cur and len(cur) + 1 + len(p) > max_chars:
                out.append(cur)
                cur = p
            else:
                cur = (cur + " " + p).strip()
        if cur:
            out.append(cur)
    return out

def ts(x):
    ms = int(round(x * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"

cues = []
for i, (t, txt) in enumerate(SEGS):
    d = dur(f"s{i}.wav")
    start = t + 0.3
    pieces = split_cues(txt)
    total = sum(len(p) for p in pieces)
    pos = start
    for p in pieces:
        length = d * len(p) / total
        cues.append((pos, pos + length - 0.05, p))
        pos += length
with open("RaftStory_EN.srt", "w", encoding="utf-8") as f:
    for n, (a, b, p) in enumerate(cues, 1):
        f.write(f"{n}\n{ts(a)} --> {ts(b)}\n{p}\n\n")
print(f"srt: {len(cues)} cues")
