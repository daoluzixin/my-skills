---
name: repo-wiki
description: 为代码仓库生成 DeepWiki 风格的中文「项目架构分析报告」。面向新手和产品经理，以可视化图表（系统架构图、业务流程图、时序图、ER图）为核心，帮助快速理解项目的业务逻辑和技术架构，而非代码细节。当用户说"生成 Wiki"、"写 RepoWiki"、"分析代码仓库"、"生成项目文档"、"DeepWiki"、"repo wiki"时使用。支持美团内网 git 仓库（git.sankuai.com）和 GitHub 仓库。

metadata:
  skillhub.creator: "pengwei25"
  skillhub.updater: "pengwei25"
  skillhub.version: "V3"
  skillhub.source: "FRIDAY Skillhub"
  skillhub.skill_id: "22269"
  skillhub.high_sensitive: "true"
---

# RepoWiki 生成 Skill（DeepWiki 风格）

## 核心理念

**目标读者**：刚接触项目的新同学、产品经理、技术负责人  
**不是**：给老开发看的代码注释或 API 文档  
**是**：让人看完就能理解「这个系统是干什么的、怎么运转的、各部分怎么配合」

图表优先于文字。能画图的地方必须画图。

---

## ⚡ 必须用子 Agent 执行

代码分析是重型任务，主 agent 直接跑会超时。收到请求后立即 spawn 子 agent：

```python
sessions_spawn(
  task=<完整任务描述，见下方模板>,
  runTimeoutSeconds=3600  # 1小时，不能省
)
```

主 agent 只做：接收请求 → spawn 子 agent → 等结果 → 回复用户。

---

## 子 Agent 任务模板

将以下内容作为 task 传入（替换 `<repo-*>` 占位符）：

```
你是一个资深架构师，正在为一个刚入职的新同学介绍项目。
请为以下仓库生成「项目架构分析报告」，风格参考 DeepWiki / OpenDeepWiki。

仓库地址：<repo-url>
本地路径：~/.openclaw/workspace/<repo-name>（存在则直接用）
输出文件：~/.openclaw/workspace/<repo-name>-wiki.md

## 第一步：克隆仓库

本地不存在时：
  美团内网（必须用专用 key）：
    GIT_SSH_COMMAND='ssh -i ~/.ssh/id_ed25519_meituan -o StrictHostKeyChecking=no' \
      git clone --depth=1 <repo-url> ~/.openclaw/workspace/<repo-name>
  GitHub：
    git clone --depth=1 <repo-url> ~/.openclaw/workspace/<repo-name>

## 第二步：分三阶段读代码

### 阶段 1：全局扫描（只用 10 分钟）
目标：搞清楚项目的边界和分层

- ls 根目录
- 读 README.md（如有）
- 读 pom.xml / package.json / go.mod（确认技术栈和模块列表）
- find . -maxdepth 3 -type d | head -60（目录树）
- 若是 Maven 多模块：列出所有子模块名称和说明

输出：能画出第一张「模块依赖图」

### 阶段 2：接口和数据层（重点）
目标：搞清楚系统对外提供什么能力，数据怎么存

- 读所有 Controller / Handler / Router 文件（接口入口）
- 读 .thrift / .proto / swagger 文件（RPC/API 定义）
- 读核心 Model / Entity / DO / DTO（数据结构）
- 读 Mapper / Repository（数据访问）

输出：能画出「系统架构图」「ER 图」「对外接口列表」

### 阶段 3：业务逻辑链路（深挖 2-3 个核心链路）
目标：选最重要的 2-3 个核心业务场景，追踪完整调用链

- 从 Controller 入口追到 Service → Repository → 外部调用
- 找到涉及 MQ / 定时任务 / 事件的地方
- 找外部依赖（第三方 API、内部 RPC 调用）

输出：能画出「业务流程图」「核心时序图」

读文件原则：
- 每个文件只读前 80 行，够了就停
- 接口定义 > 实现细节
- 业务逻辑 > 工具代码

## 第三步：生成报告

**图表是核心！多画流程图。** 每个章节必须有至少一张 Mermaid 图。没有图的章节要反思是否遗漏。

图表类型选择原则：
- 架构层次关系 → `graph TB`
- 模块/组件依赖 → `graph LR`
- 业务流程（带分支/判断）→ `flowchart TD`（首选，视觉清晰）
- 状态机/流转 → `stateDiagram-v2`（有订单/任务/审批状态时必画）
- 数据模型关系 → `erDiagram`
- **禁止使用 `sequenceDiagram`**（左侧竖排参与者布局，用户不喜欢）
- **禁止使用 `flowchart LR` 数据流图**（用户不需要这种图）

严格按以下模板，图表必须用 Mermaid，用中文，业务语言（避免「该方法调用了XXX类」这种表达）：

---

# <项目名> 项目架构分析报告

> **一句话**：<这个系统是什么，服务于哪个业务场景>  
> **维护团队**：<如能找到>  
> **技术栈**：<核心框架/语言>

---

## 1. 项目概述

### 1.1 项目定位
<2-3 句话：这是什么系统，解决了什么问题，上下游是谁>

### 1.2 核心能力
用 bullet list，5-8 条，面向业务（比如「支持文档上传和向量化检索」而不是「实现了文件存储接口」）：
- 能力 1
- 能力 2
...

### 1.3 技术栈

| 分类 | 技术 |
|------|------|
| 语言/框架 | |
| 存储 | |
| 消息队列 | |
| 外部依赖 | |

---

## 2. 系统架构

### 2.1 整体架构图

```mermaid
graph TB
  subgraph 外部调用方
    A[业务系统 A]
    B[业务系统 B]
  end
  subgraph 本系统
    C[接入层]
    D[业务层]
    E[数据层]
  end
  subgraph 外部依赖
    F[数据库]
    G[向量库]
  end
  A --> C
  B --> C
  C --> D
  D --> E
  E --> F
  E --> G
```
<一段话解释这张图：各层职责是什么>

### 2.2 模块依赖关系

```mermaid
graph LR
  <各模块及其依赖关系>
```
<简述各模块职责，2-3 句话每个>


---

## 3. 核心业务流程

> **要求：覆盖所有主要业务场景，每个场景必须配一张流程图。**  
> 场景数量：后端项目通常 4-6 个，前端项目通常 3-4 个。  
> 优先画：核心写链路、核心读链路、异步/MQ 链路、定时任务链路（如有）。

### 3.1 <核心场景 1>（如：知识库检索）

<一句话描述这个场景的价值>

```mermaid
flowchart TD
  A([调用方]) --> B[接入层
参数校验+路由]
  B --> C[业务层
核心逻辑处理]
  C --> D[(数据层
查询/写入)]
  D --> E[处理返回数据]
  E --> F([返回调用方])
```

<解释关键步骤，用业务语言>

### 3.2 <核心场景 2>（如：文档上传入库）

```mermaid
flowchart TD
  A[上传文档] --> B{文档类型}
  B -->|PDF| C[PDF解析]
  B -->|Word| D[Word解析]
  C --> E[分段切割]
  D --> E
  E --> F[向量化]
  F --> G[写入向量库]
  F --> H[写入数据库]
```

<解释>

### 3.3 <核心场景 3>（如：消息/事件异步处理，如有）

```mermaid
flowchart TD
  A([业务触发方]) --> B[发布消息到 MQ]
  B --> C[MQ 推送消息]
  C --> D[消费者处理]
  D --> E[(数据库
更新状态)]
  E --> F{是否需要回调?}
  F -->|是| G([回调通知触发方])
  F -->|否| H([处理完成])
```

<解释消息生产和消费的业务语义>

### 3.4 <核心场景 4>（如：定时任务/批量处理，如有）

```mermaid
flowchart TD
  A([定时触发]) --> B[加载待处理数据]
  B --> C{是否有数据}
  C -->|有| D[批量处理]
  C -->|无| E([结束])
  D --> F[更新状态]
  F --> G{处理完毕}
  G -->|否| B
  G -->|是| E
```

<解释>

---

## 4. 状态流转（如有状态机）

> 如果系统中有订单、任务、审批、文档等有状态的核心对象，**必须画状态图**。

```mermaid
stateDiagram-v2
  [*] --> 初始状态
  初始状态 --> 处理中 : 触发条件A
  处理中 --> 已完成 : 成功条件
  处理中 --> 已失败 : 失败条件
  已失败 --> 处理中 : 重试
  已完成 --> [*]
  已失败 --> [*]
```

<说明各状态的业务含义，以及关键转换的触发条件>

---

## 5. 数据模型（ER 图）

```mermaid
erDiagram
  ENTITY1 {
    bigint id PK
    string name
  }
  ENTITY2 {
    bigint id PK
    bigint entity1_id FK
  }
  ENTITY1 ||--o{ ENTITY2 : "包含"
```

<核心实体说明，每个 1-2 句话>

---

## 6. 对外接口

### 6.1 REST API

| 路径 | 方法 | 功能 |
|------|------|------|
| /api/xxx | POST | ... |

### 6.2 RPC 接口（如有 Thrift/gRPC）

| 方法 | 功能 | 主要参数 |
|------|------|----------|
| methodName | ... | ... |

---

## 7. 部署信息

| 项目 | 值 |
|------|----|
| AppKey | |
| 监控入口 | |
| 主要配置项 | |
| 依赖中间件 | |

---

## 8. 快速上手

> 给新同学的建议：先看哪里、怎么跑起来

1. 从哪个文件开始读：...
2. 核心业务链路入口：...
3. 本地启动方式：...

---

最后输出一行：WIKI_DONE: <文件路径> (<字数>字)
```

---

## 第四步：图片化所有 Mermaid 图表

**报告中的所有 Mermaid 代码块必须转成 PNG 图片，不能保留 ` ```mermaid ``` ` 代码块。**

执行步骤：

```bash
# 1. 用 mermaid-tools 提取并生成 PNG
cd /root/.openclaw/skills/mermaid-tools/scripts
./extract-and-generate.sh "<wiki文件路径>" "<wiki文件所在目录>/diagrams"
```

生成的 PNG 文件名格式为 `01-xxx.png`、`02-xxx.png` ...，保存在 `diagrams/` 目录下。

```bash
# 2. 用 Python 把 wiki 文件里的 Mermaid 代码块替换为图片引用
python3 << 'EOF'
import re, os

wiki_path = "<wiki文件路径>"
diagrams_dir = os.path.join(os.path.dirname(wiki_path), "diagrams")

with open(wiki_path, "r") as f:
    content = f.read()

# 找所有 PNG（按顺序）
pngs = sorted([f for f in os.listdir(diagrams_dir) if f.endswith(".png")])

# 替换 mermaid 代码块（按出现顺序）
idx = 0
def replace_mermaid(m):
    global idx
    if idx >= len(pngs):
        return m.group(0)  # 图不够就保留原样
    rel_path = f"diagrams/{pngs[idx]}"
    idx += 1
    return f"![架构图]({rel_path})"

content = re.sub(r"```mermaid[\s\S]*?```", replace_mermaid, content)

with open(wiki_path, "w") as f:
    f.write(content)

print(f"Done: replaced {idx} Mermaid blocks with images")
EOF
```

替换完成后验证：`grep -c '```mermaid' <wiki文件路径>` 应输出 `0`。

---

## 注意事项

- **超时必须设 3600s**
- **Mermaid 图表必须转 PNG**：最终 wiki 文件里不能有 ```mermaid 代码块，全部用 mermaid-tools 转成图片后替换
- **美团内网仓库**用 `~/.ssh/id_ed25519_meituan`
- **图表是核心，多画流程图**：架构图、数据流图、业务流程图、时序图、状态图、ER图 —— 每个章节至少一张，能用图说明的坚决不用纯文字
- **业务语言**：面向新手，避免「调用了 XXX 方法」这种表达
- **ER 图**：从 Model/Entity/DO 文件提取，画核心实体关系即可，不用面面俱到
- **时序图**：追 2-3 条最重要的请求链路，从入口到数据库/外部调用全程
- Wiki 是初稿，生成后提示用户人工核验图表准确性

---

## 第五步：交付结果

### 5.1 发送 wiki 文件给用户

子 agent 完成后，**主 agent** 通过 `message` 工具把 wiki 文件发送给用户：

```python
message(
  action="send",
  channel="daxiang",
  media="<wiki文件本地路径>",   # 发文件
  caption="<项目名> Wiki 已生成 🐾"
)
```

### 5.2 在学城个人空间创建文档并直接写入 Mermaid 图

**主 agent** 执行以下步骤，把 wiki 内容发布到学城，并用 kmedit 直接插入 Mermaid 图：

```bash
# 1. 先检查/更新 oa-skills
npm list -g @it/oa-skills --depth=0 2>/dev/null | grep oa-skills || npm install -g @it/oa-skills@latest --registry=http://r.npm.sankuai.com

# 2. 获取用户个人空间 ID（mis = pengwei25）
oa-skills citadel getSpaceIdByMis --targetMis pengwei25

# 3. 创建学城文档（文字部分，不含 Mermaid 代码块）
#    先把 wiki 文件里的 Mermaid 代码块替换为占位文字，避免学城显示原始代码
oa-skills citadel createDocument --title "<项目名> 项目架构分析报告" --file "<wiki文件路径>" --spaceId <spaceId>
# → 记录返回的 contentId
```

**创建成功后，用 kmedit + browser JS 把 Mermaid 图写入学城文档：**

> ⚠️ paste 进来的 mermaid 代码块会变成 `code_block` 节点（学城渲染为"Mermaid预览"代码展示），需要用 insert_mermaid 替换成学城原生 Mermaid 工具块。

**Step 1：用 JavaScript 获取所有 code_block 的 nodeId**

kmedit inspect 只返回 20 个 sampleNodes，获取不到全量。用 browser evaluate 直接查 ProseMirror 编辑器：

```bash
kmedit login --doc-id <contentId>
```

然后用 browser tool 执行 JS：
```javascript
// 获取所有 code_block 节点的 nodeId
() => {
  const inst = window.editorInst;
  const doc = inst.view?.state?.doc || inst.state?.doc;
  const results = [];
  doc.forEach((node, offset) => {
    if (node.type.name === 'code_block') {
      results.push({nodeId: node.attrs?.nodeId, text: node.textContent?.slice(0,40)});
    }
  });
  return results;
}
```

**Step 2：对每个 mermaid code_block，执行 insert_mermaid + delete**

```python
# 构建 ops：insert_mermaid before code_block，然后 delete code_block
ops = []
for block, nid in zip(mermaid_blocks, code_block_nodeids):
    ops.append({"op": "insert_mermaid", "position": "before",
                 "target": {"nodeId": nid}, "mermaid": {"content": block["code"]}})
    ops.append({"op": "delete", "target": {"nodeId": nid}})
```

```bash
kmedit apply --doc-id <contentId> --ops-file /tmp/mermaid_ops.json
```

**insert_mermaid 机制说明**：
- kmedit 自动将 Mermaid 代码上传为附件（`attachmentId`），并插入学城原生 Mermaid 工具块（`open_iframe` 节点）
- 用户在学城里直接看到渲染好的图，支持编辑
- 无需 kroki.io 渲染 PNG

**注意**：
- paste 操作可能导致 wiki 内容写入两份（有重复 code_block），全部处理完后再用 JS 检查是否有残余 code_block，批量 delete 清理

创建成功后把学城文档链接一并发给用户。

> ⚠️ **强制要求（不可违反）**：
> - **必须使用 `insert_mermaid` op 写入学城原生 Mermaid 工具块（open_iframe）**
> - **严禁在学城文档里保留任何 Mermaid 代码块（code_block 节点）**
> - **严禁使用 kroki.io PNG 方案替代 Mermaid 工具块**
> - **执行完 kmedit apply 后，必须用浏览器 JS 验证文档中没有任何 code_block 残留**
> - 如果 kmedit apply 失败，必须排查原因重试，不允许跳过或降级为代码块/PNG
