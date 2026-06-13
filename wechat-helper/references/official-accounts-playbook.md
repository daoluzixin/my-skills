# WeChat 公众号 Playbook

## 目标

从微信客户端里的 `公众号` 场景出发，搜索公众号，打开最近文章，然后把文章内容保存到本地。英文微信里对应的是 `Official Accounts`。

## 推荐步骤

### 快速路径

1. 确保微信桌面客户端已登录
2. 运行：
- `python3 scripts/fetch_latest_official_articles.py --accounts '量子位,机器之心,新智元' --count 3 --output-dir ../output/wechat-official-articles/<date>`
3. 脚本会自动：
- 优先使用微信主窗口左上角 `搜索`
- 搜公众号
- 切到公众号主页
- 在最近文章列表里依次打开文章
- 保存成 Markdown

### 分步路径

1. 打开微信主窗口
2. 使用左上角 `搜索` 搜索公众号名
3. 打开公众号主页
4. 打开最近 3 篇文章
5. 每篇文章打开浏览器后：
- 速度优先：直接从前台浏览器复制正文
- 页面重抓优先：读取 URL 后交给 `agent-browser`
- 保存为 Markdown

## 推荐公众号搜索顺序

- `量子位`
- `机器之心`
- `新智元`

## 浏览器接力

公众号文章通常会跳到默认浏览器。推荐：

1. 最快路径：
- `python3 scripts/save_wechat_article.py --from-frontmost-browser --capture-mode browser-copy --account 量子位 --index 1 --output-dir ../output/wechat-official-articles/<date>`
2. 需要显式 URL 时：
- `bash scripts/browser_url.sh`
- `python3 scripts/save_wechat_article.py --url ... --capture-mode agent-browser`

## 输出建议

建议保存到：

- `../output/wechat-official-articles/<date>/`

每篇文章一个 Markdown 文件，包含：

- 标题
- 公众号名
- URL
- 抓取时间
- 正文纯文本
