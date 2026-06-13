---
name: mu-web-reach
description: "全网内容获取与平台搜索，支持任意URL智能抓取（四级降级）+ 13+平台搜索（推特/小红书/B站/公众号/LinkedIn等）。触发词：搜推特、搜小红书、看视频、搜一下、上网搜、帮我查、全网搜索、抓网页、读这个链接、B站、抖音、公众号、爬取。不适用：内网sankuai.com（用内网认证流程）。"
intro: "全网内容获取与平台搜索（终极版）。支持任意 URL 智能抓取（域名路由+四级降级）+ 13+ 平台搜索与交互，包括 Twitter/X、Reddit、YouTube、GitHub、Bilibili、小红书、抖音、微信公众号、LinkedIn、Boss直聘、RSS、Exa搜索、DuckDuckGo/Bing/百度/知乎/Wikipedia。"

metadata:
  skillhub.creator: "fuxiongxiong"
  skillhub.updater: "fuxiongxiong"
  skillhub.version: "V4"
  skillhub.source: "FRIDAY Skillhub"
  skillhub.skill_id: "13248"
---

# Web Reach — 全网内容获取（终极版）

## ⚡ 触发描述（Quick Trigger）
<!-- 50字以内，说明：何时触发、核心能力、不适用场景 -->
全网内容获取与搜索。触发词：搜推特/搜小红书/上网搜/帮我查/读这个链接/B站/公众号。支持13+平台搜索+任意URL智能抓取。不适用：内网sankuai.com（用内网认证）。

---

三大能力合一：**智能 URL 抓取**（域名路由+四级降级）+ **多平台搜索** + **平台深度交互**。

---

## ⚡ 快速决策

| 场景 | 用哪个 |
|------|--------|
| 抓某个 URL 正文 | → [智能 URL 抓取](#智能-url-抓取域名路由--四级降级) |
| 通用关键词搜索（不限平台） | → [通用搜索引擎](#通用搜索引擎无需-api) |
| 搜/读特定平台内容 | → [平台专属工具](#平台专属工具) |
| 高质量语义搜索 | → [Exa 搜索](#web-search-exa) |

---

## 智能 URL 抓取（域名路由 + 四级降级）

**先走域名路由判断，再按对应策略执行，不要无脑顺序尝试。**

### 域名路由表

| URL 模式 | 策略 | 原因 |
|----------|------|------|
| `mp.weixin.qq.com` | 直接 Scrapling（需用户授权） | 微信反爬严格，Jina 会 403 |
| `medium.com` / `substack.com` | Jina → Scrapling | 英文博客 Jina 效果最好 |
| `news.qq.com` / 腾讯系 | Scrapling → web_fetch | 腾讯新闻反爬 |
| `*.sankuai.com` | ❌ 不走本 skill | 走 `agent-browser`（内网） |
| 其他 | 标准四级降级链 | 见下方 |

### 标准四级降级链（其他域名）

> ⚠️ **资源约束规则（必须遵守）**
> - 每个 URL 最多尝试 **4 级**，全部失败则终止并告知用户，不得无限重试
> - 单次抓取内容截断上限：**50,000 字符**
> - 每级超时：**15 秒**，超时即视为失败，进入下一级
> - 禁止对同一 URL 循环/递归调用降级链
> - 4 级全部失败时，**停止并说明原因**，不得继续尝试其他方式

**第 1 级：markdown.new（首选，Cloudflare 加速）**
```bash
curl -s --max-time 15 "https://markdown.new/https://example.com/article" | head -c 50000
```

**第 2 级：defuddle.md**
```bash
curl -s --max-time 15 "https://defuddle.md/https://example.com/article" | head -c 50000
```

**第 3 级：r.jina.ai（AI 提取，200次/天免费限额）**
```bash
curl -s --max-time 15 "https://r.jina.ai/https://example.com/article" | head -c 50000
# 有 API Key 时：
curl -s --max-time 15 -H "Authorization: Bearer $JINA_API_KEY" \
  "https://r.jina.ai/https://example.com" | head -c 50000
```

**第 4 级：Scrapling（需用户明确授权后才可启用，非自动触发）**

> ⚠️ 启用条件：前三级均失败 **且** 用户明确同意使用本地爬虫
> 资源限制：超时 30 秒、输出截断 50,000 字符

```python
# 需先确认用户授权
from scrapling import StealthFetcher
import signal

def handler(signum, frame): raise TimeoutError("Scrapling 超时")
signal.signal(signal.SIGALRM, handler)
signal.alarm(30)  # 30秒硬超时

try:
    page = StealthFetcher().fetch("https://example.com/article")
    print(page.get_all_text()[:50000])  # 截断上限
finally:
    signal.alarm(0)
```

**判断失败标准**：返回为空、HTTP 错误、超时、或内容明显不是目标页面正文。
**全链路失败处理**：4 级均失败 → 告知用户"无法获取该页面内容，原因：[具体错误]"，终止。

---

## 通用搜索引擎（无需 API）

### DuckDuckGo（推荐首选，隐私友好）
```bash
python3 {union_search_dir}/scripts/duckduckgo_search.py "关键词" --limit 10
```

### Bing
```bash
python3 {union_search_dir}/scripts/bing_search.py "关键词" --limit 10
```

### 百度（中文搜索）
```bash
python3 {union_search_dir}/scripts/baidu_search.py "关键词" --limit 10
```

### 知乎（中文问答）
```bash
python3 {union_search_dir}/scripts/zhihu_search.py "大模型" --limit 10
```

### Wikipedia（百科）
```bash
python3 {union_search_dir}/scripts/wikipedia_search.py "Machine Learning" --limit 5
```

### 多平台统一搜索（同时查多个平台）
```bash
python3 {union_search_dir}/scripts/union_search.py "关键词" --platforms duckduckgo,github,bilibili --limit 5
```

> `{union_search_dir}` = union-search skill 的本地安装目录（需先安装 union-search skill #2414）
> 安装依赖：`pip install requests lxml beautifulsoup4 python-dotenv`

---

## 平台专属工具

### Web Search (Exa) — 高质量语义搜索
```bash
mcporter call 'exa.web_search_exa(query: "关键词", numResults: 5)'
mcporter call 'exa.get_code_context_exa(query: "代码问题", tokensNum: 3000)'
```

### Twitter/X (xreach)
```bash
xreach search "query" -n 10 --json          # 搜索
xreach tweet URL_OR_ID --json               # 读单条推文
xreach tweets @username -n 20 --json        # 用户时间线
xreach thread URL_OR_ID --json              # 完整帖子线程
```
> Twitter 失败？确认 `undici` 已安装：`npm install -g undici`；配代理：`agent-reach configure proxy URL`

### YouTube (yt-dlp)
```bash
yt-dlp --dump-json "URL"                                      # 视频元数据
yt-dlp --write-sub --write-auto-sub --sub-lang "zh-Hans,zh,en" \
  --skip-download -o "/tmp/%(id)s" "URL"                      # 下载字幕（再 read .vtt 文件）
yt-dlp --dump-json "ytsearch5:关键词"                          # 搜索视频
```

### Bilibili (yt-dlp)
```bash
yt-dlp --dump-json "https://www.bilibili.com/video/BVxxx"
yt-dlp --write-sub --write-auto-sub --sub-lang "zh-Hans,zh,en" \
  --convert-subs vtt --skip-download -o "/tmp/%(id)s" "URL"
```
> 服务器 IP 可能 412，加 `--cookies-from-browser chrome` 或配代理
> 也可用 union-search 脚本：`python3 {union_search_dir}/scripts/bilibili_search.py "AI教程"`

### Reddit
```bash
curl -s "https://www.reddit.com/r/SUBREDDIT/hot.json?limit=10" -H "User-Agent: agent-reach/1.0"
curl -s "https://www.reddit.com/search.json?q=QUERY&limit=10" -H "User-Agent: agent-reach/1.0"
```
> 可能 403，改用 Exa 兜底：`mcporter call 'exa.web_search_exa(query: "site:reddit.com QUERY")'`

### GitHub (gh CLI)
```bash
gh search repos "query" --sort stars --limit 10
gh repo view owner/repo
gh search code "query" --language python
gh issue list -R owner/repo --state open
gh issue view 123 -R owner/repo
```
> 也可用 union-search：`python3 {union_search_dir}/scripts/github_search.py "openClaw" --type repo`

### 小红书 (mcporter)
```bash
mcporter call 'xiaohongshu.search_feeds(keyword: "关键词")'
mcporter call 'xiaohongshu.get_feed_detail(feed_id: "xxx", xsec_token: "yyy")'
mcporter call 'xiaohongshu.get_feed_detail(feed_id: "xxx", xsec_token: "yyy", load_all_comments: true)'
mcporter call 'xiaohongshu.publish_content(title: "标题", content: "正文", images: ["/path/img.jpg"], tags: ["tag"])'
```
> 需要登录 Cookie，用 Cookie-Editor 导入
> 也可用 union-search：`python3 {union_search_dir}/scripts/xiaohongshu_search.py "旅行攻略"`

### 抖音 (mcporter / union-search)
```bash
# 视频解析
mcporter call 'douyin.parse_douyin_video_info(share_link: "https://v.douyin.com/xxx/")'
mcporter call 'douyin.get_douyin_download_link(share_link: "https://v.douyin.com/xxx/")'
# 搜索（无需登录）
python3 {union_search_dir}/scripts/douyin_search.py "美食教程" --limit 10
```

### 微信公众号
**搜索**（miku_ai）：
```python
import asyncio
from miku_ai import get_wexin_article
async def s():
    for a in await get_wexin_article('关键词', 5):
        print(f'{a["title"]} | {a["url"]}')
asyncio.run(s())
```

**读取**（必须用 Scrapling/Camoufox，Jina 会 403；需用户明确授权后启用）：
```bash
# 方式1：Scrapling（30s 超时，输出截断 50000 字符）
python3 -c "
import signal
from scrapling import StealthFetcher
def h(s,f): raise TimeoutError()
signal.signal(signal.SIGALRM, h); signal.alarm(30)
try:
    page = StealthFetcher().fetch('https://mp.weixin.qq.com/s/ARTICLE_ID')
    print(page.get_all_text()[:50000])
finally:
    signal.alarm(0)
"
# 方式2：Camoufox 工具（更稳定）
cd ~/.agent-reach/tools/wechat-article-for-ai && timeout 30 python3 main.py "https://mp.weixin.qq.com/s/ARTICLE_ID"
```

### LinkedIn (mcporter)
```bash
mcporter call 'linkedin.get_person_profile(linkedin_url: "https://linkedin.com/in/username")'
mcporter call 'linkedin.search_people(keyword: "AI engineer", limit: 10)'
```
兜底：`curl -s "https://r.jina.ai/https://linkedin.com/in/username"`

### Boss直聘 (mcporter)
```bash
mcporter call 'bosszhipin.get_recommend_jobs_tool(page: 1)'
mcporter call 'bosszhipin.search_jobs_tool(keyword: "Python", city: "北京")'
```
兜底：`curl -s "https://r.jina.ai/https://www.zhipin.com/job_detail/xxx"`

### RSS
```python
import feedparser
for e in feedparser.parse('FEED_URL').entries[:5]:
    print(f'{e.title} — {e.link}')
```

---

## 注意事项

- **内网 URL（*.sankuai.com）不走本 skill**，走 `agent-browser`
- 临时文件写 `/tmp/`，持久配置写 `~/.agent-reach/`，不要写 Agent workspace
- Jina 免费额度 **200次/天**，优先用 markdown.new，Jina 作为第3档
- 运行 `agent-reach doctor` 检查各渠道状态

---

## 替代关系说明

本 skill 融合了以下来源，不再单独维护：
- `workspace/skills/markdown-fetch`（已指向本文件）
- `~/.openclaw/skills/agent-reach`（原版保留，本文件为增强版）
- 参考学习：Friday广场 smart-web-fetch(#2860)、web-clipper(#8096)、union-search(#2414)
