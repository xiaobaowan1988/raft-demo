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
            "宕机" if not self.alive else new_role, font=FONT, font_size=16, color=color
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

        self.stage_0_single_node()
        self.stage_1_leader_replication()
        self.stage_2_election_and_term()
        self.stage_3_majority_commit()
        self.stage_4_election_restriction()
        self.stage_5_log_conflict()

        end_txt = Text("Raft 核心推导完成：3 个概念 + 2 个 RPC", font=FONT, font_size=36, color=C_LEADER)
        self.play(FadeIn(end_txt, shift=UP * 0.3), run_time=1.2)
        self.wait(2.5)

    def show_stage_banner(self, title: str, subtitle: str):
        t = Text(title, font=FONT, font_size=40, weight=BOLD, color=WHITE)
        s = Text(subtitle, font=FONT, font_size=24, color="#94A3B8").next_to(t, DOWN, buff=0.35)
        group = VGroup(t, s)
        self.play(FadeIn(group, shift=UP * 0.2), run_time=1.0)
        self.wait(1.6)
        self.play(FadeOut(group, shift=UP * 0.2), run_time=0.8)

    def set_caption(self, text: str, color=WHITE):
        new_cap = Text(text, font=FONT, font_size=22, color=color).to_edge(DOWN, buff=0.35)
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
        pill = RoundedRectangle(
            corner_radius=0.14, width=max(1.2, len(text) * 0.16 + 0.4), height=0.36,
            fill_color=color, fill_opacity=0.9, stroke_width=0
        )
        lbl = Text(text, font=FONT, font_size=15, color=BLACK if ManimColor(color).to_hex().upper() in DARK_TEXT_BG else WHITE, weight=BOLD)
        msg = VGroup(pill, lbl).move_to(start)
        self.play(FadeIn(msg, scale=0.8), run_time=0.25)
        self.play(msg.animate.move_to(end), run_time=run_time, rate_func=smooth)
        self.play(FadeOut(msg, scale=0.8), run_time=0.25)

    def make_client(self, pos):
        box = RoundedRectangle(corner_radius=0.12, width=1.4, height=0.6, stroke_color="#38BDF8", fill_color="#0284C7", fill_opacity=0.2)
        txt = Text("Client", font=FONT, font_size=20, color="#38BDF8")
        return VGroup(box, txt).move_to(pos)

    def stage_0_single_node(self):
        self.show_stage_banner("第 0 幕：单机困境", "一台机器宕机，服务立刻中断、数据丢失")

        client = self.make_client(LEFT * 4)
        n1 = RaftNode("N1", role="Leader", term=1).move_to(RIGHT * 1.5 + UP * 0.5)

        self.play(FadeIn(client), FadeIn(n1), run_time=1.0)
        self.set_caption("客户端向单台服务器 N1 写入数据 x=1")
        self.fly_msg(client.get_right(), n1.circle.get_left(), "写 x=1", C_LEADER)

        slot1 = n1.add_log(1, "x=1", "committed")
        self.play(FadeIn(slot1, shift=DOWN * 0.15))
        self.wait(1.0)

        self.set_caption("突然：N1 断电宕机！", C_DIRTY)
        self.play(*n1.change_role("Dead"), run_time=0.9)
        self.wait(1.0)

        self.set_caption("新请求 x=2 全部失败 —— 必须引入多机备份", C_DIRTY)
        self.fly_msg(client.get_right(), n1.circle.get_left() + LEFT * 0.6, "x=2 失败!", C_DIRTY, run_time=1.0)
        self.wait(1.5)

        self.clear_stage(client, n1)

    def stage_1_leader_replication(self):
        self.show_stage_banner("第 1 幕：主从日志复制", "由唯一 Leader 接收写请求，并按顺序同步给 Follower")

        client = self.make_client(LEFT * 5)
        n1 = RaftNode("N1", role="Leader", term=1).move_to(LEFT * 1.2 + UP * 0.8)
        n2 = RaftNode("N2", role="Follower", term=1).move_to(RIGHT * 2.8 + UP * 1.6)
        n3 = RaftNode("N3", role="Follower", term=1).move_to(RIGHT * 2.8 + DOWN * 1.9)

        self.play(FadeIn(client, n1, n2, n3), run_time=1.0)
        self.set_caption("所有写请求统一发给 Leader (N1)，保证全局唯一顺序")
        self.fly_msg(client.get_right(), n1.circle.get_left(), "写 x=1", C_LEADER)

        s1 = n1.add_log(1, "x=1", "committed")
        self.play(FadeIn(s1))

        self.set_caption("Leader 通过 AppendEntries 将日志广播给所有 Follower")
        m1 = VGroup(
            RoundedRectangle(corner_radius=0.12, width=1.6, height=0.34, fill_color=C_FOLLOWER, fill_opacity=0.9, stroke_width=0),
            Text("Append x=1", font=FONT, font_size=14, color=WHITE)
        ).move_to(n1.circle.get_right())
        m2 = m1.copy()
        self.play(FadeIn(m1), FadeIn(m2), run_time=0.25)
        self.play(m1.animate.move_to(n2.circle.get_left()), m2.animate.move_to(n3.circle.get_left()), run_time=1.3)
        self.play(FadeOut(m1), FadeOut(m2), run_time=0.25)

        s2 = n2.add_log(1, "x=1", "committed")
        s3 = n3.add_log(1, "x=1", "committed")
        self.play(FadeIn(s2), FadeIn(s3))
        self.wait(1.6)

        self.clear_stage(client, n1, n2, n3)

    def stage_2_election_and_term(self):
        self.show_stage_banner("第 2 幕：选主与任期 (Term)", "Leader 宕机后，通过随机超时 + 多数派投票选出新主")

        n1 = RaftNode("N1", role="Leader", term=1).move_to(LEFT * 3.2 + UP * 0.6)
        n2 = RaftNode("N2", role="Follower", term=1).move_to(UP * 1.4 + RIGHT * 1.5)
        n3 = RaftNode("N3", role="Follower", term=1).move_to(DOWN * 1.0 + RIGHT * 1.5)

        self.play(FadeIn(n1, n2, n3), run_time=1.0)
        self.set_caption("Leader N1 突然宕机，心跳停止", C_DIRTY)
        self.play(*n1.change_role("Dead"), run_time=0.9)
        self.wait(1.0)

        self.set_caption("N2 的随机选举超时率先到期，切换为 Candidate，任期变为 T2")
        self.play(*n2.change_role("Candidate", new_term=2), run_time=1.0)
        self.wait(0.8)

        self.set_caption("N2 投自己一票，并向 N3 发送 RequestVote(T2) 拉票")
        self.fly_msg(n2.circle.get_bottom(), n3.circle.get_top(), "RequestVote T2", C_CANDIDATE, run_time=1.2)

        self.set_caption("N3 在 T2 尚未投过票，同意投票给 N2")
        self.play(*n3.change_role("Follower", new_term=2), run_time=0.6)
        self.fly_msg(n3.circle.get_top(), n2.circle.get_bottom(), "Vote Granted ✓", C_COMMITTED, run_time=1.2)

        self.set_caption("N2 获得 2/3 多数派选票，晋升为 T2 新 Leader！", C_LEADER)
        self.play(*n2.change_role("Leader", new_term=2), run_time=1.0)
        self.wait(1.6)

        self.clear_stage(n1, n2, n3)

    def stage_3_majority_commit(self):
        self.show_stage_banner("第 3 幕：多数派提交 (Quorum)", "日志必须复制到超过半数节点，才能标记为已提交")

        client = self.make_client(LEFT * 5)
        n1 = RaftNode("N1", role="Leader", term=1).move_to(LEFT * 1.2 + UP * 0.8)
        n2 = RaftNode("N2", role="Follower", term=1).move_to(RIGHT * 2.8 + UP * 1.6)
        n3 = RaftNode("N3", role="Follower", term=1).move_to(RIGHT * 2.8 + DOWN * 1.9)

        self.play(FadeIn(client, n1, n2, n3), run_time=1.0)
        self.set_caption("Leader 收到 x=3，先写入本地日志（黄色 = 未提交）")
        self.fly_msg(client.get_right(), n1.circle.get_left(), "写 x=3", C_UNCOMMITTED)

        s1 = n1.add_log(1, "x=3", "uncommitted")
        self.play(FadeIn(s1))
        self.wait(0.8)

        self.set_caption("并行复制给 Follower（假设 N3 网络卡顿）")
        self.fly_msg(n1.circle.get_right(), n2.circle.get_left(), "Append x=3", C_FOLLOWER, run_time=1.1)
        s2 = n2.add_log(1, "x=3", "uncommitted")
        self.play(FadeIn(s2))

        self.fly_msg(n2.circle.get_left(), n1.circle.get_right(), "ACK ✓", C_COMMITTED, run_time=1.1)

        self.set_caption("N1 + N2 已达 2/3 多数派！日志转为已提交（绿色），回复客户端成功", C_COMMITTED)
        self.play(
            s1.box.animate.set_stroke(C_COMMITTED, width=2.5).set_fill(C_COMMITTED, opacity=0.35),
            s2.box.animate.set_stroke(C_COMMITTED, width=2.5).set_fill(C_COMMITTED, opacity=0.35),
            run_time=0.8
        )
        self.fly_msg(n1.circle.get_left(), client.get_right(), "OK ✓", C_COMMITTED, run_time=1.1)
        self.wait(1.6)

        self.clear_stage(client, n1, n2, n3)

    def stage_4_election_restriction(self):
        self.show_stage_banner("第 4 幕：选举限制", "日志落后的节点，绝对不能被选为新 Leader")

        n1 = RaftNode("N1", role="Follower", term=1).move_to(LEFT * 3.0 + UP * 1.0)
        n2 = RaftNode("N2", role="Follower", term=1).move_to(UP * 1.0)
        n3 = RaftNode("N3", role="Follower", term=1).move_to(RIGHT * 3.0 + UP * 1.0)

        n1.add_log(1, "x=1", "committed")
        n1.add_log(1, "y=2", "committed")
        n2.add_log(1, "x=1", "committed")
        n2.add_log(1, "y=2", "committed")
        n3.add_log(1, "x=1", "committed")

        self.play(FadeIn(n1, n2, n3), run_time=1.0)
        self.set_caption("N3 日志落后（缺少 y=2），但它率先超时并拉票")
        self.play(*n3.change_role("Candidate", new_term=2), run_time=0.8)

        self.fly_msg(n3.circle.get_left(), n2.circle.get_right(), "Vote? (last=1)", C_CANDIDATE, run_time=1.2)
        self.set_caption("N2 对比日志：我的日志比你新，直接拒绝投票！", C_DIRTY)
        self.fly_msg(n2.circle.get_right(), n3.circle.get_left(), "拒绝 ✗", C_DIRTY, run_time=1.1)

        self.set_caption("同理 N1 也会拒绝，从而保证新 Leader 必然拥有所有已提交日志", C_COMMITTED)
        self.wait(2.0)

        self.clear_stage(n1, n2, n3)

    def stage_5_log_conflict(self):
        self.show_stage_banner("第 5 幕：日志对齐与覆盖", "强制以新 Leader 为准，回退校验并覆盖分叉的脏日志")

        n1 = RaftNode("N1", role="Leader", term=2).move_to(LEFT * 2.5 + UP * 1.0)
        n3 = RaftNode("N3", role="Follower", term=1).move_to(RIGHT * 2.5 + UP * 1.0)

        n1.add_log(1, "x=1", "committed")
        n1.add_log(2, "z=9", "committed")

        n3.add_log(1, "x=1", "committed")
        dirty_slot = n3.add_log(1, "dirty", "dirty")

        self.play(FadeIn(n1, n3), run_time=1.0)
        self.set_caption("断网恢复的 N3 带着一条未提交的脏日志 T1:dirty")
        self.play(Indicate(dirty_slot, color=C_DIRTY), run_time=1.0)

        self.set_caption("新 Leader N1 发送 AppendEntries，携带前一条日志校验位 (idx=1, T1)")
        self.fly_msg(n1.circle.get_right(), n3.circle.get_left(), "prev=(1,T1) + T2:z=9", C_LEADER, run_time=1.4)

        self.set_caption("N3 校验 idx=1 匹配，直接用 Leader 的 T2:z=9 覆盖本地脏日志！", C_COMMITTED)
        clean_slot = LogSlot(2, "z=9", "committed").move_to(dirty_slot)
        self.play(
            *n3.change_role("Follower", new_term=2),
            Transform(dirty_slot, clean_slot),
            run_time=1.2
        )
        self.wait(2.0)

        self.clear_stage(n1, n3)
