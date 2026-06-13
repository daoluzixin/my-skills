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

### 8. 有设计决策要拍板时，认领评论就是一份 RFC（"30 行规则"在此失效）

常规认领评论不超过 30 行（见写作风格）。但有一类 issue 例外：当 issue 本身带 `[RFC]` 标签、或者认领时你发现"维护者要的精确目标在现有架构下做不到 / 有多个近似方案各有取舍 / 有一个关键设计决策必须维护者拍板"，这时认领评论本身就应该写成一份微型 RFC，详细是优点而非啰嗦。判定标准很简单：**如果你不把方案摊开，维护者就无法做出那个决策**——那就摊开。

这与原则 6（详略匹配信息缺口）一致：歧义和决策缺口越大，评论越该详细。强行砍到 30 行会把"我理解了约束、我看到了别人没看到的障碍"这个最值钱的认领资本删掉，反而退化成一句空表态。RFC 式认领的标准结构和打磨清单见下方"场景 D"。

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

### 场景 D：RFC 式认领（精确目标不可行 / 多方案取舍 / 需维护者拍板设计决策）

适用于原则 8 判定为 RFC 的 issue。不受 30 行限制，但每一段都要有信息密度，不灌水。标准结构（每块一个小标题，便于维护者扫读）：

```markdown
Hi @maintainer, I'd like to pick this up. [一句话：我已通读相关实现 / 我之前的相关贡献是 #XXX]，
想在写代码前先对齐方案。

**Confirming the gap.**（确认需求）用我自己的表述重述现状实现实际在做什么、
issue 真正要的是什么，点出两者差在哪几处。证明"我读懂了"，且不评判对方的表述
（用"I'll use X for clarity"而非"your description is wrong"）。

**The core obstacle.**（暴露障碍）说清这个需求为什么不能直接照搬实现——它撞上了
现有架构的某个硬约束（例如：依赖一个拿不到的接口/数据；依赖一个尚未合入的改动；
需要改动高风险的核心路径；有无法两全的根本权衡）。结论：任何方案都得绕这个约束走，
绕法本身就是设计决策——代码和文档里都要把这个约束诚实标注。这是 RFC 式认领最值钱的一段。

**Landable options, with a preference.**（给带取舍的方案）列 2-3 个可落地方案，
每个写清它绕过约束的代价/副作用/适用边界。表明倾向（"my inclination is A"）
并说清理由，不强行替维护者决定。

**Making the choice decidable.**（把决策变得可拍板）用一两句点破各方案的**实质差别**
到底落在哪一处——别让维护者面对一堆选项却不知道在选什么。

**Implementation & PR split.**（实现与拆分）说明复用了哪些现有代码、要新增什么、
为什么分阶段。第一个 PR 必须最小可独立 review（原则 5）。

**On validation.**（可证伪的验证承诺）给一个具体、可证伪的验证计划——把"我相信这样行"
变成"这样可以被检验"（例如：附基准测试/对照数据、边界用例、与既有实现的等价性测试）。
方案越偏离精确解、评论越长，越需要这样一个验证锚点，否则全是口头论断，维护者会问"有没有证据"。

**One question to settle first.**（唯一一个拍板问题）把真正需要维护者定的那 1 个决策
明确问出来。Happy to open a draft PR early once the formulation is settled. Thanks!
```

**RFC 式认领的打磨清单（发送前逐条自查）：**

- **关于现状的每个断言都要核对过**：评论里凡是描述现有代码"在做什么"的话——无论是公式、API 行为、配置项语义还是数据流——都要回去读代码确认，别凭印象。把现状描述错（例如方向、归属、默认值记反），后面整段论证都会垮。
- **承诺边界自洽，消除内部矛盾**：不要一边立一个标准、一边推荐一个违反该标准的方案。若多个候选之间存在权衡，把取舍摊开并明确倾向，而不是并列摆着让人困惑。
- **贡献史必须查证，绝不凭记忆**：在评论里提"我之前提过 #XXX"建立信任前，**先用 `gh` 查实**该编号确实是你的、是 PR 还是 issue、状态如何。把别人的 issue 当成自己的 PR 写进去，一旦被点开就严重掉信任分。记忆里的编号一律先核。
- **论断要有可证伪的锚点**：方案越偏离精确解、评论越长，越需要一个可检验的证据计划（数据、测试、对照），否则通篇都是口头论断像拍脑袋。验证承诺一旦写进评论，就是 draft PR 里维护者会盯的交付物，别开空头支票。
- **tone 不评判对方**：纠正对方的表述/口径时说"我这样定义以避免歧义"，不说"你那样是错的"。要长期和这个维护者打交道。
- **决策权交给维护者**：RFC 式认领是"对齐后再写码"，结尾必须收口到一个明确的待拍板问题 + 愿意尽早开 draft PR。

---

## 写作风格指南

### 该做的

- 用 "my inclination is" 而非 "this will"
- 用 "I'd like to" 而非 "I want to"
- 给出推荐方案 + 理由，而非纯抛选项让维护者选
- 提到你已有的贡献（PR、issue 讨论）建立信任——但**提之前必须用 `gh` 查证**编号确实是你的、是 PR 还是 issue（别凭记忆，详见场景 D 打磨清单）
- 代码名用反引号包裹（`ClassName`、`file_path.py`）
- 结尾加 "Happy to open a draft PR early for feedback"

### 不该做的

- 不要写超过 30 行（认领评论不是 RFC）——**例外**：原则 8 / 场景 D 判定的 RFC 式认领不受此限，但每段都要有信息密度
- 不要解释维护者自己写的东西为什么有价值（他知道）
- 不要承诺没有数据支撑的性能声明
- 不要一次问超过 1-2 个问题
- 不要用 "I think"、"maybe"、"perhaps" 修饰核心方案
- 不要在第一条评论里就展开所有细节（被问到再展开）——**例外**：RFC 式认领需要在第一条就摊开障碍与方案取舍，否则维护者无法拍板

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
