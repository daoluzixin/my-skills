#!/usr/bin/env python3
"""
爬取知乎文章的完整内容

用法: python3 fetch_zhihu_article.py <article_id>
示例: python3 fetch_zhihu_article.py 2017535048165918295

输出到 stdout，日志输出到 stderr
"""
import asyncio
import sys
import os
import json
from playwright.async_api import async_playwright


COOKIE_FILE = os.path.expanduser("~/.zhihu_cookies.json")


async def fetch_article(article_id):
    """爬取单篇文章的完整内容"""
    url = f"https://zhuanlan.zhihu.com/p/{article_id}"

    async with async_playwright() as p:
        print(f"🚀 启动浏览器...", file=sys.stderr)

        browser = await p.chromium.launch(
            headless=False,
            args=['--disable-blink-features=AutomationControlled']
        )

        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={'width': 1920, 'height': 1080}
        )

        # 加载保存的 Cookie
        if os.path.exists(COOKIE_FILE):
            print(f"🔑 加载 Cookie 文件: {COOKIE_FILE}", file=sys.stderr)
            try:
                with open(COOKIE_FILE, 'r', encoding='utf-8') as f:
                    cookies = json.load(f)
                await context.add_cookies(cookies)
                print(f"✅ 已加载 {len(cookies)} 个 Cookie", file=sys.stderr)
            except Exception as e:
                print(f"⚠️  加载 Cookie 失败: {e}", file=sys.stderr)

        # 隐藏 webdriver 特征
        await context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)

        page = await context.new_page()

        try:
            print(f"📥 正在访问: {url}", file=sys.stderr)
            await page.goto(url, wait_until='domcontentloaded', timeout=60000)

            print(f"⏳ 等待内容加载...", file=sys.stderr)
            await asyncio.sleep(3)

            # 滚动加载完整内容
            print(f"📜 滚动页面加载完整内容...", file=sys.stderr)
            await page.evaluate("window.scrollBy(0, document.body.scrollHeight)")
            await asyncio.sleep(2)

            # 提取文章标题
            title_element = await page.query_selector('h1.Post-Title, h1.ArticleItem-title')
            title = "未知标题"
            if title_element:
                title_text = await title_element.text_content()
                if title_text:
                    title = title_text.strip()

            print(f"📰 文章标题: {title}", file=sys.stderr)

            # 提取作者信息
            author_element = await page.query_selector('a.UserLink-link, div.AuthorInfo-name')
            author = "未知作者"
            if author_element:
                author_text = await author_element.text_content()
                if author_text:
                    author = author_text.strip()

            # 提取发布时间
            time_element = await page.query_selector('div.ContentItem-time, span[data-tooltip]')
            publish_time = ""
            if time_element:
                time_text = await time_element.text_content()
                if time_text:
                    publish_time = time_text.strip()

            # 提取文章内容
            print(f"📖 提取文章内容...", file=sys.stderr)

            content_selectors = [
                'div.RichText.ztext.Post-RichText',
                'div.RichText.ztext',
                'div.Post-RichText',
                'article',
                'div.RichContent-inner'
            ]

            content = ""
            for selector in content_selectors:
                try:
                    element = await page.query_selector(selector)
                    if element:
                        # 使用 inner_text 而不是 text_content，保留格式
                        text = await element.inner_text()
                        if text and len(text.strip()) > 100:
                            content = text.strip()
                            print(f"✅ 使用选择器: {selector} (获取 {len(content)} 字符)", file=sys.stderr)
                            break
                except Exception as e:
                    print(f"⚠️  选择器 {selector} 失败: {e}", file=sys.stderr)
                    continue

            if not content:
                print(f"❌ 无法提取文章内容", file=sys.stderr)
                return None

            # 提取点赞数、评论数等
            vote_element = await page.query_selector('button[aria-label*="赞"]')
            votes = "0"
            if vote_element:
                vote_text = await vote_element.text_content()
                if vote_text:
                    votes = vote_text.strip()

            print(f"✅ 成功提取文章内容 ({len(content)} 字符)", file=sys.stderr)

            return {
                'article_id': article_id,
                'url': url,
                'title': title,
                'author': author,
                'publish_time': publish_time,
                'votes': votes,
                'content': content
            }

        except Exception as e:
            print(f"❌ 错误: {e}", file=sys.stderr)
            import traceback
            traceback.print_exc(file=sys.stderr)
            return None

        finally:
            await context.close()
            await browser.close()


async def main():
    if len(sys.argv) != 2:
        print("用法: python3 fetch_zhihu_article.py <article_id>", file=sys.stderr)
        print("示例: python3 fetch_zhihu_article.py 2017535048165918295", file=sys.stderr)
        sys.exit(1)

    article_id = sys.argv[1]

    result = await fetch_article(article_id)

    if result:
        # 输出 Markdown 格式
        print(f"# {result['title']}\n")
        print(f"**作者**: {result['author']}\n")
        if result['publish_time']:
            print(f"**发布时间**: {result['publish_time']}\n")
        print(f"**点赞数**: {result['votes']}\n")
        print(f"**文章链接**: {result['url']}\n")
        print("---\n")
        print(result['content'])
    else:
        print("❌ 获取内容失败", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
