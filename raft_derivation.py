from pathlib import Path

from manim import *

# 字体配置：macOS 用 "PingFang SC"，Windows 用 "Microsoft YaHei"，Linux 用 "Noto Sans CJK SC"
FONT = "PingFang SC"

# 配色方案
C_LEADER = "#F59E0B"      # 琥珀黄
C_FOLLOWER = "#3B82F6"    # 科技蓝
C_CANDIDATE = "#A855F7"   # 紫色
C_DEAD = "#6B7280"        # 灰色
C_COMMITTED = "#10B981"   # 翠绿
C_UNCOMMITTED = "#EAB308" # 亮黄
C_DIRTY = "#EF4444"       # 警示红
C_BG = "#0F172A"          # 深蓝灰背景

# 这些底色的消息气泡使用黑色文字（统一用大写 hex 比较，避免 ManimColor 与 str 比较报错）
DARK_TEXT_BG = {C_LEADER.upper(), C_UNCOMMITTED.upper(), "#FFFFFF"}


class LogSlot(VGroup):
    """单个日志格子：支持 uncommitted / committed / dirty 三种状态"""
    def __init__(self, term: int, cmd: str, status: str = "uncommitted", **kwargs):
        super().__init__(**kwargs)
        self.term = term
        self.cmd = cmd
        self.status = status

        self.box = RoundedRectangle(
            corner_radius=0.08, width=1.15, height=0.45, stroke_width=2
        )
        self.label = Text(f"T{term}:{cmd}", font=FONT, font_size=16, color=WHITE)
        self.add(self.box, self.label)
        self.set_status(status)

    def set_status(self, status: str):
        self.status = status
        if status == "committed":
            self.box.set_stroke(C_COMMITTED, width=2.5)
            self.box.set_fill(C_COMMITTED, opacity=0.35)
        elif status == "dirty":
            self.box.set_stroke(C_DIRTY, width=2.5)
            self.box.set_fill(C_DIRTY, opacity=0.35)
        else:  # uncommitted
            self.box.set_stroke(C_UNCOMMITTED, width=2)
            self.box.set_fill(C_UNCOMMITTED, opacity=0.12)
        return self


class RaftNode(VGroup):
    """Raft 节点：包含圆形主体、名称、角色标签、Term 徽章、以及下方日志条"""
    def __init__(self, name: str, role: str = "Follower", term: int = 1, **kwargs):
        super().__init__(**kwargs)
        self.node_name = name
        self.role = role
        self.term = term
        self.alive = True
        self.log_slots = []

        self.circle = Circle(radius=0.62, stroke_width=4)
        self.name_txt = Text(name, font=FONT, font_size=26, weight=BOLD, color=WHITE)

        self.term_bg = RoundedRectangle(
            corner_radius=0.1, width=0.72, height=0.32,
            fill_color="#1E293B", fill_opacity=1, stroke_color=WHITE, stroke_width=1.5
        )
        self.term_txt = Text(f"T{term}", font=FONT, font_size=16, color=WHITE)
        self.term_badge = VGroup(self.term_bg, self.term_txt).next_to(self.circle, UP, buff=0.08)

        self.role_txt = Text(role, font=FONT, font_size=16)
        self.role_txt.next_to(self.circle, DOWN, buff=0.12)

        self.cross = Cross(self.circle, stroke_color=C_DIRTY, stroke_width=6).set_opacity(0)
        self.logs_group = VGroup()

        self.add(self.circle, self.name_txt, self.term_badge, self.role_txt, self.cross, self.logs_group)
        self._apply_style()

    def _role_color(self):
        if not self.alive:
            return C_DEAD
        return {
            "Leader": C_LEADER,
            "Follower": C_FOLLOWER,
            "Candidate": C_CANDIDATE,
        }.get(self.role, C_FOLLOWER)

    def _apply_style(self):
        color = self._role_color()
        self.circle.set_stroke(color, width=4)
        self.circle.set_fill(color, opacity=0.18 if self.alive else 0.08)
        self.role_txt.set_color(color)

    def change_role(self, new_role: str, new_term: int = None):
        self.role = new_role
        self.alive = (new_role != "Dead")
        anims = []

        color = self._role_color()
        new_role_txt = Text(
            "Down" if not self.alive else new_role, font=FONT, font_size=16, color=color
        ).move_to(self.role_txt)

        anims.append(self.circle.animate.set_stroke(color).set_fill(color, opacity=0.18 if self.alive else 0.08))
        anims.append(Transform(self.role_txt, new_role_txt))
        anims.append(self.cross.animate.set_opacity(0 if self.alive else 0.9))

        if new_term is not None and new_term != self.term:
            self.term = new_term
            new_term_txt = Text(f"T{new_term}", font=FONT, font_size=16, color=WHITE).move_to(self.term_txt)
            anims.append(Transform(self.term_txt, new_term_txt))

        return anims

    def add_log(self, term: int, cmd: str, status: str = "uncommitted"):
        slot = LogSlot(term, cmd, status)
        if not self.log_slots:
            slot.next_to(self.role_txt, DOWN, buff=0.22)
        else:
            slot.next_to(self.log_slots[-1], DOWN, buff=0.08)
        self.log_slots.append(slot)
        self.logs_group.add(slot)
        return slot


class RaftStory(Scene):
    def construct(self):
        self.camera.background_color = C_BG
        self.caption_mob = None
        self.timeline = []

        stages = [
            ("Act 0: The Single-Server Problem", self.stage_0_single_node),
            ("Act 1: Leader-Based Log Replication", self.stage_1_leader_replication),
            ("Act 2: Leader Election and Terms", self.stage_2_election_and_term),
            ("Act 3: Committing With a Majority", self.stage_3_majority_commit),
            ("Act 4: Only Commit Current-Term Entries (Figure 8)", self.stage_4_current_term_commit),
            ("Act 5: The Election Restriction", self.stage_5_election_restriction),
            ("Act 6: Log Matching and Overwriting", self.stage_6_log_conflict),
        ]
        for name, fn in stages:
            self.timeline.append((name, self.renderer.time))
            fn()

        self.timeline.append(("Summary", self.renderer.time))
        self.end_card()
        self.save_timeline()

    def end_card(self):
        title = Text("Raft core derived: 3 concepts + 2 RPCs", font=FONT, font_size=36, color=C_LEADER)
        todo = Text("Not covered: persistence · linearizable reads · snapshots · membership changes",
                    font=FONT, font_size=22, color="#94A3B8")
        note = Text("A teaching reconstruction, not the paper's original derivation. Paper: raft.github.io/raft.pdf",
                    font=FONT, font_size=22, color="#94A3B8")
        group = VGroup(title, todo, note).arrange(DOWN, buff=0.45)
        if group.width > config.frame_width - 1.0:
            group.scale_to_fit_width(config.frame_width - 1.0)
        self.play(FadeIn(group, shift=UP * 0.3), run_time=1.2)
        self.wait(4.0)

    def save_timeline(self):
        """把各幕起始时间写成 YouTube 章节格式（mm:ss 名称）。"""
        out = Path(config.media_dir) / "timeline.txt"
        out.parent.mkdir(parents=True, exist_ok=True)
        lines = [f"{int(t) // 60:02d}:{int(t) % 60:02d} {name}" for name, t in self.timeline]
        out.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def show_stage_banner(self, title: str, subtitle: str):
        t = Text(title, font=FONT, font_size=40, weight=BOLD, color=WHITE)
        s = Text(subtitle, font=FONT, font_size=24, color="#94A3B8").next_to(t, DOWN, buff=0.35)
        group = VGroup(t, s)
        if group.width > config.frame_width - 1.0:
            group.scale_to_fit_width(config.frame_width - 1.0)
        self.play(FadeIn(group, shift=UP * 0.2), run_time=1.0)
        self.wait(1.6)
        self.play(FadeOut(group, shift=UP * 0.2), run_time=0.8)

    def set_caption(self, text: str, color=WHITE):
        new_cap = Text(text, font=FONT, font_size=22, color=color)
        if new_cap.width > config.frame_width - 1.0:
            new_cap.scale_to_fit_width(config.frame_width - 1.0)
        new_cap.to_edge(DOWN, buff=0.35)
        if self.caption_mob is None:
            self.caption_mob = new_cap
            self.play(FadeIn(self.caption_mob), run_time=0.5)
        else:
            self.play(Transform(self.caption_mob, new_cap), run_time=0.5)

    def clear_stage(self, *mobjects):
        to_remove = list(mobjects)
        if self.caption_mob is not None:
            to_remove.append(self.caption_mob)
            self.caption_mob = None
        if to_remove:
            self.play(*[FadeOut(m) for m in to_remove], run_time=0.8)

    def fly_msg(self, start, end, text: str, color=WHITE, run_time: float = 1.2):
        dark_bg = ManimColor(color).to_hex().upper() in DARK_TEXT_BG
        lbl = Text(text, font=FONT, font_size=15, color=BLACK if dark_bg else WHITE, weight=BOLD)
        pill = RoundedRectangle(
            corner_radius=0.14, width=max(1.0, lbl.width + 0.4), height=0.36,
            fill_color=color, fill_opacity=0.9, stroke_width=0
        )
        msg = VGroup(pill, lbl)

        # 让气泡停靠在节点圆边之外（起点、终点各向内退半个气泡），不再盖住节点名
        start, end = np.array(start, dtype=float), np.array(end, dtype=float)
        vec = end - start
        dist = np.linalg.norm(vec)
        if dist > 1e-6:
            d = vec / dist
            ext = abs(d[0]) * pill.width / 2 + abs(d[1]) * pill.height / 2 + 0.05
            ext = min(ext, dist * 0.35)
            start, end = start + d * ext, end - d * ext

        msg.move_to(start)
        self.play(FadeIn(msg, scale=0.8), run_time=0.25)
        self.play(msg.animate.move_to(end), run_time=run_time, rate_func=smooth)
        self.play(FadeOut(msg, scale=0.8), run_time=0.25)

    def arc_msg(self, a, b, color, run_time: float = 0.8):
        """节点上方的弧形箭头，用于排成一行的多节点场景。"""
        p = a.circle.get_top() + UP * 0.55
        q = b.circle.get_top() + UP * 0.55
        angle = -TAU / 5 if q[0] > p[0] else TAU / 5
        arrow = CurvedArrow(p, q, angle=angle, color=color, stroke_width=5)
        self.play(Create(arrow), run_time=run_time)
        self.play(FadeOut(arrow), run_time=0.25)

    def add_index_labels(self, node):
        labels = VGroup(*[
            Text(f"#{i + 1}", font=FONT, font_size=14, color="#94A3B8").next_to(slot, LEFT, buff=0.12)
            for i, slot in enumerate(node.log_slots)
        ])
        node.add(labels)

    def make_client(self, pos):
        box = RoundedRectangle(corner_radius=0.12, width=1.4, height=0.6, stroke_color="#38BDF8", fill_color="#0284C7", fill_opacity=0.2)
        txt = Text("Client", font=FONT, font_size=20, color="#38BDF8")
        return VGroup(box, txt).move_to(pos)

    def stage_0_single_node(self):
        self.show_stage_banner("Act 0: The Single-Server Problem", "One machine goes down: the service stops and data is lost")

        client = self.make_client(LEFT * 4)
        n1 = RaftNode("N1", role="Leader", term=1).move_to(RIGHT * 1.5 + UP * 0.5)

        self.play(FadeIn(client), FadeIn(n1), run_time=1.0)
        self.set_caption("The client writes x=1 to a single server, N1")
        self.fly_msg(client.get_right(), n1.circle.get_left(), "write x=1", C_LEADER)

        slot1 = n1.add_log(1, "x=1", "committed")
        self.play(FadeIn(slot1, shift=DOWN * 0.15))
        self.wait(1.0)

        self.set_caption("Suddenly: N1 loses power and goes down!", C_DIRTY)
        self.play(*n1.change_role("Dead"), run_time=0.9)
        self.wait(1.0)

        self.set_caption("New request x=2 fails — we need multi-machine backup", C_DIRTY)
        self.fly_msg(client.get_right(), n1.circle.get_left() + LEFT * 0.6, "x=2 failed!", C_DIRTY, run_time=1.0)
        self.wait(1.5)

        self.clear_stage(client, n1)

    def stage_1_leader_replication(self):
        self.show_stage_banner("Act 1: Leader-Based Log Replication", "One Leader takes all writes and replicates them to Followers in order")

        client = self.make_client(LEFT * 5)
        n1 = RaftNode("N1", role="Leader", term=1).move_to(LEFT * 1.2 + UP * 0.8)
        n2 = RaftNode("N2", role="Follower", term=1).move_to(RIGHT * 2.8 + UP * 1.6)
        n3 = RaftNode("N3", role="Follower", term=1).move_to(RIGHT * 2.8 + DOWN * 1.9)

        self.play(FadeIn(client, n1, n2, n3), run_time=1.0)
        self.set_caption("All writes go to the Leader (N1), giving one global order")
        self.fly_msg(client.get_right(), n1.circle.get_left(), "write x=1", C_LEADER)

        s1 = n1.add_log(1, "x=1", "committed")
        self.play(FadeIn(s1))

        self.set_caption("The Leader broadcasts the log to every Follower via AppendEntries")
        m1 = VGroup(
            RoundedRectangle(corner_radius=0.12, width=1.6, height=0.34, fill_color=C_FOLLOWER, fill_opacity=0.9, stroke_width=0),
            Text("Append x=1", font=FONT, font_size=14, color=WHITE)
        ).move_to(n1.circle.get_right() + RIGHT * 0.9)
        m2 = m1.copy()
        self.play(FadeIn(m1), FadeIn(m2), run_time=0.25)
        self.play(m1.animate.move_to(n2.circle.get_left() + LEFT * 0.9), m2.animate.move_to(n3.circle.get_left() + LEFT * 0.9), run_time=1.3)
        self.play(FadeOut(m1), FadeOut(m2), run_time=0.25)

        s2 = n2.add_log(1, "x=1", "committed")
        s3 = n3.add_log(1, "x=1", "committed")
        self.play(FadeIn(s2), FadeIn(s3))
        self.wait(1.6)

        self.clear_stage(client, n1, n2, n3)

    def stage_2_election_and_term(self):
        self.show_stage_banner("Act 2: Leader Election and Terms", "After the Leader fails: randomized timeouts + majority votes elect a new one")

        n1 = RaftNode("N1", role="Leader", term=1).move_to(LEFT * 3.2 + UP * 0.6)
        n2 = RaftNode("N2", role="Follower", term=1).move_to(UP * 1.4 + RIGHT * 1.5)
        n3 = RaftNode("N3", role="Follower", term=1).move_to(DOWN * 1.0 + RIGHT * 1.5)

        self.play(FadeIn(n1, n2, n3), run_time=1.0)
        self.set_caption("Leader N1 suddenly crashes; heartbeats stop", C_DIRTY)
        self.play(*n1.change_role("Dead"), run_time=0.9)
        self.wait(1.0)

        self.set_caption("N2's randomized election timeout fires first: it becomes a Candidate in term T2")
        self.play(*n2.change_role("Candidate", new_term=2), run_time=1.0)
        self.wait(0.8)

        self.set_caption("N2 votes for itself and sends RequestVote(T2) to N3")
        self.fly_msg(n2.circle.get_bottom(), n3.circle.get_top(), "RequestVote T2", C_CANDIDATE, run_time=1.2)

        self.set_caption("N3 has not voted in T2, so it grants its vote to N2")
        self.play(*n3.change_role("Follower", new_term=2), run_time=0.6)
        self.fly_msg(n3.circle.get_top(), n2.circle.get_bottom(), "Vote Granted ✓", C_COMMITTED, run_time=1.2)

        self.set_caption("N2 gets 2/3 votes, a majority, and becomes the T2 Leader!", C_LEADER)
        self.play(*n2.change_role("Leader", new_term=2), run_time=1.0)
        self.wait(1.6)

        self.clear_stage(n1, n2, n3)

    def stage_3_majority_commit(self):
        self.show_stage_banner("Act 3: Committing With a Majority", "An entry is committed only after a majority of nodes store it")

        client = self.make_client(LEFT * 5)
        n1 = RaftNode("N1", role="Leader", term=1).move_to(LEFT * 1.2 + UP * 0.8)
        n2 = RaftNode("N2", role="Follower", term=1).move_to(RIGHT * 2.8 + UP * 1.6)
        n3 = RaftNode("N3", role="Follower", term=1).move_to(RIGHT * 2.8 + DOWN * 1.9)

        self.play(FadeIn(client, n1, n2, n3), run_time=1.0)
        self.set_caption("Leader receives x=3 and appends it locally (yellow = uncommitted)")
        self.fly_msg(client.get_right(), n1.circle.get_left(), "write x=3", C_UNCOMMITTED)

        s1 = n1.add_log(1, "x=3", "uncommitted")
        self.play(FadeIn(s1))
        self.wait(0.8)

        self.set_caption("Replicating to Followers in parallel (assume N3's network is slow)")
        self.fly_msg(n1.circle.get_right(), n2.circle.get_left(), "Append x=3", C_FOLLOWER, run_time=1.1)
        s2 = n2.add_log(1, "x=3", "uncommitted")
        self.play(FadeIn(s2))

        self.fly_msg(n2.circle.get_left(), n1.circle.get_right(), "ACK ✓", C_COMMITTED, run_time=1.1)

        self.set_caption("N1 + N2 = 2/3, a majority! Entry is committed (green); reply OK to the client", C_COMMITTED)
        self.play(
            s1.box.animate.set_stroke(C_COMMITTED, width=2.5).set_fill(C_COMMITTED, opacity=0.35),
            s2.box.animate.set_stroke(C_COMMITTED, width=2.5).set_fill(C_COMMITTED, opacity=0.35),
            run_time=0.8
        )
        self.fly_msg(n1.circle.get_left(), client.get_right(), "OK ✓", C_COMMITTED, run_time=1.1)
        self.set_caption("Note: a Leader commits current-term entries by counting replicas (see Act 4)", C_LEADER)
        self.wait(2.2)

        self.clear_stage(client, n1, n2, n3)

    def stage_5_election_restriction(self):
        self.show_stage_banner("Act 5: The Election Restriction", "A node with an out-of-date log must never become Leader")

        n1 = RaftNode("N1", role="Follower", term=1).move_to(LEFT * 3.0 + UP * 1.0)
        n2 = RaftNode("N2", role="Follower", term=1).move_to(UP * 1.0)
        n3 = RaftNode("N3", role="Follower", term=1).move_to(RIGHT * 3.0 + UP * 1.0)

        n1.add_log(1, "x=1", "committed")
        n1.add_log(1, "y=2", "committed")
        n2.add_log(1, "x=1", "committed")
        n2.add_log(1, "y=2", "committed")
        n3.add_log(1, "x=1", "committed")

        self.play(FadeIn(n1, n2, n3), run_time=1.0)
        self.set_caption("N3's log is behind (missing y=2), but it times out first and asks for votes")
        self.play(*n3.change_role("Candidate", new_term=2), run_time=0.8)

        self.fly_msg(n3.circle.get_left(), n2.circle.get_right(), "Vote? (last=1)", C_CANDIDATE, run_time=1.2)
        self.set_caption("N2 compares last log term, then length: mine is newer — vote refused!", C_DIRTY)
        self.fly_msg(n2.circle.get_right(), n3.circle.get_left(), "Reject ✗", C_DIRTY, run_time=1.1)

        self.set_caption("N1 refuses too, so a new Leader always holds every committed entry", C_COMMITTED)
        self.wait(2.0)

        self.clear_stage(n1, n2, n3)

    def stage_4_current_term_commit(self):
        self.show_stage_banner("Act 4: Only Commit Current-Term Entries", "Why is \"on a majority\" not enough for old-term entries? (Figure 8)")

        xs = [-5.2, -2.6, 0, 2.6, 5.2]
        s1 = RaftNode("S1", role="Leader", term=2).move_to(RIGHT * xs[0] + UP * 0.2)
        s2 = RaftNode("S2", role="Follower", term=2).move_to(RIGHT * xs[1] + UP * 0.2)
        s3 = RaftNode("S3", role="Follower", term=1).move_to(RIGHT * xs[2] + UP * 0.2)
        s4 = RaftNode("S4", role="Follower", term=1).move_to(RIGHT * xs[3] + UP * 0.2)
        s5 = RaftNode("S5", role="Follower", term=1).move_to(RIGHT * xs[4] + UP * 0.2)
        nodes = [s1, s2, s3, s4, s5]
        for n in nodes:
            n.add_log(1, "x", "committed")

        self.play(FadeIn(*nodes), run_time=1.0)

        # (a) S1 在 T2 写入 a，只复制给 S2
        self.set_caption("(a) S1 leads T2, writes T2:a, replicates it only to S2, then crashes")
        a1 = s1.add_log(2, "a", "uncommitted")
        self.play(FadeIn(a1))
        self.arc_msg(s1, s2, C_FOLLOWER)
        a2 = s2.add_log(2, "a", "uncommitted")
        self.play(FadeIn(a2))
        self.play(*s1.change_role("Dead"), run_time=0.8)
        self.wait(0.6)

        # (b) S5 凭 S3、S4 的票在 T3 当选，写入 b 后宕机
        self.set_caption("(b) S5 wins T3 with votes from S3 and S4, writes T3:b, then crashes")
        self.play(*s5.change_role("Candidate", new_term=3), run_time=0.8)
        self.arc_msg(s4, s5, C_COMMITTED)
        self.arc_msg(s3, s5, C_COMMITTED)
        self.play(*s3.change_role("Follower", new_term=3), *s4.change_role("Follower", new_term=3),
                  *s5.change_role("Leader"), run_time=0.8)
        b5 = s5.add_log(3, "b", "uncommitted")
        self.play(FadeIn(b5))
        self.play(*s5.change_role("Dead"), run_time=0.8)
        self.wait(0.6)

        # (c) S1 重启，T4 当选，把 a 复制给 S3：多数派持有，但它是旧任期日志
        self.set_caption("(c) S1 restarts, wins T4, copies T2:a to S3: now on 3 of 5 nodes")
        self.play(*s1.change_role("Candidate", new_term=4), run_time=0.8)
        self.arc_msg(s2, s1, C_COMMITTED)
        self.arc_msg(s3, s1, C_COMMITTED)
        self.play(*s2.change_role("Follower", new_term=4), *s3.change_role("Follower", new_term=4),
                  *s1.change_role("Leader"), run_time=0.8)
        self.arc_msg(s1, s3, C_FOLLOWER)
        a3 = s3.add_log(2, "a", "uncommitted")
        self.play(FadeIn(a3))
        self.set_caption("T2:a is on a majority, but it is an old-term entry — it must NOT be committed!", C_DIRTY)
        self.play(*[Indicate(x, color=C_DIRTY) for x in (a1, a2, a3)], run_time=1.4)
        self.wait(1.0)

        # (d) S1 宕机，S5 凭更新的日志当选，覆盖 a
        self.set_caption("(d) S1 crashes; S5's last log (T3) is newer, so it wins and overwrites T2:a", C_DIRTY)
        self.play(*s1.change_role("Dead"), run_time=0.8)
        self.play(*s5.change_role("Candidate", new_term=5), run_time=0.8)
        self.arc_msg(s4, s5, C_COMMITTED)
        self.arc_msg(s3, s5, C_COMMITTED)
        self.play(*s5.change_role("Leader"),
                  *s2.change_role("Follower", new_term=5), *s3.change_role("Follower", new_term=5),
                  *s4.change_role("Follower", new_term=5), run_time=0.8)
        self.arc_msg(s5, s3, C_LEADER)
        self.play(
            Transform(a2, LogSlot(3, "b", "uncommitted").move_to(a2)),
            Transform(a3, LogSlot(3, "b", "uncommitted").move_to(a3)),
            run_time=1.0,
        )
        self.set_caption("If T2:a had been committed, it was just overwritten — a committed entry lost!", C_DIRTY)
        self.wait(2.0)

        self.set_caption("Rule: count replicas only for current-term entries; older ones commit indirectly", C_COMMITTED)
        self.wait(3.0)

        self.clear_stage(*nodes)

    def stage_6_log_conflict(self):
        self.show_stage_banner("Act 6: Log Matching and Overwriting", "Leader backs up nextIndex until logs match, then overwrites divergent entries")

        n1 = RaftNode("N1", role="Leader", term=2).move_to(LEFT * 3.8 + UP * 1.0)
        n3 = RaftNode("N3", role="Follower", term=1).move_to(RIGHT * 3.8 + UP * 1.0)

        n1.add_log(1, "x=1", "committed")
        n1.add_log(2, "y=2", "committed")
        n1.add_log(2, "z=9", "committed")
        n3.add_log(1, "x=1", "committed")
        d2 = n3.add_log(1, "d1", "dirty")
        d3 = n3.add_log(1, "d2", "dirty")
        self.add_index_labels(n1)
        self.add_index_labels(n3)

        self.play(FadeIn(n1, n3), run_time=1.0)
        self.set_caption("Reconnected N3 carries two uncommitted dirty entries (T1:d1, T1:d2)")
        self.play(Indicate(d2, color=C_DIRTY), Indicate(d3, color=C_DIRTY), run_time=1.0)

        def ni_text(v):
            return Text(f"nextIndex[N3] = {v}", font=FONT, font_size=24, color=C_LEADER).move_to(UP * 2.4)

        ni = ni_text(4)
        self.set_caption("N1 probes from the end: prev=(#3, T2), with leaderCommit attached")
        self.play(FadeIn(ni))
        self.fly_msg(n1.circle.get_right(), n3.circle.get_left(), "prev=(#3,T2)", C_LEADER, run_time=1.2)
        self.set_caption("N3's #3 is T1, not T2: mismatch → reject", C_DIRTY)
        self.fly_msg(n3.circle.get_left(), n1.circle.get_right(), "Reject ✗", C_DIRTY, run_time=1.0)
        self.play(Transform(ni, ni_text(3)), run_time=0.6)

        self.set_caption("Leader steps nextIndex back and retries with prev=(#2, T2)")
        self.fly_msg(n1.circle.get_right(), n3.circle.get_left(), "prev=(#2,T2)", C_LEADER, run_time=1.2)
        self.set_caption("N3's #2 is still T1 → reject again", C_DIRTY)
        self.fly_msg(n3.circle.get_left(), n1.circle.get_right(), "Reject ✗", C_DIRTY, run_time=1.0)
        self.play(Transform(ni, ni_text(2)), run_time=0.6)

        self.set_caption("One more step back: prev=(#1, T1) — N3's #1 is T1 → match!", C_COMMITTED)
        self.fly_msg(n1.circle.get_right(), n3.circle.get_left(), "prev=(#1,T1) + 2 entries", C_LEADER, run_time=1.4)

        self.set_caption("N3 drops entries from #2 on, appends T2:y=2, T2:z=9, commits up to leaderCommit", C_COMMITTED)
        self.play(
            *n3.change_role("Follower", new_term=2),
            Transform(d2, LogSlot(2, "y=2", "committed").move_to(d2)),
            Transform(d3, LogSlot(2, "z=9", "committed").move_to(d3)),
            run_time=1.2,
        )
        self.wait(2.0)

        self.clear_stage(n1, n3, ni)


class RaftThumbnail(Scene):
    """YouTube 缩略图：manim -s -qh raft_derivation.py RaftThumbnail"""
    def construct(self):
        self.camera.background_color = C_BG
        title = Text("Raft From Scratch", font=FONT, font_size=96, weight=BOLD, color=WHITE)
        sub = Text("Consensus · 7-Act Animation", font=FONT, font_size=44, color=C_LEADER)
        head = VGroup(title, sub).arrange(DOWN, buff=0.35).to_edge(UP, buff=0.7)

        roles = ["Follower", "Leader", "Follower"]
        nodes = VGroup(*[RaftNode(f"N{i + 1}", role=r, term=2) for i, r in enumerate(roles)])
        for n in nodes:
            n.add_log(1, "x=1", "committed")
            n.add_log(2, "y=2", "committed")
        nodes.arrange(RIGHT, buff=2.4).scale(1.35).to_edge(DOWN, buff=0.5)
        self.add(head, nodes)
