# 知乎爬虫工具 v2

改进版知乎内容爬取工具，支持登录状态、批量爬取问题回答。

## 主要改进

相比原版 zhihu-scraper skill：

1. ✅ **不需要连接浏览器调试端口（9222）** - 直接启动浏览器即可
2. ✅ **支持登录状态** - 保存 Cookie 后可以查看所有回答
3. ✅ **批量爬取问题** - 一次性爬取问题下的多个回答（最多 20 个）
4. ✅ **更好的反爬策略** - 隐藏自动化特征，模拟真实用户行为

## 安装依赖

```bash
pip3 install --break-system-packages playwright
playwright install chromium
```

## 使用方法

### 1. 首次使用：登录知乎

```bash
python3 zhihu_login.py
```

- 会打开浏览器到知乎登录页面
- 使用手机 App 扫码或账号密码登录
- 登录成功后自动保存 Cookie 到 `~/.zhihu_cookies.json`
- Cookie 会持续有效，无需每次登录

### 2. 爬取问题的多个回答

```bash
# 从问题 URL 提取 question_id
# https://www.zhihu.com/question/2016993095078684011
python3 fetch_zhihu_question.py 2016993095078684011 --limit 20 > output.md
```

参数说明：
- `question_id` - 知乎问题 ID（必需）
- `--limit N` - 爬取回答数量（默认 20）
- `--format json|markdown` - 输出格式（默认 markdown）

### 3. 爬取单个回答（不需要登录）

```bash
# 从回答 URL 提取 question_id 和 answer_id
# https://www.zhihu.com/question/2013721223121635074/answer/2017173184848352884
python3 fetch_zhihu_answer.py 2013721223121635074 2017173184848352884 > answer.md
```

### 4. 爬取用户的文章列表

```bash
# 从用户主页 URL 提取 user_id
# https://www.zhihu.com/people/xule.null/posts
python3 fetch_zhihu_user_posts.py xule.null --limit 10 > user_posts.md
```

参数说明：
- `user_id` - 知乎用户 ID（必需）
- `--limit N` - 爬取文章数量（默认 10）
- `--full-content` - 爬取文章完整内容（通过点击"阅读全文"展开）
- `--format json|markdown` - 输出格式（默认 markdown）

**完整内容模式**：
```bash
# 爬取用户的 5 篇文章，包含完整内容
python3 fetch_zhihu_user_posts.py xule.null --limit 5 --full-content > posts_full.md
```

**技术细节**：使用 `--full-content` 时，脚本会模拟真实用户行为，在列表页面点击"阅读全文"按钮展开内容，而不是打开新页面。这样更安全、更快速，降低被反爬检测的风险。

### 5. 获取知乎热搜词（大家都在搜）

```bash
# 抓取知乎首页的热搜词
python3 fetch_zhihu_trending_searches.py --limit 20 > trending.md
```

参数说明：
- `--limit N` - 抓取数量（默认 20）
- `--format json|markdown` - 输出格式（默认 markdown）

**输出示例**：
```markdown
1. **伊朗局势** (570 万)
   - 搜索链接: https://www.zhihu.com/search?q=伊朗局势...
2. **中南大学湘雅医院一研究生坠江身亡** (388 万)
   - 搜索链接: https://www.zhihu.com/search?q=...
```

### 6. 搜索关键词并爬取高赞回答

```bash
# 搜索关键词，获取按热度排序的前 10 个回答
python3 fetch_zhihu_search.py "Claude AI" --limit 10 > search_results.md
```

参数说明：
- `keyword` - 搜索关键词（必需）
- `--limit N` - 爬取回答数量（默认 10）
- `--type answer|article` - 搜索类型（默认 answer）
- `--format json|markdown` - 输出格式（默认 markdown）

**技术细节**：使用页面原生的热度排序功能，并在列表页点击"展开"按钮获取完整内容，避免频繁打开新页面。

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

```json
{
  "question_id": "xxx",
  "question_title": "问题标题",
  "question_url": "https://...",
  "answer_count": 20,
  "answers": [
    {
      "answer_id": "xxx",
      "author": "作者名",
      "votes": "1293",
      "content": "预览内容...",
      "full_content": "完整内容"
    }
  ]
}
```

## 技术细节

### 为什么不需要连接 9222 端口？

原版 skill 要求先启动 Chrome 调试端口：
```bash
/Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome \
  --remote-debugging-port=9222 \
  --user-data-dir=/tmp/chrome-profile
```

**改进方案**：直接用 Playwright 启动浏览器
- 使用 `headless=False`（非无头模式）
- 添加 `--disable-blink-features=AutomationControlled`
- 注入脚本隐藏 `navigator.webdriver`

测试结果：两种方式效果相同，但直接启动更简单。

### 登录的必要性

对比测试：

| 状态 | 能看到的回答数 | 说明 |
|------|--------------|------|
| 未登录 | 1-2 个 | 知乎限制未登录用户 |
| **已登录** | **20+ 个** | 可以看到完整列表 |

登录后的 Cookie 保存在 `~/.zhihu_cookies.json`，会自动加载使用。

## 故障排查

### 1. 爬取回答数量少

**原因**：未登录或 Cookie 过期

**解决**：重新运行 `python3 zhihu_login.py`

### 2. 浏览器被检测

**现象**：页面提示"检测到异常访问"

**解决**：
- 脚本已经隐藏了自动化特征
- 如果仍被检测，可以增加等待时间
- 或手动在打开的浏览器中完成验证

### 3. 内容为空

**原因**：知乎可能更新了页面结构

**解决**：检查并更新选择器（在 `fetch_zhihu_question.py` 中）

## 文件说明

- `zhihu_login.py` - 登录工具，保存 Cookie
- `fetch_zhihu_question.py` - 爬取问题的多个回答
- `fetch_zhihu_answer.py` - 爬取单个回答（原版改进）
- `fetch_zhihu_user_posts.py` - 爬取用户的文章列表
- `fetch_zhihu_article.py` - 爬取单篇文章完整内容
- `fetch_zhihu_search.py` - 搜索关键词并爬取高赞回答
- `fetch_zhihu_trending_searches.py` - 获取知乎热搜词
- `README.md` - 本文档

## Cookie 文件位置

`~/.zhihu_cookies.json`

包含登录状态，请勿分享给他人。

## License

MIT
