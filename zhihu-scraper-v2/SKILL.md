---
name: zhihu-scraper-v2
description: 知乎内容爬取工具升级版。支持登录状态、批量爬取问题回答（最多20个）、单个回答爬取、用户文章列表爬取、关键词搜索、热搜词抓取。无需预启动Chrome调试端口，直接启动浏览器即可。当用户提供知乎问题链接、想批量提取知乎回答、爬取用户文章列表、搜索知乎内容、获取知乎热搜词、或需要爬取登录后才能看的内容时使用。触发词：爬知乎、批量爬知乎、知乎问题、知乎用户、知乎搜索、知乎热搜、zhihu.com。
tags: 技术开发

metadata:
  skillhub.creator: "zhanghao150"
  skillhub.updater: "zhanghao150"
  skillhub.version: "V1"
  skillhub.source: "FRIDAY Skillhub"
  skillhub.skill_id: "7722"
---

# 知乎爬虫工具 v2

改进版知乎内容爬取工具，支持登录状态、批量爬取问题回答。

## 核心改进

相比 v1 版本：

1. ✅ **无需预启动 Chrome 调试端口** - 不需要手动启动 `--remote-debugging-port=9222`
2. ✅ **支持登录状态** - 保存 Cookie 后可以查看所有回答（未登录只能看 1-2 个）
3. ✅ **批量爬取问题** - 一次性爬取问题下的多个回答（最多 20 个）
4. ✅ **爬取用户文章** - 批量爬取用户的文章列表（最多 20 篇）
5. ✅ **关键词搜索** - 按热度排序搜索知乎内容
6. ✅ **热搜词抓取** - 获取知乎首页"大家都在搜"的实时热搜
7. ✅ **更好的反爬策略** - 隐藏自动化特征，模拟真实用户行为

## 快速开始

### 第一步：安装依赖（首次使用）

```bash
pip3 install --break-system-packages playwright
playwright install chromium
```

### 第二步：登录知乎（首次使用）

```bash
python3 {skillDir}/scripts/zhihu_login.py
```

- 会自动打开浏览器到知乎登录页面
- 使用手机 App 扫码或账号密码登录
- 登录成功后自动保存 Cookie 到 `~/.zhihu_cookies.json`
- Cookie 会持续有效，无需每次登录

### 第三步：爬取内容

#### 方式1：批量爬取问题的多个回答

```bash
# 从知乎问题 URL 提取 question_id
# https://www.zhihu.com/question/2016993095078684011

python3 {skillDir}/scripts/fetch_zhihu_question.py 2016993095078684011 \
  --limit 20 \
  2>/dev/null > output.md
```

**参数说明：**
- `question_id` - 知乎问题 ID（必需）
- `--limit N` - 爬取回答数量（默认 20）
- `--format json|markdown` - 输出格式（默认 markdown）

#### 方式2：爬取单个回答（不需要登录）

```bash
# 从知乎回答 URL 提取 question_id 和 answer_id
# https://www.zhihu.com/question/2013721223121635074/answer/2017173184848352884

python3 {skillDir}/scripts/fetch_zhihu_answer.py \
  2013721223121635074 2017173184848352884 \
  2>/dev/null > answer.md
```

#### 方式3：爬取用户的文章列表

```bash
# 从用户主页 URL 提取 user_id
# https://www.zhihu.com/people/xule.null/posts

python3 {skillDir}/scripts/fetch_zhihu_user_posts.py xule.null \
  --limit 10 \
  2>/dev/null > user_posts.md
```

**参数说明：**
- `user_id` - 知乎用户 ID（从用户主页 URL 获取）
- `--limit N` - 爬取文章数量（默认 10，最多 20）
- `--full-content` - 爬取文章完整内容（通过点击"阅读全文"展开）
- `--format json|markdown` - 输出格式（默认 markdown）

**注意**：使用 `--full-content` 会在列表页面模拟点击"阅读全文"按钮展开内容，更符合真实用户行为，降低被检测风险。

#### 方式4：关键词搜索

```bash
# 搜索关键词，按热度排序
python3 {skillDir}/scripts/fetch_zhihu_search.py "Claude AI" \
  --limit 10 \
  2>/dev/null > search.md
```

**参数说明：**
- `keyword` - 搜索关键词（必需）
- `--limit N` - 返回结果数量（默认 10）
- `--format json|markdown` - 输出格式（默认 markdown）

**特点**：
- 使用页面原生的"按热度排序"功能
- 在列表页点击"展开"按钮获取内容（不打开新页面）
- 降低反爬检测风险

#### 方式5：获取热搜词

```bash
# 抓取知乎首页"大家都在搜"
python3 {skillDir}/scripts/fetch_zhihu_trending_searches.py \
  --limit 20 \
  2>/dev/null > trending.md
```

**参数说明：**
- `--limit N` - 返回热搜词数量（默认 20）
- `--format json|markdown` - 输出格式（默认 markdown）

**输出示例：**
```
1. **伊朗局势** (436 万)
   - 搜索链接: https://www.zhihu.com/search?q=伊朗局势...
2. **中南大学湘雅医院一研究生坠江身亡** (388 万)
```

**应用场景：**
- 了解当前热点话题
- 结合关键词搜索，自动爬取热门话题的高赞回答
- 内容运营、舆情监控

## 输出格式

### Markdown 格式（默认）

```markdown
# 问题标题

**问题链接**: https://www.zhihu.com/question/xxx
**回答数量**: 20

---

## 回答 1: 作者名

**点赞数**: 1293
**回答 ID**: xxx

回答内容...

---
```

### JSON 格式

```bash
python3 {skillDir}/scripts/fetch_zhihu_question.py 2016993095078684011 \
  --format json > output.json
```

## 技术原理

### 为什么不需要连接浏览器调试端口？

**v1 版本**：需要预先启动 Chrome
```bash
/Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome \
  --remote-debugging-port=9222 \
  --user-data-dir=/tmp/chrome-profile
```

**v2 版本**：直接用 Playwright 启动浏览器
- 使用 `headless=False`（非无头模式）绕过反爬检测
- 添加 `--disable-blink-features=AutomationControlled`
- 注入脚本隐藏 `navigator.webdriver`

**测试结果**：两种方式效果相同，但直接启动更简单、更可靠。

### 登录的必要性

| 状态 | 能看到的回答数 | 说明 |
|------|--------------|------|
| 未登录 | 1-2 个 | 知乎限制未登录用户 |
| **已登录** | **20+ 个** | 可以看到完整列表 |

登录后的 Cookie 保存在 `~/.zhihu_cookies.json`，后续自动加载。

## 故障排查

### 1. 爬取回答数量少（只有 1-2 个）

**原因**：未登录或 Cookie 过期

**解决**：
```bash
python3 {skillDir}/scripts/zhihu_login.py
```

### 2. 浏览器被检测

**现象**：页面提示"检测到异常访问"

**解决**：
- 脚本已经隐藏了自动化特征
- 如果仍被检测，手动在打开的浏览器中完成验证
- 或增加等待时间（修改脚本中的 `await asyncio.sleep(3)` 为更长时间）

### 3. 内容为空

**原因**：知乎可能更新了页面结构

**解决**：检查并更新选择器
- 在 `fetch_zhihu_question.py` 中查找 `selectors` 变量
- 使用浏览器开发者工具检查最新的 CSS 选择器

### 4. 模块找不到

**错误**：`ModuleNotFoundError: No module named 'playwright'`

**解决**：
```bash
pip3 install --break-system-packages playwright
playwright install chromium
```

## 使用流程

```
用户提供知乎问题 URL
    ↓
解析 URL 中的 question_id
    ↓
检查是否已登录（~/.zhihu_cookies.json 是否存在）
    ↓ 否
运行 zhihu_login.py 登录
    ↓ 是
python3 {skillDir}/scripts/fetch_zhihu_question.py {question_id} --limit 20 > output.md
    ↓
（可选）导入 RAG 系统或进一步分析
```

## 文件说明

- `scripts/zhihu_login.py` - 登录工具，保存 Cookie
- `scripts/fetch_zhihu_question.py` - 爬取问题的多个回答
- `scripts/fetch_zhihu_answer.py` - 爬取单个回答
- `scripts/fetch_zhihu_user_posts.py` - 爬取用户的文章列表
- `scripts/fetch_zhihu_article.py` - 爬取单篇文章
- `scripts/fetch_zhihu_search.py` - 关键词搜索（按热度排序）
- `scripts/fetch_zhihu_trending_searches.py` - 获取热搜词
- `README.md` - 详细文档
- `SKILL.md` - 本文档

## Cookie 安全

Cookie 文件位置：`~/.zhihu_cookies.json`

⚠️ **注意**：Cookie 包含你的登录状态，请勿分享给他人。

## 对比 v1 版本

| 特性 | v1 | v2 |
|------|----|----|
| 预启动 Chrome | ✅ 需要 | ❌ 不需要 |
| 登录支持 | ❌ 无 | ✅ 有 |
| 批量爬取问题回答 | ❌ 单个 | ✅ 最多 20 个 |
| 爬取用户文章 | ❌ 不支持 | ✅ 最多 20 篇 |
| 关键词搜索 | ❌ 不支持 | ✅ 按热度排序 |
| 热搜词抓取 | ❌ 不支持 | ✅ 实时热搜 |
| 回答数量（未登录） | 1 个 | 1-2 个 |
| 回答数量（已登录） | - | 20+ 个 |
| 使用复杂度 | 高 | 低 |

## 版本历史

- **v2.2.0** (2026-03-18): 新增关键词搜索和热搜词抓取功能
- **v2.1.0** (2026-03-18): 新增用户文章列表爬取功能
- **v2.0.0** (2026-03-17): 初始版本，支持登录、批量爬取问题回答
