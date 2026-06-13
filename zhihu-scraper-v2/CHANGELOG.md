# 更新日志

## v2.2.0 (2026-03-18)

### 新增功能
- ✅ 支持获取知乎热搜词（`fetch_zhihu_trending_searches.py`）
- ✅ 抓取首页"大家都在搜"的实时热搜关键词
- ✅ 返回热搜词、热度值和搜索链接

### 技术特点
- ✅ 自动提取热度数值（如"570 万"）
- ✅ 支持 JSON 和 Markdown 两种输出格式
- ✅ 可自定义抓取数量（默认 20 个）

### 使用示例
```bash
# 获取热搜词
python3 fetch_zhihu_trending_searches.py --limit 20 > trending.md
```

## v2.1.0 (2026-03-18)

### 新增功能
- ✅ 支持爬取用户文章列表（`fetch_zhihu_user_posts.py`）
- ✅ 支持爬取单篇文章完整内容（`fetch_zhihu_article.py`）
- ✅ 支持关键词搜索并爬取高赞回答（`fetch_zhihu_search.py`）
- ✅ 用户文章列表支持 `--full-content` 参数，可同时获取完整内容

### 技术改进
- ✅ 优化反爬策略：通过点击"阅读全文"按钮展开内容，而非打开新页面
- ✅ 搜索功能使用页面原生排序，按热度筛选结果
- ✅ 模拟真实用户行为，降低被检测风险
- ✅ 减少页面跳转，提升爬取速度

### 使用示例
```bash
# 爬取用户文章列表（仅标题、链接等）
python3 fetch_zhihu_user_posts.py xule.null --limit 10 > posts.md

# 爬取用户文章列表（包含完整内容）
python3 fetch_zhihu_user_posts.py xule.null --limit 10 --full-content > posts_full.md

# 搜索关键词
python3 fetch_zhihu_search.py "Claude AI" --limit 10 > search.md
```

## v2.0.0 (2026-03-17)

### 核心改进
- ✅ 无需预启动 Chrome 调试端口
- ✅ 支持登录状态（保存 Cookie）
- ✅ 批量爬取问题回答（最多 20 个）
- ✅ 更好的反爬策略

### 新增功能
- `zhihu_login.py` - 登录工具
- `fetch_zhihu_question.py` - 批量爬取问题回答
- `fetch_zhihu_answer.py` - 爬取单个回答

### 对比 v1
- 不需要手动启动 `--remote-debugging-port=9222`
- 登录后可查看 20+ 个回答（v1 只能看 1 个）
- 使用更简单，更稳定
