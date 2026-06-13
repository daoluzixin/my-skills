---
name: claim-oss-issue
description: 开源项目 Issue 认领流程指南。当用户想要认领开源项目的 issue、在 GitHub 上表达贡献意向、写 issue 评论认领任务、或者问"怎么认领这个 issue"、"我想做这个 feature"、"帮我写认领评论"时使用。也适用于用户想了解开源贡献的最佳实践、如何写 feature proposal、如何在 roadmap issue 下认领子任务等场景。
---

# 开源项目 Issue 认领流程

## 核心原则

### 1. 先证伪再动手

发评论前做三件事：

- 搜 open PR 确认没人在做（`gh pr list --search "关键词"`）
- 翻 issue 评论确认没人认领
- 看 stale bot 有没有标记（被标 stale 的 issue 可能已经不被优先考虑）

重复劳动是开源贡献里最大的浪费。

### 2. 方案是入场券，表态不是

"I'd like to work on X" 是废话，每个人都可以说。真正让维护者把任务交给你的是"我理解了现有架构的约束 + 我的方案是这样 + 我知道哪里会踩坑"。展示理解力比展示热情有效。

### 3. 承诺的边界要比能力的边界窄

没跑过的实验不说"更稳定"，没验证的方案不说"零侵入"。措辞留退路——"my inclination is" 比 "this will" 安全，说错了可以调整而不是打脸。

### 4. 主动暴露风险比被发现好

方案有外部依赖就说清楚，有已知的技术挑战就正面回应，有不确定的设计决策就问出来。维护者最怕的不是你的方案有问题，而是 PR 做到一半才暴露问题。

### 5. 最小可交付单元优先

分阶段不是为了显得有规划，而是为了让第一个 PR 足够小、足够独立、足够容易 review。一个能合并的小 PR 比一个永远 WIP 的大 PR 有价值一百倍。

### 6. 详略取决于信息密度的缺口

issue 描述越模糊，你的评论越需要详细（帮维护者定义 scope）。issue 描述越具体，你的评论越需要简洁（证明你读懂了就行）。用力程度匹配信息缺口，不多不少。

### 7. Draft PR 是最强的认领信号

评论只是意向，代码才是事实。开源社区的潜规则是"谁先有可工作的代码谁就是 owner"。尽早开 draft PR，哪怕只有骨架。

---

## 执行流程

当用户说"我想认领这个 issue"或类似意图时，按以下步骤执行：

### Step 1: 调研（必须先做）

```bash
# 确认 issue 存在且 open
gh issue view ISSUE_NUMBER --repo OWNER/REPO

# 查看评论，确认没人认领
gh issue view ISSUE_NUMBER --repo OWNER/REPO --comments

# 搜索相关 PR，确认没人在做
gh pr list --repo OWNER/REPO --state open --search "关键词"
gh pr list --repo OWNER/REPO --state all --search "关键词"

# 了解维护者和社区风格
gh api repos/OWNER/REPO/commits --jq '.[0:10] | .[] | {author: .author.login, message: .commit.message[:60]}'
```

### Step 2: 分析

- 确认 issue 的需求边界（模糊 vs 具体）
- 理解项目架构中相关模块的现有模式
- 识别技术挑战和设计决策点
- 判断评论应该详细还是简洁（原则 6）

### Step 3: 起草评论

根据场景选择模板（见下方），写好后先给用户看，不要直接发。

### Step 4: 用户确认后发送

```bash
# 将评论内容写入临时文件
# 使用 --body-file 发送（避免 shell 转义问题）
gh issue comment ISSUE_NUMBER --repo OWNER/REPO --body-file /path/to/comment.md
```

### Step 5: 后续跟进建议

告知用户下一步：开 draft PR、等待回复、准备代码。

---

## 评论结构模板

### 场景 A：Roadmap 条目认领（模糊需求，需要你定义 scope）

```markdown
Hi @maintainer,

I'd like to work on **"任务名称"**. I recently submitted PR #XXX (简述),
and am looking to take this on as my next contribution.

**My rough plan:**

**Phase 1 (initial PR):** [最小可交付单元的具体描述]

- 组件 1 的一句话描述
- 组件 2 的一句话描述
- 组件 3 的一句话描述

All code under `path/to/new/code/`, zero changes to existing paths.

**Phase 2:** [扩展方向的简述，不过度承诺]

For [关键设计决策], my inclination is [你的推荐方案] — [一句话理由].
Happy to adjust if you have a different preference.

**One question:** [唯一一个真正需要维护者拍板的问题]

Happy to open a draft PR early for feedback. Thanks!
```

### 场景 B：具体 Issue 认领（需求明确，证明你读懂了就行）

```markdown
Hi @maintainer,

I'd like to take this on. My approach would be:

1. [具体步骤 1]
2. [具体步骤 2]
3. [具体步骤 3]

I can have a draft PR up by [时间估计]. Let me know if this direction works.
```

### 场景 C：已有讨论/技术争议的 Issue

```markdown
Hi, I'd like to work on this.

Regarding [某人提出的观点]: [正面回应，说明你的方案如何处理]

My plan: [简述方案]

[如果有外部依赖] Note: this depends on [外部改动], which is currently [状态].
I'll [你的应对策略].
```

---

## 写作风格指南

### 该做的

- 用 "my inclination is" 而非 "this will"
- 用 "I'd like to" 而非 "I want to"
- 给出推荐方案 + 理由，而非纯抛选项让维护者选
- 提到你已有的贡献（PR、issue 讨论）建立信任
- 代码名用反引号包裹（`ClassName`、`file_path.py`）
- 结尾加 "Happy to open a draft PR early for feedback"

### 不该做的

- 不要写超过 30 行（认领评论不是 RFC）
- 不要解释维护者自己写的东西为什么有价值（他知道）
- 不要承诺没有数据支撑的性能声明
- 不要一次问超过 1-2 个问题
- 不要用 "I think"、"maybe"、"perhaps" 修饰核心方案
- 不要在第一条评论里就展开所有细节（被问到再展开）

---

## 发送后的跟进策略

1. **等待回复**：维护者通常 1-7 天回复。超过 7 天没回复可以 ping 一次。
2. **尽快开 Draft PR**：不管维护者回没回复，如果你有信心方向对，就开始写代码。Draft PR 是最强的认领信号。
3. **PR 描述里 link issue**：`Closes #XXX` 或 `Relates to #XXX`。
4. **如果被拒绝或方向调整**：不要争辩，按维护者的反馈调整方案，展示灵活性。

---

## 选择 Issue 的决策框架

评估一个 issue 是否值得认领：

| 维度 | 加分 | 减分 |
|------|------|------|
| 竞争 | 没人认领/没有相关 PR | 已有人在做/有 WIP PR |
| 响应 | 维护者活跃、回复快 | 标了 stale、维护者不活跃 |
| 难度 | 匹配你的技术栈 | 需要你没有的硬件/权限 |
| 周期 | 能在 1-2 周内出 PR | 需要数月、依赖外部改动 |
| 价值 | 简历亮眼、技术前沿 | 纯文档/纯重构、无叙事性 |
| 隔离性 | 新增文件为主、不动核心路径 | 需要改核心接口、影响面大 |

优先选：没人做 + 维护者活跃 + 难度匹配 + 能快速出 PR + 隔离性好的 issue。

---

## 常见问题

**Q: 评论发了但维护者没回复怎么办？**
A: 7 天后 ping 一次。如果 14 天还没回复，直接开 draft PR 用代码说话。

**Q: 有人比我先评论说想做，但没有 PR，我还能做吗？**
A: 可以。如果对方超过 2 周没有动静（没开 PR、没更新），你可以礼貌地说 "I noticed this hasn't been picked up yet — happy to take it on if [原认领者] is no longer working on it."

**Q: 维护者说方向不对怎么办？**
A: 感谢反馈，问清楚他期望的方向，调整方案重新提。灵活性本身就是加分项。

**Q: 要不要在评论里 @ 维护者？**
A: 如果 issue 是他开的，不用 @（他会收到通知）。如果是别人开的 issue 但你想让特定维护者看到，可以 @。
