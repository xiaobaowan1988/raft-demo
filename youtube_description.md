# YouTube 发布文案

**标题**：从 0 推导 Raft 共识算法（7 幕动画讲解）

**说明**：
用动画从"单机宕机"出发，一步步补出 Raft 的核心：角色、任期、日志，以及 RequestVote / AppendEntries 两个 RPC。

> 说明：这是一种教学上的重构，并非 Raft 论文作者的原始推导思路。论文的设计方法是把共识问题分解为选主、日志复制、安全性和成员变更，并缩小状态空间。
> 原文：In Search of an Understandable Consensus Algorithm — https://raft.github.io/raft.pdf

本视频未覆盖：持久化、客户端幂等与线性一致读、日志快照、成员变更。

章节：
00:00 第 0 幕：单机困境
00:15 第 1 幕：主从日志复制
00:28 第 2 幕：选主与任期
00:46 第 3 幕：多数派提交
01:06 第 4 幕：只提交当前任期的日志 (Figure 8)
01:45 第 5 幕：选举限制
01:57 第 6 幕：日志对齐与覆盖
02:21 总结

**标签**：Raft, 共识算法, 分布式系统, 分布式一致性, Manim, 动画讲解

**缩略图**：用 `manim -s -qh raft_derivation.py RaftThumbnail` 生成。
