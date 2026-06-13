---
name: wechat-helper
description: 通过本机微信桌面客户端完成任何与微信相关的 GUI 操作，尤其适用于公众号信息获取：进入 `公众号`、搜索公众号、打开最新文章、把文章 URL 接力给浏览器自动化并保存内容。兼容中文界面的 `公众号` 和英文界面的 `Official Accounts`；适用于没有开放 API、必须直接操控本机已登录 WeChat 的场景；底层复用 computer-use 的截图/OCR/点击能力。

metadata:
  skillhub.creator: "zhuxiangyu04"
  skillhub.updater: "zhuxiangyu04"
  skillhub.version: "V1"
  skillhub.source: "FRIDAY Skillhub"
  skillhub.skill_id: "9358"
---

# WeChat Helper

本技能是 `computer-use` 的微信专用层。

- 用微信桌面客户端做界面导航、搜索、点击、滚动、输入。
- 用浏览器接力文章页面，再用 `agent-browser` 或前台浏览器直采把正文保存下来。

## 适用范围

- 打开微信、切换会话、搜索联系人或功能入口
- 进入 `公众号`（英文界面是 `Official Accounts`）
- 搜索公众号并打开公众号主页
- 打开最近文章并获取浏览器 URL
- 用浏览器工具抓取文章内容并落盘

## 默认工作流

### 一条命令批量抓取

这是现在的主工作流。

1. 微信保持已登录
2. 运行：
- `python3 scripts/fetch_latest_official_articles.py --accounts '量子位,机器之心,新智元' --count 3 --output-dir ../output/wechat-official-articles/$(date +%F)`

默认会：

- 复用同一个浏览器采集会话
- 优先走主窗口左上角 `搜索`
- 直接搜索公众号
- 打开公众号主页
- 抓最近文章
- 保存成 Markdown

### 分步调试工作流

1. 让微信到前台
- `bash scripts/computer-ui.sh activate --app WeChat`

2. 首次使用前先预编译底层二进制
- `bash scripts/build_macos_binaries.sh`

3. 优先使用主窗口搜索进入目标公众号
- `bash scripts/computer-ui.sh activate --app WeChat`
- 在微信左上角 `搜索` 中输入目标公众号名
- 当前脚本会优先尝试主窗口搜索直达，不再默认依赖 `公众号` 弹窗右上角搜索图标

4. 打开文章后，读取当前浏览器 URL
- `bash scripts/browser_url.sh`

5. 交给采集脚本抓正文并保存
- 显式 URL：
  - `python3 scripts/save_wechat_article.py --url 'https://mp.weixin.qq.com/...' --account 新智元 --index 1 --output-dir ../output/wechat-official-articles`
- 直接从前台浏览器页抓：
  - `python3 scripts/save_wechat_article.py --from-frontmost-browser --capture-mode browser-copy --account 新智元 --index 1 --output-dir ../output/wechat-official-articles`

## 公众号场景

这是本技能当前最重要的场景。

目标：从微信客户端里的 `公众号` 场景出发，搜索公众号，打开最近文章，并把文章保存到本地。

推荐顺序：

1. 打开微信主窗口
2. 用左上角 `搜索` 直接搜索公众号名
3. 打开公众号主页
4. 依次打开最近 3 篇文章
5. 每篇文章打开浏览器后：
- 最快路径：直接 `--from-frontmost-browser`
- 需要重抓页面时：先取 URL，再走 `--capture-mode agent-browser`
6. 保存格式默认是 Markdown，文件头包含标题、URL、抓取时间、账号名

## 微信里的推荐操作方式

### 文字目标优先 OCR

- `公众号`
- 公众号名称
- 列表里的文章标题
- 常见按钮如 `搜索`

### 输入优先 paste

- 微信搜索框输入尽量走：
  - `bash scripts/computer-ui.sh paste --text '量子位' --app WeChat`
- 不要默认逐字符模拟输入，除非粘贴不工作

### 文章内容交给浏览器

- 微信里文章通常会跳到浏览器
- 默认速度优先时，直接从前台浏览器页复制正文
- 需要更干净的浏览器抽取时，切到 `agent-browser`
- 不要尝试在微信小窗口里硬抄大段正文

## 常用命令

- 激活微信：
  - `bash scripts/computer-ui.sh activate --app WeChat`
- 点击 `公众号`：
  - `python3 scripts/find_and_click.py --app WeChat --query '公众号'`
- 点击公众号名：
  - `python3 scripts/find_and_click.py --app WeChat --query '量子位'`
- 读取当前浏览器 URL：
  - `bash scripts/browser_url.sh`
- 保存文章：
  - `python3 scripts/save_wechat_article.py --url 'https://mp.weixin.qq.com/...' --account 量子位 --index 1 --output-dir ../output/wechat-official-articles`
- 批量抓取：
  - `python3 scripts/fetch_latest_official_articles.py --accounts '量子位,机器之心,新智元' --count 3 --output-dir ../output/wechat-official-articles/$(date +%F)`

## 资源

- `scripts/computer-ui.sh`
  - 包装 `computer-use` 的通用 GUI 控制脚本。
- `scripts/find_and_click.py`
  - 包装 `computer-use` 的按文字定位点击脚本。
- `scripts/build_macos_binaries.sh`
  - 预编译底层 OCR / 鼠标 helper。
- `scripts/browser_url.sh`
  - 获取当前前台浏览器标签页 URL。
- `scripts/save_wechat_article.py`
  - 统一处理 `agent-browser` 抓取和前台浏览器直采。
- `scripts/fetch_latest_official_articles.py`
  - 把公众号搜索、文章打开、正文保存串成一条命令。
- `references/official-accounts-playbook.md`
  - 公众号搜索、打开文章、落盘内容的细化流程。
