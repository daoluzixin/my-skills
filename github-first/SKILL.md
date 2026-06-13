---
name: github-first
description: "当用户给出 GitHub 链接（github.com/...），或要求查看、调研、分析某个 GitHub 仓库/Issue/PR/用户/代码/Release/Actions 时，优先使用 gh CLI 和 GitHub API（gh api），而不是 web_fetch 或浏览器抓取。触发词：GitHub 链接、github.com、查 GitHub 项目、看这个仓库、分析这个 repo、查 issue/PR、查作者、看 star/fork、调研开源项目。"

metadata:
  skillhub.creator: "fengyunhao"
  skillhub.updater: "fengyunhao"
  skillhub.version: "V1"
---

# GitHub First —— 优先用 gh CLI / API 查 GitHub

## 核心路由原则

只要任务涉及 GitHub（用户贴出 `github.com/...` 链接，或表达"查/看/分析/调研某个 GitHub 仓库、Issue、PR、用户、代码、Release、Actions"等意图），**第一选择是 `gh` CLI 和 `gh api`，而不是 web_fetch、浏览器或 curl 抓取网页。**

为什么优先 gh：

- 返回结构化 JSON，可用 `--jq` 精准提取字段，比解析 HTML 稳定得多
- 已认证（带 token），不受网页限流/反爬影响，能访问私有仓库
- 一次调用拿到完整数据（README、文件树、commit、issue 列表），不用翻页抓 HTML

只有当 `gh` 确实无法覆盖（例如纯 Release 附件下载页、第三方托管资源、非 GitHub 域名）时，才回退到 web_fetch。

## 前置检查

环境已安装 `gh`（路径 `/opt/homebrew/bin/gh`），已认证。若遇到 `gh: command not found` 或认证错误，先运行：

```bash
gh auth status
```

未登录时提示用户执行 `gh auth login`（不要自行用浏览器抓 HTML 绕过）。

## 从 URL 提取 owner/repo

收到链接先解析出 `owner/repo`，后续命令统一用 `--repo owner/repo` 或直接传 URL。

- `https://github.com/anthropics/claude-code` → `anthropics/claude-code`
- `https://github.com/owner/repo/pull/55` → repo=`owner/repo`，PR=55
- `https://github.com/owner/repo/issues/12` → repo=`owner/repo`，issue=12
- `https://github.com/owner/repo/blob/main/src/app.ts` → 文件路径 `src/app.ts`，分支 `main`

## 常用查询速查

### 仓库概览（调研第一步）

```bash
gh repo view owner/repo --json name,description,stargazerCount,forkCount,primaryLanguage,licenseInfo,pushedAt,url,homepageUrl,repositoryTopics
```

读 README：

```bash
gh api repos/owner/repo/readme --jq '.content' | base64 -d   # 完整 README
```

### 浏览文件 / 读源码

列目录树（递归）：

```bash
gh api repos/owner/repo/git/trees/HEAD?recursive=1 --jq '.tree[].path'
```

读取单个文件内容：

```bash
gh api repos/owner/repo/contents/path/to/file.ts --jq '.content' | base64 -d
# 指定分支/tag/commit：加 ?ref=main
gh api "repos/owner/repo/contents/src/app.ts?ref=main" --jq '.content' | base64 -d
```

### Issue / PR

```bash
gh issue list  --repo owner/repo --limit 20 --json number,title,state,author --jq '.[] | "\(.number) [\(.state)] \(.title)"'
gh issue view 12 --repo owner/repo --comments
gh pr list    --repo owner/repo --state open --json number,title,author
gh pr view 55 --repo owner/repo --comments
gh pr diff 55 --repo owner/repo          # 看代码改动
gh pr checks 55 --repo owner/repo        # CI 状态
```

### 提交历史 / Release / Actions

```bash
gh api repos/owner/repo/commits --jq '.[] | "\(.sha[0:7]) \(.commit.author.date) \(.commit.message | split("\n")[0])"' | head -20
gh release list --repo owner/repo --limit 10
gh release view v1.0.0 --repo owner/repo
gh run list  --repo owner/repo --limit 10
gh run view <run-id> --repo owner/repo --log-failed
```

### 用户 / 组织

```bash
gh api users/<login> --jq '{name, bio, public_repos, followers, company, blog}'
gh repo list <user-or-org> --limit 30 --json name,description,stargazerCount,primaryLanguage
```

### 搜索（找项目 / 找代码）

```bash
gh search repos "keyword" --language python --sort stars --limit 15 --json fullName,description,stargazersCount
gh search code "func main" --repo owner/repo
gh search issues "bug keyword" --repo owner/repo
```

### 通用 API 兜底

任何上面没覆盖的数据，直接打 REST/GraphQL：

```bash
gh api repos/owner/repo/...           # REST
gh api graphql -f query='...'         # GraphQL（复杂关联查询）
```

## 输出处理建议

- 始终优先 `--json` + `--jq` 提取所需字段，避免把整页冗余数据塞进上下文
- 大文件/长列表先 `head` 或 jq 切片，按需深入
- base64 解码 README/文件后，只摘取与任务相关的部分汇报给用户

## 不要做的事

- 不要在能用 gh 的场景下用 web_fetch 抓 github.com 的 HTML 页面
- 不要用 curl/wget/python requests 直接请求 GitHub（绕过认证、易被限流）
- 不要因为"链接是网页"就默认走浏览器，先判断是不是 GitHub 域名
